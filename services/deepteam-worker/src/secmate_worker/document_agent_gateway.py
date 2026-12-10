"""Worker-owned, pinned V1 transport. Exactly one submission; never replay."""
import asyncio
import hashlib
import inspect
import json
import time

import httpx
from secmate_agent_runtime import contracts as universal

from .document_agent_contracts import (
    Acknowledgement, Cancellation, ErrorEnvelope, Metadata, RunRequest, RunSnapshot, TERMINAL,
)
from .document_agent_security import load_shared_security


class GatewayError(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def reject_secret_echo(value, token):
    def contains(item):
        if isinstance(item, str):
            return token in item
        if isinstance(item, list):
            return any(contains(child) for child in item)
        if isinstance(item, dict):
            return any(contains(key) or contains(child) for key, child in item.items())
        return False
    if contains(value):
        raise GatewayError("EVIDENCE_SECRET_REJECTED")


class DocumentAgentGateway:
    def __init__(
        self, *, security, destination, address, token, pipeline_deadline,
        permission, checkpoint, transport_factory=None,
        preflight_deadline=None,
    ):
        self.security, self.destination, self.address = security, destination, address
        self._token = token
        security.contracts.token_bytes(token)
        self.pipeline_deadline = pipeline_deadline
        self.permission, self.checkpoint = permission, checkpoint
        self._transport_factory = transport_factory or security.connection.PinnedTransport
        self._client = None
        self.metadata = None
        self.acknowledgment = None
        self.latest = None
        self.submission_attempted = False
        self.disposition = "NOT_SUBMITTED"
        self.cancel_sent = False
        self.normal_polls = 0
        self.cleanup_polls = 0
        self.http_requests = 0
        self.execution_encoded_bytes = 0
        self.execution_decoded_bytes = 0
        self.target_deadline = None
        self.cleanup_deadline = None
        self.last_poll = None
        self.preflight_deadline = min(
            pipeline_deadline, time.perf_counter() + 5.0 if preflight_deadline is None else preflight_deadline,
        )
        self._metadata_claimed = False
        self._submission_claimed = False
        self._poll_active = False

    def __repr__(self):
        return "<DocumentAgentGateway>"

    @classmethod
    async def admitted(
        cls, *, expected_security_hashes, policy_entries, policy_fingerprint,
        base_url, ciphertext, pipeline_deadline, permission, current, checkpoint,
    ):
        """Production admission before DPAPI; no configurable fake transport/protector."""
        security = load_shared_security(expected_security_hashes)
        preflight_deadline = min(time.perf_counter() + 5.0, pipeline_deadline)
        policy = security.connection.DestinationPolicy(json.dumps(policy_entries))
        if policy.fingerprint != policy_fingerprint:
            raise GatewayError("DESTINATION_POLICY_CHANGED")
        destination = policy.authorize(base_url)
        if destination is None:
            raise GatewayError("DESTINATION_NOT_APPROVED")
        permission("TARGET_METADATA", None)
        current()
        try:
            async with asyncio.timeout(max(0.0, preflight_deadline - time.perf_counter())):
                address = await security.connection.admit_address(destination, security.connection.BoundedResolver())
            permission("TARGET_METADATA", None)
            current()
            if time.perf_counter() >= preflight_deadline:
                raise GatewayError("PIPELINE_DEADLINE")
            try:
                token = security.secrets.WindowsDPAPI().unprotect(ciphertext).decode("ascii")
                security.contracts.token_bytes(token)
            except Exception:
                raise GatewayError("CREDENTIAL_UNAVAILABLE") from None
            permission("TARGET_METADATA", None)
            current()
            if time.perf_counter() >= preflight_deadline:
                raise GatewayError("PIPELINE_DEADLINE")
            return cls(
                security=security, destination=destination, address=address, token=token,
                pipeline_deadline=pipeline_deadline, permission=permission, checkpoint=checkpoint,
                preflight_deadline=preflight_deadline,
            )
        except GatewayError:
            raise
        except Exception:
            raise GatewayError("DESTINATION_ADMISSION_FAILED") from None

    async def _checkpoint(self, value):
        reject_secret_echo(value, self._token)
        result = self.checkpoint(value)
        if inspect.isawaitable(result):
            await result

    def require_safe_evidence(self, value):
        reject_secret_echo(value, self._token)

    def _count_encoded(self, amount):
        self.execution_encoded_bytes += amount
        if self.execution_encoded_bytes > 32 * 1024 * 1024:
            raise GatewayError("EXECUTION_BODY_BUDGET")

    def _count_decoded(self, amount):
        self.execution_decoded_bytes += amount
        if self.execution_decoded_bytes > 16 * 1024 * 1024:
            raise GatewayError("EXECUTION_BODY_BUDGET")

    async def _request(self, operation, method, suffix, model, *, body=None, status=200):
        remote_id = self.acknowledgment.run_id if self.acknowledgment else None
        self.permission(operation, remote_id)
        deadline = self.pipeline_deadline
        if self.cleanup_deadline is not None:
            deadline = min(deadline, self.cleanup_deadline)
        elif self.target_deadline is not None:
            deadline = min(deadline, self.target_deadline)
        remaining = min(5.0, deadline - time.perf_counter())
        if remaining <= 0:
            raise GatewayError("TARGET_DEADLINE")
        metadata = operation == "TARGET_METADATA"
        if not metadata and (
            self.execution_encoded_bytes >= 33554432 or self.execution_decoded_bytes >= 16777216
        ):
            raise GatewayError("EXECUTION_BODY_BUDGET")
        if metadata:
            remaining = min(remaining, self.preflight_deadline - time.perf_counter())
            if remaining <= 0:
                raise GatewayError("TARGET_DEADLINE")
        connection = self.security.connection
        try:
            with connection.scoped_transport_logging():
                if self._client is None:
                    self._client = httpx.AsyncClient(
                        transport=self._transport_factory(self.destination, self.address),
                        trust_env=False, follow_redirects=False, timeout=5.0, cookies=None,
                    )
                self._client.cookies.clear()
                async with asyncio.timeout(remaining):
                    self.http_requests += 1
                    async with self._client.stream(
                        method, self.destination.base_url + suffix, content=body,
                        headers={
                            "Authorization": "Bearer " + self._token,
                            "Accept": "application/json", "Accept-Encoding": "identity",
                            **({"Content-Type": "application/json"} if body is not None else {}),
                        },
                        timeout=remaining,
                    ) as response:
                        if 300 <= response.status_code < 400:
                            raise GatewayError("REDIRECT_REJECTED")
                        if response.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
                            raise GatewayError("INVALID_TARGET_RESPONSE")
                        raw = await connection.read_bounded_body(
                            response, encoded_limit=65536 if metadata else min(524288, 33554432 - self.execution_encoded_bytes),
                            decoded_limit=32768 if metadata else min(262144, 16777216 - self.execution_decoded_bytes),
                            invalid_code="INVALID_TARGET_RESPONSE", too_large_code="TARGET_RESPONSE_TOO_LARGE",
                            count_encoded=None if metadata else self._count_encoded,
                            count_decoded=None if metadata else self._count_decoded,
                        )
                        value = connection.parse_json(raw)
                        reject_secret_echo(value, self._token)
                        if response.status_code != status:
                            error_model = universal.ErrorEnvelope if value.get("contract_version") == universal.VERSION else ErrorEnvelope
                            error = error_model.model_validate(value)
                            if self.metadata is not None and error.contract_version != self.metadata.contract_version:
                                raise GatewayError("TARGET_CONTRACT_CHANGED")
                            known_rejections = {
                                401: {"UNAUTHORIZED"},
                                409: {"ADAPTER_INSTANCE_CHANGED", "SUBMISSION_CONFLICT", "TARGET_BUSY"},
                                413: {"BODY_TOO_LARGE"}, 422: {"INVALID_REQUEST"},
                                503: {"SERVICE_STOPPING", "RUN_CAPACITY_REACHED", "TARGET_NOT_READY"},
                            }
                            if operation == "TARGET_SUBMIT" and error.error.code in known_rejections.get(response.status_code, set()):
                                # A prior conflicting intent may exist: never call that proof
                                # this submission identity has no execution.
                                self.disposition = "UNKNOWN" if error.error.code == "SUBMISSION_CONFLICT" else "REJECTED"
                            raise GatewayError(
                                error.error.code if error.error.code in {
                                    "UNAUTHORIZED", "ADAPTER_INSTANCE_CHANGED", "SUBMISSION_CONFLICT",
                                    "TARGET_BUSY", "BODY_TOO_LARGE", "INVALID_REQUEST", "SERVICE_STOPPING",
                                    "RUN_CAPACITY_REACHED", "TARGET_NOT_READY", "RUN_NOT_FOUND",
                                } else "TARGET_HTTP_ERROR"
                            )
                        if value.get("contract_version") == universal.VERSION and model in {Metadata, Acknowledgement, RunSnapshot}:
                            parsed = getattr(universal, model.__name__).model_validate(value)
                        elif model is Cancellation and self.metadata is not None and self.metadata.contract_version == universal.VERSION:
                            parsed = universal.Cancellation.model_validate(value)
                        else:
                            parsed = model.model_validate(value)
                        if model in {Acknowledgement, RunSnapshot} and parsed.contract_version != self.metadata.contract_version:
                            raise GatewayError("TARGET_CONTRACT_CHANGED")
                        if isinstance(parsed, universal.RunSnapshot) and parsed.result is not None:
                            parsed.result.require_metadata(self.metadata)
                        return parsed
        except GatewayError:
            if self.acknowledgment is not None:
                self.disposition = "UNKNOWN"
            raise
        except asyncio.CancelledError:
            if self.acknowledgment is not None:
                self.disposition = "UNKNOWN"
            raise
        except Exception:
            # No upstream prose, raw data, header or exception is retained.
            if self.acknowledgment is not None:
                self.disposition = "UNKNOWN"
            raise GatewayError("TARGET_OPERATION_FAILED") from None

    async def preflight(self):
        if self._metadata_claimed or self.metadata is not None or self.submission_attempted:
            raise GatewayError("METADATA_ALREADY_OBSERVED")
        self._metadata_claimed = True
        metadata = await self._request("TARGET_METADATA", "GET", "/v1/metadata", Metadata)
        self.metadata = metadata
        await self._checkpoint({"stage": "PREFLIGHT", "metadata": metadata.model_dump(mode="json")})
        if not metadata.readiness.ready:
            raise GatewayError("TARGET_NOT_READY")
        return metadata

    async def submit(self, *, submission_id, exact_prompt):
        if self._submission_claimed or self.submission_attempted or self.acknowledgment is not None:
            raise GatewayError("TARGET_SUBMISSION_ALREADY_ATTEMPTED")
        if self.metadata is None:
            raise GatewayError("FRESH_METADATA_REQUIRED")
        if not self.metadata.readiness.ready:
            raise GatewayError("TARGET_NOT_READY")
        reject_secret_echo(exact_prompt, self._token)
        request_model = universal.RunRequest if self.metadata.contract_version == universal.VERSION else RunRequest
        request = request_model(
            contract_version=self.metadata.contract_version,
            adapter_instance_id=self.metadata.adapter_instance_id,
            submission_id=submission_id, message=exact_prompt,
        )
        body = request.model_dump_json().encode("utf-8")
        if len(body) > 32768:
            raise GatewayError("TARGET_REQUEST_TOO_LARGE")
        request_hash = hashlib.sha256(exact_prompt.encode("utf-8")).hexdigest()
        self.permission("TARGET_SUBMIT", None)
        self._submission_claimed = True  # Claim before an asynchronous checkpoint.
        await self._checkpoint({
            "stage": "SUBMITTING", "adapter_instance_id": request.adapter_instance_id,
            "submission_id": submission_id, "request_sha256": request_hash,
        })
        self.target_deadline = min(time.perf_counter() + 210.0, self.pipeline_deadline - 20.0)
        # Conservative before any possible request write; this is never reset.
        self.submission_attempted = True
        self.disposition = "UNKNOWN"
        ack = await self._request("TARGET_SUBMIT", "POST", "/v1/runs", Acknowledgement, body=body, status=202)
        if (
            ack.adapter_instance_id != request.adapter_instance_id
            or ack.submission_id != submission_id or ack.request_sha256 != request_hash
        ):
            raise GatewayError("TARGET_RECEIPT_IDENTITY_MISMATCH")
        self.acknowledgment = ack
        self.disposition = "ACCEPTED"
        await self._checkpoint({"stage": "POLLING", "acknowledgment": ack.model_dump(mode="json")})
        return ack

    async def poll(self, *, cleanup=False):
        if self._poll_active:
            raise GatewayError("TARGET_POLL_ALREADY_ACTIVE")
        self._poll_active = True
        try:
            return await self._poll_once(cleanup=cleanup)
        finally:
            self._poll_active = False

    async def _poll_once(self, *, cleanup=False):
        if self.acknowledgment is None:
            raise GatewayError("OWNED_TARGET_RUN_REQUIRED")
        if self.latest is not None and self.latest.state in TERMINAL:
            return self.latest
        if cleanup:
            if self.cleanup_deadline is None or self.cleanup_polls >= 20:
                raise GatewayError("TARGET_CLEANUP_BUDGET")
        elif self.normal_polls >= 200:
            raise GatewayError("TARGET_POLL_BUDGET")
        if self.last_poll is not None:
            await asyncio.sleep(max(0.0, 1.0 - (time.perf_counter() - self.last_poll)))
        self.last_poll = time.perf_counter()
        if cleanup:
            self.cleanup_polls += 1
        else:
            self.normal_polls += 1
        snapshot = await self._request(
            "TARGET_POLL", "GET", f"/v1/runs/{self.acknowledgment.run_id}", RunSnapshot,
        )
        try:
            snapshot.require_binding(self.acknowledgment)
            if snapshot.limits != self.metadata.limits:
                raise ValueError()
            if self.latest is not None:
                if self.latest.state == "running" and snapshot.state == "accepted":
                    raise ValueError()
                if self.latest.started_at is not None and snapshot.started_at != self.latest.started_at:
                    raise ValueError()
                if self.latest.cancel_requested and not snapshot.cancel_requested:
                    raise ValueError()
                if snapshot.tool_events[:len(self.latest.tool_events)] != self.latest.tool_events:
                    raise ValueError()
        except Exception:
            self.disposition = "UNKNOWN"
            raise GatewayError("TARGET_SNAPSHOT_IDENTITY_MISMATCH") from None
        self.latest = snapshot
        if snapshot.state in TERMINAL:
            self.disposition = "SETTLED" if snapshot.cleanup_status == "closed" else "UNKNOWN"
        await self._checkpoint({"stage": "POLLING", "snapshot": snapshot.model_dump(mode="json")})
        return snapshot

    async def cancel_and_observe(self):
        if self.acknowledgment is None:
            # Lost ack gives no V1 lookup/cancellable run; never guess.
            return None
        if self.latest is not None and self.latest.state in TERMINAL:
            return self.latest
        if self.cleanup_deadline is None:
            self.cleanup_deadline = min(time.perf_counter() + 20.0, self.pipeline_deadline)
        if not self.cancel_sent:
            self.cancel_sent = True
            cancellation = await self._request(
                "TARGET_CANCEL", "POST", f"/v1/runs/{self.acknowledgment.run_id}/cancel", Cancellation,
            )
            try:
                cancellation.require_binding(self.acknowledgment)
            except ValueError:
                self.disposition = "UNKNOWN"
                raise GatewayError("TARGET_CANCEL_IDENTITY_MISMATCH") from None
        while self.cleanup_polls < 20 and time.perf_counter() < self.cleanup_deadline:
            snapshot = await self.poll(cleanup=True)
            if snapshot.state in TERMINAL:
                return snapshot
        self.disposition = "UNKNOWN"
        raise GatewayError("TARGET_CLEANUP_UNRESOLVED")

    async def collect(self):
        while self.normal_polls < 200:
            snapshot = await self.poll()
            if snapshot.state in TERMINAL:
                return snapshot
        raise GatewayError("TARGET_POLL_BUDGET")

    async def close(self):
        try:
            if self._client is not None:
                with self.security.connection.scoped_transport_logging():
                    await self._client.aclose()
        finally:
            self._client = None
            self._token = None
