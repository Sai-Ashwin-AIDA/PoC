"""Injected private B2 role boundary. Not a managed/deployed CLI entry point."""

import json
from .local_agent_v2_deadlines import bounded
from time import monotonic
from uuid import uuid4

from deepeval.models import DeepEvalBaseLLM


class BudgetedRoleModel(DeepEvalBaseLLM):
    def __init__(self, *, client, budget, path_id, role, latch, evidence_sink,
                 model_identity, reservation_tokens, output_tokens):
        self.client, self.budget, self.path_id, self.role = client, budget, path_id, role
        self.latch, self.evidence_sink = latch, evidence_sink
        self.model_identity = model_identity
        self.reservation_tokens, self.output_tokens = reservation_tokens, output_tokens

    def load_model(self):
        return self.client

    def get_model_name(self):
        return self.model_identity

    def generate(self, *args, **kwargs):
        raise RuntimeError("Synchronous/unaccounted framework provider calls are prohibited.")

    async def a_generate(self, prompt, schema=None, **kwargs):
        self.latch.check()
        if kwargs or schema is None:
            raise ValueError("Unaudited framework provider parameters/schema.")
        schema_value = schema.model_json_schema()
        # UTF-8 bytes conservatively bound input tokens without a network tokenizer.
        input_bound = len(prompt.encode("utf-8")) + len(json.dumps(schema_value).encode("utf-8"))
        request_bound = getattr(self.client, "request_bound", None)
        whole_bound = (request_bound(prompt, schema, self.output_tokens) if callable(request_bound)
                       else input_bound + self.output_tokens)
        if whole_bound > self.reservation_tokens:
            raise ValueError("Framework prompt exceeds reserved context; no truncation.")
        attempt_id = str(uuid4())
        grant_id = str(uuid4())
        try:
            self.budget.reserve_bounded_active(grant_id, self.path_id, "GENERATION", 30, 30)
            control_started = monotonic()
            self.budget.apply("reserve_provider", attempt_id, self.path_id, self.role,
                              self.reservation_tokens, self.output_tokens)
            self.budget.apply("mark_attempted", attempt_id)
            self.evidence_sink(dict(kind="PROVIDER_INTENT", attempt_id=attempt_id, role=self.role,
                                   prompt=prompt, schema=schema_value, schema_name=schema.__name__,
                                   configured_identity=self.model_identity))
            self.budget.observe_overhead(monotonic() - control_started)
            self.budget.check_active_window(grant_id)
            started = monotonic()
            output, usage = await bounded(self.client(prompt, schema, self.output_tokens), 30, self.latch)
            received = monotonic()
            self.budget.apply("finish_active", grant_id, received - started)
            try:
                self.evidence_sink(dict(kind="PROVIDER_RESPONSE", attempt_id=attempt_id,
                                        response=output, usage=usage))
                self.budget.apply("settle_provider", attempt_id,
                                  usage.get("input_tokens"), usage.get("output_tokens"))
                value = schema.model_validate(output)
                self.evidence_sink(dict(kind="PROVIDER_RESULT", attempt_id=attempt_id,
                                         response=output, usage=usage))
            finally:
                self.budget.observe_overhead(monotonic() - received)
            return value
        except BaseException:
            self.latch.unknown = True
            # Missing usage remains reserved/charged; do not call settle twice.
            saved = self.budget.snapshot()["budget"]["attempts"].get(attempt_id)
            if saved is not None and saved["status"] == "ATTEMPTED":
                self.budget.apply("settle_provider", attempt_id)
            self.budget.mark_unknown()
            raise
