"""Universal-only bounded metadata check; no fallback, run or provider probe."""

import asyncio
import ipaddress
import threading
from urllib.parse import urlsplit

import httpx
import httpcore

from .connected_target_contracts import token_bytes
from .target_connection import (
    CheckFailure, DestinationPolicy, PinnedTransport, normalize_base_url,
    scoped_transport_logging,
)
from .local_agent_contracts import ContractError, parse_json


def local_endpoint(value):
    value = normalize_base_url(value)
    parts = urlsplit(value)
    try:
        address = ipaddress.IPv4Address(parts.hostname)
    except (ValueError, TypeError):
        raise ContractError() from None
    if parts.scheme != "http" or not address.is_loopback:
        raise ContractError()
    return value


def no_secret(value, token):
    if type(value) is str and token in value:
        raise CheckFailure("INVALID_METADATA")
    if type(value) is dict:
        for key, child in value.items():
            no_secret(key, token)
            no_secret(child, token)
    if type(value) is list:
        for child in value:
            no_secret(child, token)


class MetadataClient:
    def __init__(self, schemas, transport_factory=None, *, protocol="secmate-local-agent-http-v1"):
        self.schemas = schemas
        self.transport_factory = transport_factory or PinnedTransport
        if protocol not in {"secmate-local-agent-http-v1", "secmate-local-agent-http-v2"}:
            raise ValueError("Unsupported metadata protocol.")
        self.metadata_path = "/local-agent/v2/metadata" if protocol.endswith("-v2") else "/local-agent/v1/metadata"
        self.metadata_model = "MetadataV2" if protocol.endswith("-v2") else "Metadata"

    async def check(self, destination, address, token):
        token_bytes(token)
        try:
            with scoped_transport_logging():
                async with httpx.AsyncClient(transport=self.transport_factory(destination, address),
                        trust_env=False, follow_redirects=False, cookies=None, timeout=5) as client:
                    async with client.stream("GET", destination.base_url + self.metadata_path,
                        headers={"Authorization":"Bearer " + token, "Accept":"application/json",
                                 "Accept-Encoding":"identity"}) as response:
                        if response.status_code in (401, 403):
                            raise CheckFailure("AUTHENTICATION_FAILED")
                        if 300 <= response.status_code < 400:
                            raise CheckFailure("REDIRECT_REJECTED")
                        if response.status_code != 200:
                            raise CheckFailure("UPSTREAM_HTTP_ERROR")
                        if (sum(len(k)+len(v)+4 for k,v in response.headers.raw) > 16384
                            or response.headers.get("content-encoding", "identity").lower() != "identity"
                            or response.headers.get("content-type","").split(";")[0].strip().lower() != "application/json"):
                            raise CheckFailure("INVALID_METADATA")
                        raw = bytearray()
                        async for chunk in response.aiter_raw():
                            if len(raw)+len(chunk) > 32768:
                                raise CheckFailure("METADATA_TOO_LARGE")
                            raw.extend(chunk)
                        value = parse_json(bytes(raw), 32768)
                        no_secret(value, token)
                        metadata = self.schemas.validate(self.metadata_model, value)
                        if metadata["limits"]["metadata_bytes"] is not None and len(raw)>metadata["limits"]["metadata_bytes"]:
                            raise CheckFailure("METADATA_TOO_LARGE")
                        return metadata
        except CheckFailure:
            raise
        except (TimeoutError, httpx.TimeoutException, httpcore.TimeoutException):
            raise CheckFailure("CONNECTION_TIMEOUT") from None
        except (httpx.NetworkError, httpcore.NetworkError):
            raise CheckFailure("CONNECTION_UNREACHABLE") from None
        except Exception:
            raise CheckFailure("INVALID_METADATA") from None


class ConnectionChecks:
    def __init__(self, registry, policy, *, client=None, ownership_busy=lambda:False):
        self.registry, self.policy = registry, policy
        self.client = client or MetadataClient(registry.schemas)
        self.mutex = threading.RLock()
        self.active = False
        self.ownership_busy = ownership_busy

    def idle(self):
        if self.active or self.ownership_busy():
            raise ContractError("CONNECTION_CHECK_BUSY", 409)

    async def check(self, identifier):
        row = self.registry.get(identifier)
        if row is None:
            raise ContractError("REGISTRATION_NOT_FOUND", 404)
        with self.mutex:
            self.idle()
            self.active = True
        revision = row["connection_revision"]
        fingerprint = self.policy.fingerprint
        token = None
        try:
            metadata, error = None, None
            try:
                expires = asyncio.get_running_loop().time() + 5
                async with asyncio.timeout(5):
                    endpoint = local_endpoint(row["endpoint_url"])
                    destination = self.policy.authorize(endpoint)
                    if destination is None:
                        raise CheckFailure("DESTINATION_NOT_APPROVED")
                    # Canonical literal only: no DNS or address substitution.
                    address = urlsplit(endpoint).hostname
                    with self.registry.store.connection() as connection:
                        material = connection.execute("SELECT ciphertext,credential_state FROM credentials "
                                                      "WHERE registration_id=?", (identifier,)).fetchone()
                    if not material or material[1] != "STORED":
                        raise CheckFailure("CREDENTIAL_UNAVAILABLE")
                    try:
                        token = self.registry.protector.unprotect(bytes(material[0])).decode("ascii")
                        token_bytes(token)
                    except Exception:
                        raise CheckFailure("CREDENTIAL_UNAVAILABLE") from None
                    self.current(identifier, revision, fingerprint)
                    if asyncio.get_running_loop().time() >= expires:
                        raise TimeoutError()
                    metadata = await self.client.check(destination, address, token)
                    try:
                        self.registry.require_public_safe(metadata)
                    except ContractError:
                        raise CheckFailure("INVALID_METADATA") from None
            except TimeoutError:
                error = {"code":"CONNECTION_TIMEOUT", "message":"The metadata check exceeded its deadline."}
            except CheckFailure as failure:
                error = {"code":failure.code, "message":"The universal metadata check failed safely."}
            self.current(identifier, revision, fingerprint)
            return self.registry.settle_check(identifier, revision, fingerprint,
                                              metadata=metadata, error=error)
        finally:
            token = None
            self.active = False

    def current(self, identifier, revision, fingerprint):
        row = self.registry.get(identifier)
        if row is None or row["connection_revision"] != revision or fingerprint != self.policy.fingerprint:
            raise ContractError("CONNECTION_CHANGED", 409)
