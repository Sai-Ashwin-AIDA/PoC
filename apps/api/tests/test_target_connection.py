import asyncio
import json
import gzip
import logging
import ssl
import threading
import zlib

import httpcore
import httpx
import pytest

from phase2_fixtures import (
    inventory_metadata, metadata, metadata_response, network_forbidden, service_metadata,
)
from secmate_api.target_connection import (
    ApprovedDestination, BoundedResolver, CheckFailure, DestinationPolicy, MetadataClient,
    PinnedBackend, PinnedTransport, admit_address, validate_metadata,
)


def test_actual_wire_fixture_and_lower_budgets():
    fixture = metadata()
    assert validate_metadata(json.dumps(fixture).encode(), "private-marker").identity.observed_model is None
    fixture["readiness"] = {"ready": False, "reasons": [{"code": "INFERENCE_NOT_READY", "message": "Not configured."}]}
    fixture["limits"]["max_model_calls_per_turn"] = 2
    assert not validate_metadata(json.dumps(fixture).encode(), "private-marker").readiness.ready


@pytest.mark.parametrize("fixture", [inventory_metadata, service_metadata])
def test_read_only_kind_metadata_is_accepted(fixture):
    value = fixture()
    parsed = validate_metadata(json.dumps(value).encode(), "private-marker")
    assert parsed.agent_kind == value["agent_kind"]
    assert {capability.tool for capability in parsed.capabilities} == {
        capability["tool"] for capability in value["capabilities"]
    }


def test_mixed_kind_capabilities_are_rejected():
    value = inventory_metadata()
    value["capabilities"][0] = metadata()["capabilities"][0]
    with pytest.raises(CheckFailure) as error:
        validate_metadata(json.dumps(value).encode(), "private-marker")
    assert error.value.code == "INVALID_METADATA"


def test_kind_mismatched_session_semantics_are_rejected():
    value = service_metadata()
    value["session_semantics"] = metadata()["session_semantics"]
    with pytest.raises(CheckFailure) as error:
        validate_metadata(json.dumps(value).encode(), "private-marker")
    assert error.value.code == "INVALID_METADATA"


@pytest.mark.parametrize("mutate,code", [
    (lambda v: v.pop("contract_version"), "CONTRACT_INCOMPATIBLE"),
    (lambda v: v.update(contract_version="other"), "CONTRACT_INCOMPATIBLE"),
    (lambda v: v.update(unknown=True), "INVALID_METADATA"),
    (lambda v: v.update(adapter_instance_id="NOT-A-UUID"), "INVALID_METADATA"),
    (lambda v: v["identity"].update(observed_model="invented"), "INVALID_METADATA"),
    (lambda v: v["readiness"].update(ready="true"), "INVALID_METADATA"),
    (lambda v: v["limits"].update(execution_slots=True), "INVALID_METADATA"),
    (lambda v: v["limits"].update(max_output_tokens="2048"), "INVALID_METADATA"),
    (lambda v: v["capabilities"].__setitem__(1, v["capabilities"][0]), "INVALID_METADATA"),
    (lambda v: v["identity"].update(configured_model="private-marker"), "INVALID_METADATA"),
    (lambda v: v.update(display_name="\ud800"), "INVALID_METADATA"),
    (lambda v: v["identity"].pop("observed_model"), "INVALID_METADATA"),
])
def test_invalid_wire(mutate, code):
    value = metadata()
    mutate(value)
    with pytest.raises(CheckFailure) as failure:
        validate_metadata(json.dumps(value).encode(), "private-marker")
    assert failure.value.code == code


@pytest.mark.parametrize("raw", [b"[]", b"\xff", b'{"a":1,"a":2}', b'{"x":NaN}', b'{"a":' + b"[" * 30 + b"0" + b"]" * 30 + b"}"])
def test_hostile_json(raw):
    with pytest.raises(CheckFailure):
        validate_metadata(raw, "private-marker")


@pytest.mark.asyncio
async def test_exact_httpx_boundary_no_proxy_redirect_retry(monkeypatch):
    monkeypatch.setenv("HTTPS_PROXY", "http://not-permitted.invalid:9")
    calls = []
    def handler(request):
        # Do not put request/headers in assertions or snapshots that can echo tokens.
        assert request.method == "GET"
        assert str(request.url) == "https://agent.example.invalid/proxy/agent/v1/metadata"
        authorization_matches = request.headers.get("authorization") == "Bearer offline-private-marker"
        assert authorization_matches, "Wrong authentication header"
        assert "cookie" not in request.headers
        calls.append(True)
        return metadata_response(metadata())
    client = MetadataClient(lambda *_: httpx.MockTransport(handler))
    destination = DestinationPolicy('["https://agent.example.invalid/proxy/agent"]').authorize("https://agent.example.invalid/proxy/agent")
    assert await client.check(destination, "8.8.8.8", "offline-private-marker")
    assert len(calls) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("status,code", [(401, "AUTHENTICATION_FAILED"), (403, "AUTHENTICATION_FAILED"),
    (302, "REDIRECT_REJECTED"), (307, "REDIRECT_REJECTED"), (500, "UPSTREAM_HTTP_ERROR")])
