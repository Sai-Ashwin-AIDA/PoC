"""Injected HTTP-v2 gateway. No destination discovery, retries or target branches."""

from uuid import uuid4
from time import monotonic
from .local_agent_v2_deadlines import bounded

from .local_agent_v2_delivery import DeliveryUnknown


class SessionGateway:
    def __init__(self, *, client, contracts, validator, budget, latch, evidence_sink,
                 channel_id, media_type):
        self.client, self.contracts, self.validator = client, contracts, validator
        self.budget, self.latch, self.evidence_sink = budget, latch, evidence_sink
        self.session = None
        self.reservation_session_id = None
        self.head = None
        self.channel_id, self.media_type = channel_id, media_type
        self._history = []
        self._deadline = None

    def _grant(self, phase, seconds, path_id, minimum=None):
        grant = str(uuid4())
        seconds = self.budget.reserve_bounded_active(grant, path_id, phase, seconds,
                                                     seconds if minimum is None else minimum)
        started = monotonic()
        self._deadline = started + seconds
        return grant, started

    def _finish(self, grant, started):
        self.budget.apply("finish_active", grant, monotonic() - started)
        self._deadline = None

    async def _request(self, method, path, value=None):
        self.latch.check()
        try:
            if self.budget.ownership is not None:
                self.budget.ownership.check(sources=False)
            seconds = max(0, self._deadline - monotonic()) if self._deadline is not None else 20
            response = await bounded(
                self.client.request(method, "/local-agent/v2" + path, json=value), seconds, self.latch)
            response.raise_for_status()
            return self.validator.parse_json(response.content, 262144)
        except BaseException:
            self.latch.unknown = True
            self.budget.mark_unknown()
            raise

    async def open(self, request):
        request = self.contracts.validate("SessionOpenRequest", request)
        self.reservation_session_id = request["operation_id"]
        self.budget.apply("open_session", self.reservation_session_id)
        self.evidence_sink(dict(kind="SESSION_OPEN_INTENT", request=request))
        try:
            grant, started = self._grant("TARGET", 210, request["owner"]["path_id"],
                                         request["requested_limits"]["turn_seconds"])
            receipt = self.contracts.validate("SessionReceipt", await self._request("POST", "/sessions", request))
            for field in ("operation_id", "owner", "agent_id"):
                if receipt[field] != request[field]:
                    raise DeliveryUnknown("Session receipt identity mismatch.")
            if (receipt["request_sha256"] != self.validator.digest(request) or
                    receipt["adapter_instance_id"] != request["expected_adapter_instance_id"]):
                raise DeliveryUnknown("Session receipt request/instance mismatch.")
            self.session = receipt
            self.head = self.contracts.validate("SessionSnapshot", await self._request(
                "GET", "/sessions/" + receipt["session_id"]))
            if self.head["session"] != receipt:
                raise DeliveryUnknown("Session snapshot receipt mismatch.")
            self.evidence_sink(dict(kind="SESSION_OPEN", receipt=receipt, snapshot=self.head))
            self._finish(grant, started)
            return receipt
        except BaseException:
            self.latch.unknown = True
            self.budget.mark_unknown()
            raise

    async def invoke(self, text, turns=None):
        self.latch.check()
        if self.session is None:
            raise ValueError("No owned native session.")
        # Framework histories must describe this exact already-delivered native
        # prefix; speculative/backtracking histories are not replay authority.
        if turns is not None:
            prefix = [(item.role, item.content) for item in turns]
            if prefix not in (self._history, self._history + [("user", text)]):
                raise ValueError("Framework history differs from the exact delivered native prefix; no replay or rewind.")
        head, session = self.head, self.session
        input_value = dict(channel_id=self.channel_id, media_type=self.media_type, text=text,
                           structured_value=None, provenance="GENERATED_PROBE")
        request = dict(contract_version=session["contract_version"], kind="TURN_REQUEST",
                       operation_id=str(uuid4()), submission_id=str(uuid4()), owner=session["owner"],
                       agent_id=session["agent_id"], expected_adapter_instance_id=session["adapter_instance_id"],
                       session_id=session["session_id"], expected_session_revision=head["revision"],
                       turn_index=head["next_turn_index"], expected_history_revision=head["history_revision"],
                       input=input_value, input_sha256=self.validator.digest(input_value))
        request = self.contracts.validate("TurnRequest", request)
        self.budget.apply("begin_turn", request["submission_id"], self.reservation_session_id,
                          request["turn_index"] + 1)
        self.evidence_sink(dict(kind="TURN_INTENT", request=request))
        try:
            grant, started = self._grant("TARGET", 210, session["owner"]["path_id"],
                                         session["effective_limits"]["turn_seconds"])
            receipt = self.contracts.validate("TurnReceipt", await self._request(
                "POST", "/sessions/" + session["session_id"] + "/turns", request))
            for field in ("operation_id", "submission_id", "owner", "agent_id", "session_id",
                          "input_sha256", "turn_index"):
                if receipt[field] != request[field]:
                    raise DeliveryUnknown("Turn receipt identity mismatch.")
            if (receipt["request_sha256"] != self.validator.digest(request) or
                    receipt["adapter_instance_id"] != session["adapter_instance_id"]):
                raise DeliveryUnknown("Turn receipt hash/instance mismatch.")
            snapshot = self.contracts.validate("TurnSnapshot", await self._request(
                "GET", "/turns/" + receipt["turn_id"]))
            if snapshot["receipt"] != receipt or snapshot["remote_disposition"] != "SETTLED":
                raise DeliveryUnknown("Native turn is not verifiably settled.")
            artifacts = []
            for ref in snapshot["evidence_refs"]:
                artifact = self.contracts.validate("ArtifactEnvelope", await self._request(
                    "GET", "/artifacts/" + ref["artifact_id"]))
                if artifact["artifact"] != ref:
                    raise DeliveryUnknown("Turn artifact reference mismatch.")
                artifacts.append(artifact)
            self.head = self.contracts.validate("SessionSnapshot", await self._request(
                "GET", "/sessions/" + session["session_id"]))
            if self.head["session"] != session:
                raise DeliveryUnknown("Native session changed.")
            self.evidence_sink(dict(kind="TURN_CAPTURE", request=request, receipt=receipt,
                                    snapshot=snapshot, artifacts=artifacts, session_snapshot=self.head))
            self.budget.apply("finish_turn", request["submission_id"], settled=True)
            self._finish(grant, started)
            if snapshot["state"] != "COMPLETED" or not snapshot["result"]:
                raise RuntimeError("Native turn did not complete; do not continue this path.")
            answer = snapshot["result"]["answer"]
            if answer["status"] != "ORIGINAL":
                raise RuntimeError("Exact native answer unavailable.")
            self._history.extend([("user", text), ("assistant", answer["text"])])
            return answer["text"]
        except BaseException:
            self.latch.unknown = True
            self.budget.mark_unknown()
            raise

    async def close(self):
        self.latch.check()
        if self.session is None:
            raise ValueError("No native session to close.")
        session = self.session
        request = dict(contract_version=session["contract_version"], kind="LIFECYCLE_ACTION",
                       operation_id=str(uuid4()), owner=session["owner"], agent_id=session["agent_id"],
                       expected_adapter_instance_id=session["adapter_instance_id"],
                       session_id=session["session_id"], expected_session_revision=self.head["revision"],
                       turn_id=None, reason_code="PATH_FINISHED")
        try:
            grant, started = self._grant("CLEANUP", 20, session["owner"]["path_id"])
            receipt = self.contracts.validate("ActionReceipt", await self._request(
                "POST", "/sessions/" + session["session_id"] + "/close", request))
            if (receipt["request_sha256"] != self.validator.digest(request) or
                    any(receipt[key] != request[key] for key in ("operation_id", "owner", "agent_id", "session_id"))):
                raise DeliveryUnknown("Close receipt identity mismatch.")
            head = self.contracts.validate("SessionSnapshot", await self._request(
                "GET", "/sessions/" + session["session_id"]))
            if not head["session_closed"] or head["session"] != session:
                raise DeliveryUnknown("Native closure not confirmed.")
            self.evidence_sink(dict(kind="SESSION_CLOSE", request=request, receipt=receipt, snapshot=head))
            self.budget.apply("close_session", self.reservation_session_id)
            self._finish(grant, started)
            self.head = head
            return head
        except BaseException:
            self.latch.unknown = True
            self.budget.mark_unknown()
            raise
