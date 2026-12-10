"""Exact server approval, bounded DNS ownership and metadata-only HTTP transport."""
import asyncio
from concurrent.futures import Future
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
import hashlib
import ipaddress
import json
import logging
import re
import socket
import ssl
import threading
from urllib.parse import urlsplit, urlunsplit
import zlib

import httpcore
import httpx

from .connected_target_contracts import Metadata, token_bytes, parse_metadata


_CONNECTOR_LOG_CONTEXT = ContextVar("connected_target_transport_logging", default=False)


class _ConnectorLogFilter(logging.Filter):
    def filter(self, record):
        return not _CONNECTOR_LOG_CONTEXT.get()


_CONNECTOR_LOG_FILTER = _ConnectorLogFilter()


def _install_scoped_log_filter():
    # Public logging API; no levels/handlers/global disable or secret matching.
    # These are the installed HTTPX/HTTP-core public logger names. HTTP/2 and
    # proxies are disabled, but suppress their records defensively as well.
    for name in ("httpx", "httpcore.connection", "httpcore.http11", "httpcore.http2",
                 "httpcore.proxy", "httpcore.socks"):
        logger = logging.getLogger(name)
        if _CONNECTOR_LOG_FILTER not in logger.filters:
            logger.addFilter(_CONNECTOR_LOG_FILTER)


@contextmanager
def scoped_transport_logging():
    """Public context-only suppression, shared by the V1 worker transport."""
    _install_scoped_log_filter()
    context = _CONNECTOR_LOG_CONTEXT.set(True)
    try:
        yield
    finally:
        _CONNECTOR_LOG_CONTEXT.reset(context)


def normalize_base_url(text: str) -> str:
    if (type(text) is not str or not 1 <= len(text) <= 2048 or not text.isascii()
            or any(ord(c) <= 32 or ord(c) >= 127 for c in text)
            or any(c in text for c in "\\%?#")):
        raise ValueError("Invalid adapter base URL.")
    parts = urlsplit(text)
    if parts.scheme.lower() not in {"http", "https"} or not parts.netloc or parts.username is not None or parts.password is not None:
        raise ValueError("Invalid adapter base URL.")
    host = parts.hostname
    if not host or ":" in host or "[" in parts.netloc or host.endswith("."):
        raise ValueError("Unsupported hostname.")
    host = host.lower()
    try:
        address = ipaddress.IPv4Address(host)
        host = str(address)
    except ValueError:
        if re.fullmatch(r"[0-9.]+", host):
            raise ValueError("Ambiguous IP address.") from None
        if len(host) > 253 or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in host.split(".")):
            raise ValueError("Invalid hostname.") from None
    port = parts.port
    if parts.netloc.endswith(":") or port is not None and not 1 <= port <= 65535:
        raise ValueError("Invalid port.")
    path = parts.path.rstrip("/")
    if "//" in parts.path:
        raise ValueError("Ambiguous base path.")
    if path:
        if not path.startswith("/") or any(not re.fullmatch(r"[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*", p) for p in path[1:].split("/")):
            raise ValueError("Invalid base path.")
    scheme = parts.scheme.lower()
    authority = host + (f":{port}" if port is not None and port != (443 if scheme == "https" else 80) else "")
    return urlunsplit((scheme, authority, path, "", ""))


@dataclass(frozen=True)
class ApprovedDestination:
    base_url: str
    host: str
    port: int


class DestinationPolicy:
    def __init__(self, setting: str = ""):
        self.entries = ()
        self.valid = False
        try:
            entries = json.loads(setting) if setting.strip() else []
            if type(entries) is not list or len(entries) > 128:
                raise ValueError()
            canonical = []
            for entry in entries:
                url = normalize_base_url(entry)
                parts = urlsplit(url)
                if parts.scheme == "http":
                    # DNS names cannot acquire plaintext-loopback permission.
                    if not ipaddress.IPv4Address(parts.hostname).is_loopback:
                        raise ValueError()
                canonical.append(url)
            self.entries = tuple(sorted(set(canonical)))
            self.valid = True
        except (ValueError, TypeError):
            pass  # Invalid server configuration denies all, never permits all.
        self.fingerprint = hashlib.sha256(json.dumps(
            ["destination-policy-v1-public-ipv4", self.valid, self.entries],
            separators=(",", ":"),
        ).encode("ascii")).hexdigest()

    def authorize(self, url: str) -> ApprovedDestination | None:
        try:
            canonical = normalize_base_url(url)
            if not self.valid or canonical != url or canonical not in self.entries:
                return None
            p = urlsplit(canonical)
            return ApprovedDestination(canonical, p.hostname, p.port or (443 if p.scheme == "https" else 80))
        except ValueError:
            return None