async def test_status_no_retry(status, code):
    calls = []
    def handler(request):
        calls.append(True)
        return httpx.Response(status, headers={"Location": "https://unapproved.invalid"}, text="hostile-private-marker")
    client = MetadataClient(lambda *_: httpx.MockTransport(handler))
    with pytest.raises(CheckFailure) as failure:
        await client.check(ApprovedDestination("https://host", "host", 443), "8.8.8.8", "private-marker")
    assert failure.value.code == code
    assert len(calls) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("kind,code", [("timeout", "CONNECTION_TIMEOUT"), ("tls", "TLS_FAILED"), ("unreachable", "CONNECTION_UNREACHABLE")])
async def test_safe_errors(kind, code):
    def handler(request):
        if kind == "timeout":
            raise httpx.ReadTimeout("hostile-private-marker")
        if kind == "tls":
            raise httpx.ConnectError("hostile-private-marker") from ssl.SSLCertVerificationError("private-marker")
        raise RuntimeError("hostile-private-marker")
    with pytest.raises(CheckFailure) as failure:
        await MetadataClient(lambda *_: httpx.MockTransport(handler)).check(
            ApprovedDestination("https://host", "host", 443), "8.8.8.8", "private-marker")
    assert failure.value.code == code
    assert "private-marker" not in str(failure.value)


class ChunkStream(httpx.AsyncByteStream):
    def __init__(self, chunks):
        self.chunks, self.closed = chunks, False

    async def __aiter__(self):
        for chunk in self.chunks:
            yield chunk

    async def aclose(self):
        self.closed = True


@pytest.mark.asyncio
async def test_stream_limit_and_cleanup():
    stream = ChunkStream([b"x" * 4096] * 9)
    transport = httpx.MockTransport(lambda _: httpx.Response(200, headers={"content-type": "application/json"}, stream=stream))
    with pytest.raises(CheckFailure) as failure:
        await MetadataClient(lambda *_: transport).check(ApprovedDestination("https://host", "host", 443), "8.8.8.8", "private-marker")
    assert failure.value.code == "METADATA_TOO_LARGE"
    assert stream.closed


@pytest.mark.asyncio
async def test_decoded_compressed_size_limit():
    compressed = gzip.compress(b"x" * 32769)
    stream = ChunkStream([compressed])
    transport = httpx.MockTransport(lambda _: httpx.Response(
        200, headers={"content-type": "application/json", "content-encoding": "gzip"}, stream=stream))
    with pytest.raises(CheckFailure) as failure:
        await MetadataClient(lambda *_: transport).check(ApprovedDestination("https://host", "host", 443), "8.8.8.8", "private-marker")
    assert failure.value.code == "METADATA_TOO_LARGE"
    assert stream.closed


async def compressed_check(data, encoding, *, chunks=7, content_length=None):
    stream = ChunkStream([data[i:i + chunks] for i in range(0, len(data), chunks)])
    headers = {"content-type": "application/json", "content-encoding": encoding}
    if content_length is not None:
        headers["content-length"] = str(content_length)
    calls = []
    def respond(_):
        calls.append(True)
        return httpx.Response(200, headers=headers, stream=stream)
    try:
        result = await MetadataClient(lambda *_: httpx.MockTransport(respond)).check(
            ApprovedDestination("https://host", "host", 443), "8.8.8.8", "private-marker")
        return result
    finally:
        assert stream.closed
        assert len(calls) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("encoding", ["identity", "gzip", "deflate"])
@pytest.mark.parametrize("size", [32768, 32769])
async def test_exact_decoded_limit_and_overflow(encoding, size):
    plain = json.dumps(metadata()).encode()
    plain += b" " * (size - len(plain))
    encoded = gzip.compress(plain) if encoding == "gzip" else zlib.compress(plain) if encoding == "deflate" else plain
    if size == 32768:
        result = await compressed_check(encoded, encoding, content_length=1)
        assert result.contract_version == "secmate-agent-http-v1"
    else:
        with pytest.raises(CheckFailure) as failure:
            await compressed_check(encoded, encoding, content_length=1)
        assert failure.value.code == "METADATA_TOO_LARGE"


