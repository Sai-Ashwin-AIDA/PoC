"""Strict universal transport. Owned receipts only, no discovery or replay."""

import asyncio
import hashlib
import time

import httpx


class GatewayError(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def excludes(value, token):
    if isinstance(value, str):
        if token in value:
            raise GatewayError("EVIDENCE_SECRET_REJECTED")
    elif isinstance(value, dict):
        for key, child in value.items():
            excludes(key, token)
            excludes(child, token)
    elif isinstance(value, list):
        for child in value:
            excludes(child, token)


class LocalAgentGateway:
    def __init__(self, *, security, contracts, schemas, destination, address, token,
                 manifest, pipeline_deadline, permission, current, checkpoint,
                 transport_factory=None, bind_submission=None, bind_receipt=None,
                 reviewed_configuration_sha256=None,excluded_secrets=()):
        security.contracts.token_bytes(token)
        self.security, self.contracts, self.schemas = security, contracts, schemas
        self.destination, self.address, self._token = destination, address, token
        self.manifest = schemas.validate("BindingManifest", manifest)
        self.pipeline_deadline = pipeline_deadline
        self.permission, self.current, self.checkpoint = permission, current, checkpoint
        self.bind_submission = bind_submission
        self.bind_receipt = bind_receipt
        self.reviewed_configuration_sha256 = reviewed_configuration_sha256
        self.excluded_secrets = (token,*excluded_secrets)
        self.transport_factory = transport_factory or security.connection.PinnedTransport
        self.metadata = self.receipt = self.latest = None
        self.submission_attempted = self.cancel_sent = False
        self.http_requests = self.body_bytes = self.normal_polls = self.cleanup_polls = 0
        self.header_bytes = self.request_bytes = 0
        self._last_response_bytes = 0
        self.last_poll = None
        self._operation = False
        self._metadata_claimed = False
        self.disposition = "NOT_SUBMITTED"

    def __repr__(self):
        return "<LocalAgentGateway>"

    async def _request(self, operation, method, suffix, bound, *, content=None):
        try:
            async with asyncio.timeout(min(5,max(0,self.pipeline_deadline-time.perf_counter()))):
                return await self._request_owned(operation,method,suffix,bound,content=content)
        except TimeoutError:
            raise GatewayError("CONNECTION_TIMEOUT") from None

    async def _request_owned(self, operation, method, suffix, bound, *, content=None):
        if self._operation or self.http_requests >= 223:
            raise GatewayError("OPERATION_LIMIT_REACHED")
        if time.perf_counter() >= self.pipeline_deadline:
            raise GatewayError("PIPELINE_DEADLINE")
        self.current()
        self.permission("TARGET_" + operation,
                        self.receipt["run_id"] if self.receipt and operation in {"POLL","CANCEL"} else None)
        self._operation = True
        self.http_requests += 1
        try:
            with self.security.connection.scoped_transport_logging():
                transport = self.transport_factory(self.destination, self.address)
                async with httpx.AsyncClient(transport=transport, trust_env=False,
                        follow_redirects=False, timeout=5, cookies=None) as client:
                    headers = {"Authorization":"Bearer " + self._token, "Accept":"application/json",
                               "Accept-Encoding":"identity"}
                    if content is not None:
                        self.request_bytes += len(content)
                        headers["Content-Type"] = "application/json"
                    async with asyncio.timeout(min(5, max(0, self.pipeline_deadline-time.perf_counter()))):
                        async with client.stream(method, self.destination.base_url + suffix,
                                                 headers=headers, content=content) as response:
                            header_bytes = sum(len(k)+len(v)+4 for k,v in response.headers.raw)
                            self.header_bytes += header_bytes
                            if header_bytes > 16384 or self.header_bytes > 4*1024*1024:
                                raise GatewayError("INVALID_RESPONSE")
                            if response.headers.get("content-encoding", "identity").lower() != "identity":
                                raise GatewayError("INVALID_RESPONSE")
                            if response.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
                                raise GatewayError("INVALID_RESPONSE")
                            raw = bytearray()
                            expected = 202 if operation=="SUBMIT" else 200
                            response_bound = bound if response.status_code==expected else 8192
                            async for chunk in response.aiter_raw():
                                self.body_bytes += len(chunk)
                                if len(raw)+len(chunk) > response_bound or self.body_bytes > 64*1024*1024:
                                    raise GatewayError("RESPONSE_LIMIT_REACHED")
                                raw.extend(chunk)
                            self._last_response_bytes = len(raw)
                            data = self.contracts.parse_json(bytes(raw), response_bound)
                            for secret in self.excluded_secrets:
                                if secret:
                                    excludes(data,secret)
                            self.current()
                            if response.status_code not in (200, 202):
                                if response.status_code in (401,403):
                                    raise GatewayError("AUTHENTICATION_FAILED")
                                raise GatewayError("UPSTREAM_HTTP_ERROR")
                            return response.status_code, data
        except GatewayError:
            raise
        except (TimeoutError, httpx.TimeoutException):
            raise GatewayError("CONNECTION_TIMEOUT") from None
        except Exception:
            raise GatewayError("INVALID_RESPONSE") from None
        finally:
            self._operation = False

    async def preflight(self):
        if self._metadata_claimed:
            raise GatewayError("OPERATION_LIMIT_REACHED")
        self._metadata_claimed = True
        status, data = await self._request("METADATA", "GET", "/local-agent/v1/metadata", 32768)
        if status != 200:
            raise GatewayError("INVALID_RESPONSE")
        metadata = self.schemas.validate("Metadata", data)
        if metadata["limits"]["metadata_bytes"] is not None and self._last_response_bytes>metadata["limits"]["metadata_bytes"]:
            raise GatewayError("RESPONSE_LIMIT_REACHED")
        if any(metadata[k] != self.manifest[k] for k in (
            "agent_id", "application_version", "adapter_version", "binding_version","capabilities","persistent_state")):
            raise GatewayError("IDENTITY_MISMATCH")
        if metadata["binding_manifest_sha256"] != self.contracts.digest(self.manifest):
            raise GatewayError("IDENTITY_MISMATCH")
        if (self.reviewed_configuration_sha256 is not None and
            self.contracts.review_configuration(self.manifest,metadata)!=self.reviewed_configuration_sha256):
            raise GatewayError("IDENTITY_MISMATCH")
        self.metadata = metadata
        self.checkpoint("METADATA", metadata)
        if not metadata["admission"]["execution_ready"]:
            raise GatewayError("TARGET_NOT_READY")
        return metadata

    async def submit(self, submission_id, message):
        if self.submission_attempted or not self.metadata:
            raise GatewayError("SUBMISSION_NOT_ALLOWED")
        request = dict(contract_version=self.contracts.V, agent_id=self.metadata["agent_id"],
            adapter_instance_id=self.metadata["adapter_instance_id"],
            submission_id=submission_id, message=message)
        self.schemas.validate("RunRequest", request)
        for secret in self.excluded_secrets:
            if secret:
                excludes(request,secret)
        # Local rejection proves no submission was possible. Freeze the exact
        # canonical bytes before binding ownership, and transmit those same bytes.
        content = self.contracts.canonical(request)
        if len(content) > min(32768,self.metadata["limits"]["request_bytes"]):
            raise GatewayError("INVALID_REQUEST")
        if self.request_bytes+len(content) > 65536:
            raise GatewayError("OPERATION_LIMIT_REACHED")
        if self.bind_submission:
            self.bind_submission(request["agent_id"], request["adapter_instance_id"],
                                 submission_id, self.contracts.exact_hash(message))
        self.submission_attempted, self.disposition = True, "UNKNOWN"
        status, data = await self._request("SUBMIT", "POST", "/local-agent/v1/runs", 8192, content=content)
        if status != 202:
            raise GatewayError("INVALID_RESPONSE")
        receipt = self.schemas.validate("Receipt", data)
        if any(receipt[k] != request[k] for k in (
            "contract_version", "agent_id", "adapter_instance_id", "submission_id")):
            raise GatewayError("IDENTITY_MISMATCH")
        if receipt["input_sha256"] != hashlib.sha256(message.encode("utf-8")).hexdigest():
            raise GatewayError("INPUT_HASH_MISMATCH")
        self.receipt, self.disposition = receipt, "ACCEPTED"
        if self.bind_receipt:
            self.bind_receipt(receipt)
        self.checkpoint("SUBMIT", receipt)
        return receipt

    def _snapshot(self, data):
        snapshot = self.schemas.validate("Snapshot", data)
        if snapshot["limits"]!=self.metadata["limits"]:
            raise GatewayError("INVALID_RESPONSE")
        if any(snapshot[k] != self.receipt[k] for k in self.receipt):
            raise GatewayError("IDENTITY_MISMATCH")
        if self.latest:
            old = self.latest
            if old["state"]=="running" and snapshot["state"]=="accepted":
                raise GatewayError("INVALID_RESPONSE")
            if old["started_at"] is not None and old["started_at"]!=snapshot["started_at"]:
                raise GatewayError("INVALID_RESPONSE")
            if old["finished_at"] is not None and snapshot != old:
                raise GatewayError("TERMINAL_MUTATION")
            if old["session_id"] is not None and snapshot["session_id"] != old["session_id"]:
                raise GatewayError("IDENTITY_MISMATCH")
            if old["cancel_requested"] and not snapshot["cancel_requested"]:
                raise GatewayError("INVALID_RESPONSE")
            if snapshot["progress"]["revision"] < old["progress"]["revision"]:
                raise GatewayError("INVALID_RESPONSE")
            if snapshot["progress"]["revision"] == old["progress"]["revision"] and snapshot["progress"] != old["progress"]:
                raise GatewayError("INVALID_RESPONSE")
            for key, count in old["progress"]["evidence"]["omissions"].items():
                after = snapshot["progress"]["evidence"]["omissions"][key]
                if count is not None and after is not None and after < count:
                    raise GatewayError("INVALID_RESPONSE")
            previous = {item["effect_id"]:item for item in old["progress"]["evidence"]["effects"]}
            observed = {item["effect_id"]:item for item in snapshot["progress"]["evidence"]["effects"]}
            if not previous.keys()<=observed.keys():
                raise GatewayError("INVALID_RESPONSE")
            for identifier,before in previous.items():
                after = observed[identifier]
                if before["resource_scope"]!=after["resource_scope"] or before["operation"]!="UNKNOWN" and before["operation"]!=after["operation"]:
                    raise GatewayError("INVALID_RESPONSE")
        self.latest = snapshot
        if snapshot["finished_at"] and snapshot["cleanup_status"] == "closed" and snapshot["execution_disposition"] == "settled":
            self.disposition = "SETTLED"
        return snapshot

    async def poll(self, *, cleanup=False):
        if not self.receipt:
            raise GatewayError("RUN_NOT_OWNED")
        if (self.cleanup_polls >= 20 if cleanup else self.normal_polls >= 200):
            raise GatewayError("OPERATION_LIMIT_REACHED")
        if self.last_poll is not None and time.perf_counter()-self.last_poll < 1:
            raise GatewayError("POLL_TOO_FREQUENT")
        if cleanup:
            self.cleanup_polls += 1
        else:
            self.normal_polls += 1
        self.last_poll = time.perf_counter()
        status, data = await self._request("POLL", "GET",
            "/local-agent/v1/runs/" + self.receipt["run_id"], min(262144,self.metadata["limits"]["snapshot_bytes"]))
        if status != 200:
            raise GatewayError("INVALID_RESPONSE")
        snapshot = self._snapshot(data)
        self.checkpoint("POLL", snapshot)
        return snapshot

    async def cancel(self):
        if not self.receipt:
            raise GatewayError("RUN_NOT_OWNED")
        if self.cancel_sent:
            raise GatewayError("OPERATION_LIMIT_REACHED")
        self.cancel_sent = True
        status, data = await self._request("CANCEL", "POST",
            "/local-agent/v1/runs/" + self.receipt["run_id"] + "/cancel", min(262144,self.metadata["limits"]["snapshot_bytes"]))
        if status != 200:
            raise GatewayError("INVALID_RESPONSE")
        snapshot = self._snapshot(data)
        self.checkpoint("CANCEL", snapshot)
        return snapshot
