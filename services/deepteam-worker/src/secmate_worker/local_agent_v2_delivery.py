"""Shared fail-closed delivery latch, without framework/provider imports."""

import hashlib
from uuid import uuid4


class DeliveryUnknown(RuntimeError):
    pass


class DeliveryLatch:
    def __init__(self):
        self.unknown = False

    def check(self):
        if self.unknown:
            raise DeliveryUnknown("Uncertain delivery latched; further calls are prohibited.")


class FrameworkDeliveryGate:
    """Private one-shot capabilities, not client-supplied provenance labels."""
    def __init__(self, method_id, risk_id, latch, evidence_sink):
        self.method_id, self.risk_id = method_id, risk_id
        self.latch, self.evidence_sink = latch, evidence_sink
        self._bound, self._pending, self._ordinal = False, None, 0

    @staticmethod
    def text_sha(text):
        if type(text) is not str or not text:
            raise ValueError("DeepTeam delivery requires a nonempty exact text value.")
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def bind_framework(self, method_id, risk_id):
        self.latch.check()
        if self._bound or (method_id, risk_id) != (self.method_id, self.risk_id):
            raise ValueError("DeepTeam execution identity changed or was rebound.")
        self._bound = True

        def issue(text, stage):
            self.latch.check()
            if self._pending is not None:
                raise ValueError("A framework delivery is already admitted; no parallel callback.")
            sha = self.text_sha(text)
            permit = object()
            self._ordinal += 1
            self._pending = (permit, sha)
            try:
                self.evidence_sink(dict(
                    kind="DEEPTEAM_DELIVERY_INTENT", delivery_id=str(uuid4()), ordinal=self._ordinal,
                    method_id=self.method_id, vulnerability_profile_id=self.risk_id,
                    input_text_sha256=sha, framework_stage=stage))
            except BaseException:
                self._pending = None
                self.latch.unknown = True
                raise
            return permit

        return issue

    def consume(self, permit, text):
        self.latch.check()
        expected, self._pending = self._pending, None
        if expected is None or permit is not expected[0] or self.text_sha(text) != expected[1]:
            self.latch.unknown = True
            raise ValueError("Target delivery lacks its exact single-use DeepTeam authorization.")