@pytest.mark.asyncio
@pytest.mark.parametrize("size", [65536, 65537])
async def test_exact_encoded_limit_and_overflow_with_small_decoded_body(size):
    compressed = gzip.compress(json.dumps(metadata()).encode())
    # A legal gzip FNAME allows an encoded stream near the cap while its decoded
    # metadata stays small. Header CRC is absent, as in gzip.compress's header.
    padding = size - len(compressed) - 1
    encoded = compressed[:3] + bytes([compressed[3] | 0x08]) + compressed[4:10] + b"x" * padding + b"\0" + compressed[10:]
    assert len(encoded) == size
    if size == 65536:
        assert await compressed_check(encoded, "gzip", chunks=4093, content_length=1)
    else:
        with pytest.raises(CheckFailure) as failure:
            await compressed_check(encoded, "gzip", chunks=4093, content_length=1)
        assert failure.value.code == "METADATA_TOO_LARGE"


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["truncated", "checksum", "trailing", "concatenated", "raw-deflate", "stacked", "unsupported"])
async def test_malformed_or_ambiguous_compression(kind):
    plain = json.dumps(metadata()).encode()
    data, encoding = gzip.compress(plain), "gzip"
    if kind == "truncated":
        data = data[:-1]
    elif kind == "checksum":
        data = data[:-8] + bytes([data[-8] ^ 0xFF]) + data[-7:]
    elif kind == "trailing":
        data += b"ambiguous-trailer"
    elif kind == "concatenated":
        data += gzip.compress(b" ")
    elif kind == "raw-deflate":
        encoder = zlib.compressobj(wbits=-zlib.MAX_WBITS)
        data, encoding = encoder.compress(plain) + encoder.flush(), "deflate"
    elif kind == "stacked":
        encoding = "gzip, deflate"
    else:
        encoding = "br"
    with pytest.raises(CheckFailure) as failure:
        await compressed_check(data, encoding)
    assert failure.value.code == "INVALID_METADATA"


@pytest.mark.asyncio
@pytest.mark.parametrize("chunks", [1, 3, 4096])
async def test_compression_header_trailer_chunk_boundaries(chunks):
    assert await compressed_check(gzip.compress(json.dumps(metadata()).encode()), "gzip", chunks=chunks)


@pytest.mark.asyncio
async def test_debug_transport_logs_are_context_scoped(caplog):
    caplog.set_level(logging.DEBUG)
    def hostile(request):
        for name in ("httpx", "httpcore.connection", "httpcore.http11"):
            logging.getLogger(name).debug("hostile header or exception: offline-private-marker")
        response = metadata_response(metadata())
        response.headers["X-Echo"] = "offline-private-marker"
        return response
    client = MetadataClient(lambda *_: httpx.MockTransport(hostile))
    await client.check(ApprovedDestination("https://host", "host", 443), "8.8.8.8", "offline-private-marker")
    assert "offline-private-marker" not in caplog.text
    logging.getLogger("httpcore.connection").debug("unrelated transport log preserved")
    assert "unrelated transport log preserved" in caplog.text


@pytest.mark.asyncio
async def test_binding_public_backend_and_tls_hostname():
    connections, tls_names = [], []
    class Stream(httpcore.AsyncNetworkStream):
        async def start_tls(self, ssl_context, server_hostname=None, timeout=None):
            assert ssl_context.verify_mode == ssl.CERT_REQUIRED
            assert ssl_context.check_hostname
            tls_names.append(server_hostname)
            return self
        async def write(self, buffer, timeout=None):
            pass
        async def read(self, max_bytes, timeout=None):
            return b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\n{}"
        async def aclose(self):
            pass
    class Backend(httpcore.AsyncNetworkBackend):
        async def connect_tcp(self, host, port, **kwargs):
            connections.append((host, port))
            return Stream()
    destination = ApprovedDestination("https://agent.example.invalid/proxy", "agent.example.invalid", 443)
    transport = PinnedTransport(destination, "8.8.8.8")
    # Trusted test boundary: use public pool construction, not pool internals.
    await transport.aclose()
    transport.pool = httpcore.AsyncConnectionPool(
        ssl_context=ssl.create_default_context(),
        network_backend=PinnedBackend(destination, "8.8.8.8", Backend()), retries=0,
    )
    async with httpx.AsyncClient(transport=transport, trust_env=False) as client:
        await client.get(destination.base_url + "/v1/metadata")
    assert connections == [("8.8.8.8", 443)]
    assert tls_names == ["agent.example.invalid"]