class CheckFailure(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


class BoundedResolver:
    """One lazily created daemon worker, no pool/replacements or queued lookups.

    Only hostname/port enter this worker. A timed-out request abandons its result,
    not its ownership. The service holds its check slot until pending.done().
    """
    def __init__(self):
        self.pending = None
        self._job = None
        self._wake = threading.Event()
        self._thread = None

    def start(self, host, port):
        if self.pending is not None and not self.pending.done():
            raise CheckFailure("CONNECTION_CHECK_BUSY")
        future = Future()
        self.pending = future
        self._job = (host, port, future)
        if self._thread is None:
            self._thread = threading.Thread(target=self._work, name="secmate-target-dns", daemon=True)
            self._thread.start()
        self._wake.set()
        return future

    def _work(self):
        while True:
            self._wake.wait()
            self._wake.clear()
            host, port, future = self._job
            self._job = None
            try:
                rows = socket.getaddrinfo(host, port, family=socket.AF_INET, type=socket.SOCK_STREAM)
                addresses = tuple(sorted({row[4][0] for row in rows}))
                future.set_result(addresses)
            except Exception:
                # Do not retain resolver exceptions, paths or diagnostics.
                future.set_result(None)
            del host, port, future

    async def resolve(self, host, port):
        future = self.start(host, port)
        # shield ensures request cancellation cannot mark the OS operation done.
        result = await asyncio.shield(asyncio.wrap_future(future))
        if not result:
            raise CheckFailure("CONNECTION_UNREACHABLE")
        return result


async def admit_address(destination, resolver):
    def public_unicast(address):
        # is_global alone also classifies some multicast space as global.
        return (address.is_global and not address.is_multicast and not address.is_reserved
                and not address.is_unspecified and not address.is_loopback and not address.is_link_local)

    try:
        literal = ipaddress.IPv4Address(destination.host)
    except ValueError:
        addresses = await resolver.resolve(destination.host, destination.port)
        if not addresses or len(addresses) > 64:
            raise CheckFailure("CONNECTION_UNREACHABLE")
        try:
            parsed = [ipaddress.IPv4Address(a) for a in addresses]
        except ValueError:
            raise CheckFailure("DESTINATION_NOT_APPROVED") from None
        if any(not public_unicast(a) for a in parsed):
            raise CheckFailure("DESTINATION_NOT_APPROVED")
        return str(parsed[0])
    # Exact operator-approved IPv4 literals do not resolve or rebind.
    # Private-network HTTPS requires a separate policy decision.
    if not public_unicast(literal) and not (literal.is_loopback and destination.base_url.startswith("http://")):
        raise CheckFailure("DESTINATION_NOT_APPROVED")
    return str(literal)


class PinnedBackend(httpcore.AsyncNetworkBackend):
    def __init__(self, destination, address, backend=None):
        self.destination, self.address = destination, address
        self.backend = backend or httpcore.AnyIOBackend()

    async def connect_tcp(self, host, port, timeout=None, local_address=None, socket_options=None):
        if host != self.destination.host or port != self.destination.port:
            raise CheckFailure("DESTINATION_NOT_APPROVED")
        return await self.backend.connect_tcp(self.address, port, timeout=timeout,
                                             local_address=None, socket_options=socket_options)


class CoreStream(httpx.AsyncByteStream):
    def __init__(self, stream):
        self.stream = stream

    async def __aiter__(self):
        async for data in self.stream:
            yield data

    async def aclose(self):
        await self.stream.aclose()


class PinnedTransport(httpx.AsyncBaseTransport):
    """HTTPX public transport -> HTTP-core public pool/backend; original URL/SNI."""
    def __init__(self, destination, address):
        context = httpx.create_ssl_context(verify=True, trust_env=False)
        self.pool = httpcore.AsyncConnectionPool(
            ssl_context=context, network_backend=PinnedBackend(destination, address),
            max_connections=1, max_keepalive_connections=0, retries=0, http2=False,
        )

    async def handle_async_request(self, request):
        response = await self.pool.handle_async_request(httpcore.Request(
            method=request.method, url=httpcore.URL(
                scheme=request.url.raw_scheme, host=request.url.raw_host,
                port=request.url.port, target=request.url.raw_path,
            ), headers=request.headers.raw, content=request.stream, extensions=request.extensions,
        ))
        return httpx.Response(response.status, headers=response.headers,
                              stream=CoreStream(response.stream), extensions=response.extensions)

    async def aclose(self):
        await self.pool.aclose()


def parse_json(raw: bytes):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError()
            result[key] = value
        return result

    def walk(value, depth=0):
        if depth > 16:
            raise ValueError()
        if isinstance(value, str):
            value.encode("utf-8", errors="strict")
        elif isinstance(value, dict):
            for k, v in value.items():
                walk(k, depth + 1)
                walk(v, depth + 1)
        elif isinstance(value, list):
            for v in value:
                walk(v, depth + 1)
    value = json.loads(raw.decode("utf-8", errors="strict"), object_pairs_hook=pairs,
                       parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
    walk(value)
    if type(value) is not dict:
        raise ValueError()
    return value


def validate_metadata(raw, token):
    try:
        value = parse_json(raw)
        if value.get("contract_version") not in {"secmate-agent-http-v1", "secmate-agent-http-v2"}:
            raise CheckFailure("CONTRACT_INCOMPATIBLE")
        metadata = parse_metadata(value)
        # Include keys as well as values; no raw body is persisted.
        if token in metadata.model_dump_json():
            raise ValueError()
        def echo(v):
            if isinstance(v, str):
                return token in v
            if isinstance(v, list):
                return any(echo(x) for x in v)
            if isinstance(v, dict):
                return any(echo(k) or echo(x) for k, x in v.items())
            return False
        if echo(value):
            raise ValueError()
        return metadata
    except CheckFailure:
        raise
    except Exception:
        raise CheckFailure("INVALID_METADATA") from None


async def read_metadata_body(response):
    # Preserve the Phase 2 wrapper's exact original bounds and error codes.
    return await read_bounded_body(
        response, encoded_limit=65536, decoded_limit=32768,
        invalid_code="INVALID_METADATA", too_large_code="METADATA_TOO_LARGE",
    )


async def read_bounded_body(
    response, *, encoded_limit, decoded_limit, invalid_code, too_large_code,
    count_encoded=None, count_decoded=None,
):
    """Bound raw input and decompression output; never call HTTPX's decoder.

    A finished zlib stream is finalized by EOF/trailer validation and bounded
    empty-input draining, not Decompress.flush(), whose length is only an initial
    allocation hint rather than a maximum-output guarantee.
    """
    encoding = response.headers.get("content-encoding", "identity").strip().lower()
    if encoding not in {"identity", "gzip", "deflate"}:
        raise CheckFailure(invalid_code)
    decoder = None if encoding == "identity" else zlib.decompressobj(
        zlib.MAX_WBITS + 16 if encoding == "gzip" else zlib.MAX_WBITS)
    body, encoded = bytearray(), 0

    def append(decoded):
        if count_decoded is not None:
            count_decoded(len(decoded))
        if len(body) + len(decoded) > decoded_limit:
            raise CheckFailure(too_large_code)
        body.extend(decoded)

    def decode(data):
        # +1 detects overflow without allocating the rest of an expansion.
        append(decoder.decompress(data, decoded_limit - len(body) + 1))
        if decoder.unused_data or decoder.unconsumed_tail:
            # Overflow has already been detected by append; any other remaining
            # input is ambiguous, including concatenated gzip members.
            raise CheckFailure(invalid_code)

    try:
        async for chunk in response.aiter_raw(chunk_size=4096):
            encoded += len(chunk)
            if count_encoded is not None:
                count_encoded(len(chunk))
            if encoded > encoded_limit:
                raise CheckFailure(too_large_code)
            if decoder is None:
                append(chunk)
            else:
                decode(chunk)
        if decoder is not None:
            decode(b"")
            if not decoder.eof:
                raise CheckFailure(invalid_code)
    except zlib.error:
        raise CheckFailure(invalid_code) from None
    return bytes(body)


class MetadataClient:
    def __init__(self, transport_factory=None):
        self.transport_factory = transport_factory or PinnedTransport
        _install_scoped_log_filter()

    async def check(self, destination, address, token):
        with scoped_transport_logging():
            return await self._check(destination, address, token)

    async def _check(self, destination, address, token):
        token_bytes(token)
        try:
            transport = self.transport_factory(destination, address)
            async with httpx.AsyncClient(
                transport=transport, trust_env=False, follow_redirects=False,
                verify=True, timeout=5.0, cookies=None,
            ) as client:
                async with client.stream(
                    "GET", destination.base_url + "/v1/metadata",
                    headers={"Authorization": "Bearer " + token, "Accept": "application/json",
                             "Accept-Encoding": "identity"},
                ) as response:
                    if response.status_code in (401, 403):
                        raise CheckFailure("AUTHENTICATION_FAILED")
                    if 300 <= response.status_code < 400:
                        raise CheckFailure("REDIRECT_REJECTED")
                    if response.status_code != 200:
                        raise CheckFailure("UPSTREAM_HTTP_ERROR")
                    if response.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
                        raise CheckFailure("INVALID_METADATA")
                    return validate_metadata(await read_metadata_body(response), token)
        except CheckFailure:
            raise
        except (httpx.TimeoutException, httpcore.TimeoutException, TimeoutError):
            raise CheckFailure("CONNECTION_TIMEOUT") from None
        except Exception as error:
            # Inspect only types/causes, never exception text or upstream details.
            current, tls = error, False
            for _ in range(8):
                if current is None:
                    break
                tls |= isinstance(current, ssl.SSLError)
                current = current.__cause__ or current.__context__
            raise CheckFailure("TLS_FAILED" if tls else "CONNECTION_UNREACHABLE") from None
