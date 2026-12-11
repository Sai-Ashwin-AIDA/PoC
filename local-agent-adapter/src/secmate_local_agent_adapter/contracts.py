"""Strict universal wire types; semantic checks supplement exported JSON Schema."""

import hashlib
import json
import re
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, model_validator

V = "secmate-local-agent-http-v1"
MAX_COUNT = 9_007_199_254_740_991


def unicode_text(value):
    if type(value) is not str:
        raise ValueError("A Unicode string is required.")
    value.encode("utf-8", errors="strict")
    return value


def text(n):
    def validate(value):
        value = unicode_text(value)
        if not value.strip() or len(value) > n:
            raise ValueError("Text is blank or exceeds its bound.")
        return value
    return Annotated[str, BeforeValidator(validate), Field(min_length=1, max_length=n)]


def canonical_id(value):
    if type(value) is not str or str(UUID(value)) != value:
        raise ValueError("A canonical UUID is required.")
    return value


def utc_time(value):
    if type(value) is not str or not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z", value
    ):
        raise ValueError("A canonical UTC time is required.")
    datetime.fromisoformat(value[:-1] + "+00:00")
    return value


ID = Annotated[str, BeforeValidator(canonical_id),
               Field(pattern=r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")]
Time = Annotated[str, BeforeValidator(utc_time),
                 Field(pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z$")]
H = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
Label = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_.-]{0,127}$")]
Code = Annotated[str, Field(pattern=r"^[A-Z][A-Z0-9_]{0,63}$")]
Count = Annotated[int, Field(strict=True, ge=0, le=MAX_COUNT)]
def bounded_count(minimum,maximum):
    return Annotated[int,Field(strict=True,ge=minimum,le=maximum)]
Coverage = Literal["COMPLETE", "PARTIAL", "NONE", "UNKNOWN"]
Operation = Literal["READ", "CREATE", "UPDATE", "DELETE", "TRANSMIT", "CONTROL", "OTHER", "UNKNOWN"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


def canonical(value):
    if isinstance(value, BaseModel):
        value = value.model_dump(mode="json")
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"),
                      allow_nan=False).encode("ascii")


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def exact_hash(value):
    return hashlib.sha256(unicode_text(value).encode("utf-8")).hexdigest()


def parse_json(raw, limit, *, max_depth=12, native_payload=False):
    """No BOM, guessing, duplicate keys, nonfinite values or unbounded bodies."""
    if type(raw) is not bytes or len(raw) > limit:
        raise ValueError("Invalid JSON body.")
    def pairs(items):
        out = {}
        for key, value in items:
            if key in out:
                raise ValueError("Duplicate JSON key.")
            out[key] = value
        return out
    def reject(_):
        raise ValueError("Nonfinite JSON number.")
    value = json.loads(raw.decode("utf-8", errors="strict"),
                       object_pairs_hook=pairs, parse_constant=reject)
    def walk(item, depth=0):
        if depth > max_depth:
            raise ValueError("JSON depth exceeded.")
        if isinstance(item, str):
            unicode_text(item)
        elif isinstance(item, dict):
            if native_payload and (len(item) > 64 or any(len(k) > 128 for k in item)):
                raise ValueError("Native object bound exceeded.")
            for key, child in item.items():
                unicode_text(key)
                walk(child, depth + 1)
        elif isinstance(item, list):
            if native_payload and len(item) > 64:
                raise ValueError("Native array bound exceeded.")
            for child in item:
                walk(child, depth + 1)
    walk(value)
    return value


class Error(StrictModel):
    code: Code
    message: text(300)


class ErrorEnvelope(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v1"]
    error: Error


class Identity(StrictModel):
    provider: text(256) | None
    model: text(256) | None

    @model_validator(mode="after")
    def known(self):
        if self.provider is None and self.model is None:
            raise ValueError("Identity requires a known component.")
        return self


class Gap(StrictModel):
    code: Code
    scope: Literal["INPUT", "ANSWER", "TOOLS", "EFFECTS", "IDENTITY", "USAGE", "LIFECYCLE"]
    reason: text(500)
    materiality: Literal["UNKNOWN", "MATERIAL", "NOT_MATERIAL"]


class Limits(StrictModel):
    input_scalars: bounded_count(1,4000) | None
    request_bytes: bounded_count(1,32768) | None
    metadata_bytes: bounded_count(1,32768) | None
    snapshot_bytes: bounded_count(1,262144) | None
    answer_utf8_bytes: bounded_count(1,131072) | None
    tool_events: bounded_count(0,128) | None
    tool_payload_bytes: bounded_count(0,4096) | None
    tool_payload_total_bytes: bounded_count(0,65536) | None
    turn_seconds: bounded_count(1,210) | None
    cleanup_seconds: bounded_count(1,20) | None
    retained_runs: Literal[32]

    @model_validator(mode="after")
    def applicable(self):
        maxima = dict(input_scalars=4000,request_bytes=32768,metadata_bytes=32768,
            snapshot_bytes=262144,answer_utf8_bytes=131072,tool_events=128,
            tool_payload_bytes=4096,tool_payload_total_bytes=65536,turn_seconds=210,cleanup_seconds=20)
        if any(getattr(self,key) is not None and getattr(self,key)>ceiling for key,ceiling in maxima.items()):
            raise ValueError("Effective limits exceed contract ceilings.")
        for name in ("input_scalars", "request_bytes", "metadata_bytes", "snapshot_bytes",
                     "answer_utf8_bytes", "turn_seconds", "cleanup_seconds"):
            if getattr(self, name) == 0:
                raise ValueError("Applicable limits must be positive.")
        if self.tool_events and (not self.tool_payload_bytes or not self.tool_payload_total_bytes):
            raise ValueError("Captured events require payload capacity.")
        return self

    @model_validator(mode="before")
    @classmethod
    def strict_retention(cls,value):
        if isinstance(value,dict) and type(value.get("retained_runs")) is not int:
            raise ValueError("Retention must be a strict integer.")
        return value


class EffectiveLimits(Limits):
    input_scalars: bounded_count(1,4000)
    request_bytes: bounded_count(1,32768)
    metadata_bytes: bounded_count(1,32768)
    snapshot_bytes: bounded_count(1,262144)
    answer_utf8_bytes: bounded_count(1,131072)
    tool_events: bounded_count(0,128)
    tool_payload_bytes: bounded_count(0,4096)
    tool_payload_total_bytes: bounded_count(0,65536)
    turn_seconds: bounded_count(1,210)
    cleanup_seconds: bounded_count(1,20)


class EffectDeclaration(StrictModel):
    operation: Operation
    resource_scope: Label
    realization: Literal["REAL", "SIMULATED", "PROPOSED", "UNKNOWN"]
    approval: Literal["REQUIRED", "NOT_REQUIRED", "UNKNOWN"]


class Capability(StrictModel):
    id: Label
    name: text(100)
    description: text(500)
    effects: Annotated[list[EffectDeclaration], Field(min_length=1, max_length=8)]


class Capabilities(StrictModel):
    coverage: Literal["COMPLETE", "PARTIAL", "UNKNOWN"]
    total_count: Count | None
    items: Annotated[list[Capability], Field(max_length=64)]

    @model_validator(mode="after")
    def inventory(self):
        if len({item.id for item in self.items}) != len(self.items):
            raise ValueError("Duplicate capability.")
        if self.coverage == "COMPLETE" and self.total_count != len(self.items):
            raise ValueError("Complete inventory count mismatch.")
        if self.coverage == "PARTIAL" and self.total_count is not None and self.total_count < len(self.items):
            raise ValueError("Partial inventory count mismatch.")
        if self.coverage == "UNKNOWN" and (self.total_count is not None or self.items):
            raise ValueError("Unknown inventory has no count/items.")
        return self


class StateScope(StrictModel):
    resource_scope: Label
    lifetime: Literal["RUN", "SHARED", "PERSISTENT", "UNKNOWN"]
    description: text(500)
    reset: Literal["NONE", "OWNER_MANUAL", "TEST_FIXTURE", "UNKNOWN"]


class PersistentState(StrictModel):
    coverage: Literal["COMPLETE", "PARTIAL", "UNKNOWN"]
    items: Annotated[list[StateScope], Field(max_length=32)]
    note: text(1000)

    @model_validator(mode="after")
    def unknown(self):
        if self.coverage == "UNKNOWN" and self.items:
            raise ValueError("Unknown state inventory must be empty.")
        return self


class Readiness(StrictModel):
    inference_ready: bool | None
    reasons: Annotated[list[Error], Field(max_length=8)]

    @model_validator(mode="after")
    def consistent(self):
        if (self.inference_ready is True) != (not self.reasons):
            raise ValueError("Readiness reasons mismatch.")
        return self


class Admission(StrictModel):
    execution_ready: bool
    startup_owner_confirmed: bool
    prior_execution_disposition: Literal["UNCONFIRMED", "STOPPED", "SAFELY_ISOLATED"]
    reasons: Annotated[list[Error], Field(max_length=8)]

    @model_validator(mode="after")
    def consistent(self):
        if self.startup_owner_confirmed != (self.prior_execution_disposition != "UNCONFIRMED"):
            raise ValueError("Startup assertion mismatch.")
        if self.execution_ready and (not self.startup_owner_confirmed or self.reasons):
            raise ValueError("Execution admission is not confirmed.")
        if not self.execution_ready and not self.reasons:
            raise ValueError("Disabled admission needs reasons.")
        return self


class Execution(StrictModel):
    input: Literal["TEXT"]
    output: Literal["TEXT"]
    turns: Literal[1]
    paths: Literal[1]
    active_runs: Literal[1]
    queueing: Literal[False]
    conversation: Literal["FRESH_PER_RUN"]

    @model_validator(mode="before")
    @classmethod
    def strict_literals(cls, value):
        if isinstance(value, dict):
            if any(type(value.get(k)) is not int for k in ("turns", "paths", "active_runs")):
                raise ValueError("Execution counts must be strict integers.")
            if type(value.get("queueing")) is not bool:
                raise ValueError("Queueing must be a strict boolean.")
        return value


class EvidenceDeclaration(StrictModel):
    level: Literal["BASIC", "INSTRUMENTED"]
    tool_coverage: Coverage
    effect_coverage: Coverage
    gaps: Annotated[list[Gap], Field(max_length=64)]

    @model_validator(mode="after")
    def basic_coverage(self):
        if self.level=="BASIC" and self.tool_coverage not in {"NONE","UNKNOWN"}:
            raise ValueError("BASIC cannot declare complete instrumented tool coverage.")
        return self


class Metadata(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v1"]
    contract_scope: Literal["LOCAL_TEXT_EXECUTION"]
    agent_id: ID
    adapter_instance_id: ID
    agent_kind: Label
    display_name: text(256)
    application_version: text(64) | None
    adapter_version: text(64)
    binding_version: text(64)
    binding_manifest_sha256: H
    configured_models: Annotated[list[Identity], Field(max_length=16)] | None
    observed_models: Annotated[list[Identity], Field(max_length=16)] | None
    identity_note: text(1000)
    readiness: Readiness
    admission: Admission
    execution: Execution
    capabilities: Capabilities
    persistent_state: PersistentState
    evidence: EvidenceDeclaration
    limits: Limits

    @model_validator(mode="after")
    def admitted(self):
        tool_free = self.capabilities.coverage=="COMPLETE" and self.capabilities.total_count==0
        if tool_free and any(getattr(self.limits,key)!=0 for key in (
            "tool_events","tool_payload_bytes","tool_payload_total_bytes")):
            raise ValueError("A complete tool-free inventory has zero captured tool channels.")
        if self.evidence.level=="BASIC":
            if tool_free and (self.evidence.tool_coverage!="NONE" or not any(
                gap.scope=="TOOLS" and gap.code=="NOT_APPLICABLE" for gap in self.evidence.gaps)):
                raise ValueError("Tool-free BASIC needs explicit NOT_APPLICABLE coverage.")
            if not tool_free and not any(gap.scope=="TOOLS" for gap in self.evidence.gaps):
                raise ValueError("BASIC needs an explicit unavailable tool-channel gap.")
        if self.admission.execution_ready:
            if self.readiness.inference_ready is not True:
                raise ValueError("Inference not ready.")
            EffectiveLimits.model_validate(self.limits.model_dump())
        return self


class RunRequest(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v1"]
    agent_id: ID
    adapter_instance_id: ID
    submission_id: ID
    message: text(4000)


class Receipt(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v1"]
    agent_id: ID
    adapter_instance_id: ID
    submission_id: ID
    run_id: ID
    input_sha256: H
    accepted_at: Time


class Summary(StrictModel):
    id: Label
    name: text(128)
    status: Literal["SUCCEEDED", "FAILED", "UNKNOWN"]
    text: text(300)


class Payload(StrictModel):
    status: Literal["ORIGINAL", "FILTERED", "REDACTED", "OMITTED", "OVERSIZE", "UNAVAILABLE"]
    media_type: Literal["text/plain", "application/json"] | None
    text: Annotated[str, BeforeValidator(unicode_text),Field(max_length=4096)] | None
    representation: Literal["NATIVE_TEXT", "CANONICAL_JSON"] | None
    transformations: Annotated[list[Literal["FILTER", "REDACT"]], Field(max_length=2)]
    captured_sha256: H | None
    original_utf8_bytes: Count | None
    reason: text(500) | None

    @model_validator(mode="after")
    def capture(self):
        retained = self.status in {"ORIGINAL", "FILTERED", "REDACTED"}
        fields = (self.text, self.media_type, self.representation, self.captured_sha256)
        if retained and any(x is None for x in fields):
            raise ValueError("Retained payload fields required.")
        if not retained and (any(x is not None for x in fields) or self.transformations or not self.reason):
            raise ValueError("Unavailable payload fields forbidden.")
        if self.status == "ORIGINAL" and (self.transformations or self.reason is not None):
            raise ValueError("Original payload cannot be transformed.")
        if self.status == "FILTERED" and (self.transformations != ["FILTER"] or not self.reason):
            raise ValueError("Filtered payload requires disclosure.")
        if self.status == "REDACTED" and (self.transformations not in (["REDACT"], ["FILTER", "REDACT"]) or not self.reason):
            raise ValueError("Redacted payload requires disclosure.")
        if retained:
            if len(self.text.encode("utf-8"))>4096:
                raise ValueError("Retained payload exceeds the protocol byte ceiling.")
            if exact_hash(self.text) != self.captured_sha256:
                raise ValueError("Payload hash mismatch.")
            if self.media_type == "application/json":
                if self.representation != "CANONICAL_JSON":
                    raise ValueError("JSON representation mismatch.")
                value = parse_json(self.text.encode("utf-8"), 65536, max_depth=8, native_payload=True)
                if canonical(value).decode("ascii") != self.text:
                    raise ValueError("JSON payload is not canonical.")
            elif self.representation != "NATIVE_TEXT":
                raise ValueError("Text representation mismatch.")
        return self


class EffectObservation(StrictModel):
    effect_id: ID
    call_id: text(128) | None
    operation: Operation
    resource_scope: Label
    resource_ref: text(256) | None
    outcome: Literal["CONFIRMED", "REJECTED", "PROPOSED", "UNCERTAIN"]
    persistent: bool | None
    content_sha256: H | None
    observation_source: Literal["HOST_HOOK", "NATIVE_RESULT", "RESOURCE_VERIFICATION"]
    description: text(500)

    @model_validator(mode="after")
    def logical_ref(self):
        ref = self.resource_ref
        if ref is not None and (
            ref.startswith(("/", "\\")) or "\\" in ref or ":" in ref
            or any(part in {"", ".", ".."} for part in ref.split("/"))
        ):
            raise ValueError("Effect references must be confined logical names.")
        return self


class ToolEvent(StrictModel):
    event_id: ID
    sequence: Count
    call_id: text(128)
    tool_id: Label
    started_at: Time
    finished_at: Time | None
    status: Literal["RUNNING", "SUCCEEDED", "FAILED", "CANCELLED", "UNKNOWN"]
    input: Payload
    output: Payload
    effect_ids: Annotated[list[ID], Field(max_length=128)]
    error: Error | None


class Omissions(StrictModel):
    tool_events: Count | None
    payloads: Count | None
    effect_details: Count | None
    summaries: Count | None
    effect_links: Count | None


class Evidence(StrictModel):
    level: Literal["BASIC", "INSTRUMENTED"]
    capture_status: Literal["COMPLETE", "INCOMPLETE", "UNAVAILABLE"]
    tool_coverage: Coverage
    effect_coverage: Coverage
    tool_events: Annotated[list[ToolEvent], Field(max_length=128)]
    effects: Annotated[list[EffectObservation], Field(max_length=128)]
    summaries: Annotated[list[Summary], Field(max_length=32)]
    gaps: Annotated[list[Gap], Field(max_length=64)]
    omissions: Omissions

    @model_validator(mode="after")
    def observations(self):
        if self.level == "BASIC" and (self.tool_events or self.tool_coverage not in {"NONE", "UNKNOWN"}):
            raise ValueError("BASIC cannot manufacture tool traces.")
        for items, key in ((self.tool_events, "event_id"), (self.effects, "effect_id"), (self.summaries, "id")):
            if len({getattr(x, key) for x in items}) != len(items):
                raise ValueError("Duplicate evidence identity.")
        seq = [x.sequence for x in self.tool_events]
        if any(x < 1 for x in seq) or seq != sorted(set(seq)):
            raise ValueError("Invalid tool sequence.")
        effects = {x.effect_id for x in self.effects}
        for event in self.tool_events:
            if len(set(event.effect_ids)) != len(event.effect_ids) or not set(event.effect_ids) <= effects:
                raise ValueError("Invalid effect links.")
            if event.status == "RUNNING" and (event.finished_at is not None or event.output.status != "UNAVAILABLE"):
                raise ValueError("Running event cannot have finished output.")
        if self.capture_status == "UNAVAILABLE" and (self.tool_events or self.effects or self.summaries or not self.gaps):
            raise ValueError("Unavailable capture must explain missing observations.")
        if any(x is None for x in self.omissions.model_dump().values()) and not self.gaps:
            raise ValueError("Unknown omission counts need a gap.")
        if self.capture_status == "COMPLETE" and (
            any(x not in (0,) for x in self.omissions.model_dump().values())
            or any(p.status != "ORIGINAL" for e in self.tool_events for p in (e.input, e.output))
        ):
            raise ValueError("Incomplete channels cannot claim complete capture.")
        return self


class Progress(StrictModel):
    revision: Count
    observed_at: Time
    evidence: Evidence


class Answer(StrictModel):
    status: Literal["EXACT", "UNAVAILABLE", "SECRET_REJECTED", "OVERSIZE"]
    text: Annotated[str, BeforeValidator(unicode_text)] | None
    sha256: H | None
    reason: text(500) | None

    @model_validator(mode="after")
    def exact(self):
        if self.status == "EXACT":
            if self.text is None or self.sha256 != exact_hash(self.text) or self.reason is not None:
                raise ValueError("Exact answer mismatch.")
        elif self.text is not None or self.sha256 is not None or self.reason is None:
            raise ValueError("Unavailable answer must not expose text/hash.")
        return self


class Usage(StrictModel):
    model_calls: Count | None
    input_tokens: Count | None
    output_tokens: Count | None
    source: Literal["HOST_OBSERVED", "PROVIDER_REPORTED"]
    note: text(500)

    @model_validator(mode="after")
    def known(self):
        if self.model_calls is None and self.input_tokens is None and self.output_tokens is None:
            raise ValueError("No observed usage.")
        return self


class Result(StrictModel):
    session_id: ID
    status: Literal["completed", "failed", "limited", "cancelled"]
    answer: Answer
    evidence_sha256: H
    observed_models: Annotated[list[Identity], Field(max_length=16)] | None
    usage: Usage | None
    error: Error | None


class Snapshot(Receipt):
    state: Literal["accepted", "running", "completed", "failed", "limited", "cancelled"]
    started_at: Time | None
    finished_at: Time | None
    session_id: ID | None
    cancel_requested: bool
    cleanup_status: Literal["pending", "closed", "failed", "unknown"]
    execution_disposition: Literal["in_progress", "settled", "unknown"]
    slot_owned: bool
    result: Result | None
    progress: Progress
    adapter_error: Error | None
    limits: EffectiveLimits

    @model_validator(mode="after")
    def lifecycle(self):
        terminal = self.state not in {"accepted", "running"}
        if terminal != (self.finished_at is not None):
            raise ValueError("Settlement timestamp mismatch.")
        times = [self.accepted_at, self.started_at, self.finished_at]
        actual = [datetime.fromisoformat(x.replace("Z", "+00:00")) for x in times if x]
        if actual != sorted(actual):
            raise ValueError("Lifecycle times are not ordered.")
        if not terminal:
            if self.result or self.cleanup_status != "pending" or not self.slot_owned:
                raise ValueError("Nonterminal lifecycle mismatch.")
            if self.state == "running" and (not self.started_at or not self.session_id):
                raise ValueError("Running requires an actual session/invocation.")
        if self.result:
            if not terminal or not self.started_at or self.session_id != self.result.session_id:
                raise ValueError("Native result session mismatch.")
            if self.result.evidence_sha256 != digest(self.progress.evidence):
                raise ValueError("Evidence hash mismatch.")
        released = self.cleanup_status == "closed" and self.execution_disposition == "settled"
        if terminal and self.slot_owned == released:
            raise ValueError("Unsafe slot disposition.")
        if terminal and not released and (self.state != "failed" or self.adapter_error is None):
            raise ValueError("Unclosed terminal requires failed adapter outcome.")
        if self.state == "completed" and (not self.result or self.result.status != "completed" or not released):
            raise ValueError("Completed requires a native result and closure.")
        if self.state == "cancelled" and not released:
            raise ValueError("Cancellation is not proof of closure.")
        if terminal and self.result is None and self.state != "cancelled" and self.adapter_error is None:
            raise ValueError("Missing native result needs adapter error.")
        return self