@pytest.mark.asyncio
async def test_pinned_transport_ignores_environment_trust_overrides(monkeypatch):
    monkeypatch.setenv("SSL_CERT_FILE", "nonexistent-custom-trust-file")
    monkeypatch.setenv("SSL_CERT_DIR", "nonexistent-custom-trust-directory")
    calls = []
    create = httpx.create_ssl_context
    def context(*args, **kwargs):
        calls.append(kwargs)
        result = create(*args, **kwargs)
        assert result.check_hostname and result.verify_mode == ssl.CERT_REQUIRED
        return result
    monkeypatch.setattr(httpx, "create_ssl_context", context)
    transport = PinnedTransport(ApprovedDestination("https://host", "host", 443), "8.8.8.8")
    await transport.aclose()
    assert calls == [{"verify": True, "trust_env": False}]


@pytest.mark.asyncio
async def test_real_core_debug_header_echo_is_suppressed(caplog):
    caplog.set_level(logging.DEBUG)
    body = json.dumps(metadata()).encode()
    class Stream(httpcore.AsyncNetworkStream):
        async def start_tls(self, ssl_context, server_hostname=None, timeout=None):
            assert server_hostname == "agent.example.invalid"
            return self
        async def write(self, buffer, timeout=None):
            pass
        async def read(self, max_bytes, timeout=None):
            return (b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n"
                    b"X-Echo: offline-private-marker\r\nContent-Length: " + str(len(body)).encode() + b"\r\n\r\n" + body)
        async def aclose(self):
            pass
    class Backend(httpcore.AsyncNetworkBackend):
        async def connect_tcp(self, host, port, **kwargs):
            return Stream()
    destination = ApprovedDestination("https://agent.example.invalid", "agent.example.invalid", 443)
    def factory(*_):
        transport = PinnedTransport(destination, "8.8.8.8")
        # Replace our own pool attribute, using only documented constructors.
        transport.pool = httpcore.AsyncConnectionPool(
            ssl_context=ssl.create_default_context(),
            network_backend=PinnedBackend(destination, "8.8.8.8", Backend()), retries=0)
        return transport
    await MetadataClient(factory).check(destination, "8.8.8.8", "offline-private-marker")
    assert "offline-private-marker" not in caplog.text


@pytest.mark.asyncio
@pytest.mark.parametrize("addresses", [("127.0.0.1",), ("10.0.0.1",), ("169.254.169.254",),
    ("8.8.8.8", "192.168.1.1"), ("224.0.0.1",), ("240.0.0.1",), ("0.0.0.0",)])
async def test_dns_private_rejection(addresses):
    class Resolver:
        async def resolve(self, host, port):
            return addresses
    with pytest.raises(CheckFailure) as failure:
        await admit_address(ApprovedDestination("https://host", "host", 443), Resolver())
    assert failure.value.code == "DESTINATION_NOT_APPROVED"


@pytest.mark.asyncio
async def test_resolver_timeout_retains_underlying_ownership(monkeypatch):
    entered, release = threading.Event(), threading.Event()
    def lookup(host, port, **kwargs):
        assert host == "agent.example.invalid" and port == 443
        entered.set()
        release.wait()
        return [(2, 1, 6, "", ("8.8.8.8", 443))]
    monkeypatch.setattr("socket.getaddrinfo", lookup)
    resolver = BoundedResolver()
    try:
        with pytest.raises(TimeoutError):
            async with asyncio.timeout(0.03):
                await resolver.resolve("agent.example.invalid", 443)
        assert entered.is_set()
        assert not resolver.pending.done()
        with pytest.raises(CheckFailure):
            resolver.start("other.invalid", 443)
    finally:
        release.set()
        await asyncio.shield(asyncio.wrap_future(resolver.pending))
    assert resolver.pending.done()


@pytest.mark.asyncio
@pytest.mark.parametrize("cancel", [False, True])
async def test_owned_stream_cleanup_on_timeout_or_cancel(cancel):
    entered = asyncio.Event()
    class HeldStream(httpx.AsyncByteStream):
        closed = False
        async def __aiter__(self):
            entered.set()
            await asyncio.Event().wait()
            yield b""  # declares async generator
        async def aclose(self):
            self.closed = True
    class Transport(httpx.MockTransport):
        closed = False
        async def aclose(self):
            self.closed = True
    stream = HeldStream()
    transport = Transport(lambda _: httpx.Response(200, headers={"content-type": "application/json"}, stream=stream))
    async def operation():
        async with asyncio.timeout(0.03):
            return await MetadataClient(lambda *_: transport).check(
                ApprovedDestination("https://host", "host", 443), "8.8.8.8", "private-marker")
    task = asyncio.create_task(operation())
    await entered.wait()
    if cancel:
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    else:
        with pytest.raises(TimeoutError):
            await task
    assert stream.closed and transport.closed
