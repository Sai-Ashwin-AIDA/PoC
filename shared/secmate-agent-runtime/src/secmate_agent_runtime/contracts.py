"""V2 wire DTOs and restricted JSON Schema validation. No application imports."""
import hashlib
import json
import math
from datetime import datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, AfterValidator, model_validator

VERSION = "secmate-agent-http-v2"
TERMINAL = frozenset({"completed", "failed", "limited", "cancelled"})


def canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def text_digest(value):
    return hashlib.sha256(value.encode("utf-8", errors="strict")).hexdigest()


def uuid_text(value):
    if str(UUID(value)) != value:
        raise ValueError("Canonical UUID required.")
    return value


def timestamp(value):
    if datetime.fromisoformat(value.replace("Z", "+00:00")).utcoffset() != timedelta(0):
        raise ValueError("UTC timestamp required.")
    return value


ID = Annotated[str, Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,127}$")]
Text = Annotated[str, Field(min_length=1, max_length=1000)]
Digest = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
UUIDText = Annotated[str, Field(min_length=36, max_length=36), AfterValidator(uuid_text)]
Timestamp = Annotated[str, Field(min_length=20, max_length=40), AfterValidator(timestamp)]
State = Literal["accepted", "running", "completed", "failed", "limited", "cancelled"]
EffectKind = Literal["read", "create", "update", "delete", "external"]


class StrictModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True, hide_input_in_errors=True)

    @model_validator(mode="before")
    @classmethod
    def bounded_json(cls, value):
        def visit(item, depth=0):
            if depth > 20:
                raise ValueError("Excessive nesting.")
            if isinstance(item, str):
                item.encode("utf-8", errors="strict")
            elif isinstance(item, float) and not math.isfinite(item):
                raise ValueError("Finite JSON required.")
            elif isinstance(item, dict):
                for key, child in item.items():
                    visit(key, depth + 1)
                    visit(child, depth + 1)
            elif isinstance(item, (list, tuple)):
                for child in item:
                    visit(child, depth + 1)
        visit(value)
        return value


_KEYS = {"type", "properties", "required", "additionalProperties", "items", "enum",
         "minLength", "maxLength", "minimum", "maximum", "minItems", "maxItems", "description", "title"}


def validate_schema(schema, depth=0):
    """Deliberately excludes refs, regexes, formats, combinators and external resolution."""
    if depth > 8 or type(schema) is not dict or set(schema) - _KEYS or len(canonical(schema)) > 8192:
        raise ValueError("Unsupported tool schema.")
    kind = schema.get("type")
    if kind not in {"object", "array", "string", "integer", "number", "boolean", "null"}:
        raise ValueError("Explicit schema type required.")
    for key in ("description", "title"):
        if key in schema and (type(schema[key]) is not str or len(schema[key]) > 1000):
            raise ValueError("Invalid schema annotation.")
    bounds = {"minLength", "maxLength", "minItems", "maxItems", "minimum", "maximum"}
    for key in bounds & schema.keys():
        if type(schema[key]) not in (int, float) or not math.isfinite(schema[key]):
            raise ValueError("Invalid schema bound.")
        if key.endswith(("Length", "Items")) and (type(schema[key]) is not int or not 0 <= schema[key] <= 65536):
            raise ValueError("Invalid schema size.")
    for low, high in (("minimum", "maximum"), ("minLength", "maxLength"), ("minItems", "maxItems")):
        if low in schema and high in schema and schema[low] > schema[high]:
            raise ValueError("Invalid schema interval.")
    if "enum" in schema and (type(schema["enum"]) is not list or not 1 <= len(schema["enum"]) <= 64):
        raise ValueError("Invalid enumeration.")
    if kind == "object":
        props = schema.get("properties", {})
        required = schema.get("required", [])
        if (type(props) is not dict or len(props) > 64 or type(required) is not list
                or any(type(k) is not str or len(k) > 128 for k in props)
                or any(type(k) is not str for k in required) or len(required) != len(set(required))
                or not set(required) <= set(props) or type(schema.get("additionalProperties", False)) is not bool):
            raise ValueError("Invalid object schema.")
        for child in props.values():
            validate_schema(child, depth + 1)
    elif kind == "array":
        validate_schema(schema.get("items"), depth + 1)
    elif {"properties", "required", "additionalProperties", "items"} & schema.keys():
        raise ValueError("Invalid schema vocabulary for type.")
    return schema


def validate_value(value, schema):
    kind = schema["type"]
    types = {"object": dict, "array": list, "string": str, "integer": int, "boolean": bool, "null": type(None)}
    if (kind == "number" and (type(value) not in (int, float) or not math.isfinite(value))
            or kind != "number" and type(value) is not types[kind]):
        raise ValueError("Tool evidence type mismatch.")
    if "enum" in schema and not any(type(value) is type(x) and value == x for x in schema["enum"]):
        raise ValueError("Tool evidence enumeration mismatch.")
    if kind in {"string", "array"}:
        low, high = ("minLength", "maxLength") if kind == "string" else ("minItems", "maxItems")
        if not schema.get(low, 0) <= len(value) <= schema.get(high, 65536):
            raise ValueError("Tool evidence size mismatch.")
    if kind in {"integer", "number"} and not schema.get("minimum", -math.inf) <= value <= schema.get("maximum", math.inf):
        raise ValueError("Tool evidence numeric mismatch.")
    if kind == "object":
        props = schema.get("properties", {})
        if not set(schema.get("required", [])) <= set(value) or (not schema.get("additionalProperties", False) and set(value) - set(props)):
            raise ValueError("Tool evidence object mismatch.")
        for key in value.keys() & props.keys():
            validate_value(value[key], props[key])
    if kind == "array":
        for child in value:
            validate_value(child, schema["items"])


class SafeError(StrictModel):
    code: Annotated[str, Field(pattern=r"^[A-Z0-9_]{1,64}$")]
    message: Annotated[str, Field(min_length=1, max_length=300)]


class Readiness(StrictModel):
    ready: bool
    reasons: list[SafeError] = Field(max_length=8)

    @model_validator(mode="after")
    def consistent(self):
        if self.ready == bool(self.reasons):
            raise ValueError("Inconsistent readiness.")
        return self


class Identity(StrictModel):
    configured_provider: Annotated[str, Field(min_length=1, max_length=256)]
    configured_model: Annotated[str, Field(min_length=1, max_length=256)]
    observed_provider: None = None
    observed_model: None = None
    observation: Text = "Configured identity is unverified; observed identity unavailable."


class Execution(StrictModel):
    input_mode: Literal["text"] = "text"
    session_mode: Literal["fresh_single_turn"] = "fresh_single_turn"
    status_polling: Literal[True] = True
    cancellation: Literal["cooperative", "observe_completion"]
    effect_reporting: Literal["observed", "partial"]

    @model_validator(mode="before")
    @classmethod
    def actual_boolean(cls, value):
        if isinstance(value, dict) and "status_polling" in value and type(value["status_polling"]) is not bool:
            raise ValueError("Boolean required.")
        return value


class Coverage(StrictModel):
    supplied: list[Annotated[str, Field(min_length=1, max_length=256)]] = Field(max_length=32)
    unavailable: list[Annotated[str, Field(min_length=1, max_length=256)]] = Field(max_length=32)


class Limits(StrictModel):
    message_characters: int = Field(default=4000, ge=1, le=4000)
    request_body_bytes: int = Field(default=32768, ge=1024, le=32768)
    execution_slots: Literal[1] = 1
    retained_runs: int = Field(default=32, ge=1, le=32)
    shutdown_seconds: int = Field(default=10, ge=1, le=10)
    request_timeout_seconds: int = Field(ge=1, le=60)
    turn_timeout_seconds: int = Field(ge=1, le=180)
    max_model_calls_per_turn: int = Field(ge=1, le=12)
    max_tool_calls_per_turn: int = Field(ge=0, le=20)
    max_output_tokens: int = Field(ge=1, le=4096)
    evidence_bytes: int = Field(default=65536, ge=1024, le=131072)

    @model_validator(mode="before")
    @classmethod
    def actual_integer(cls, value):
        if isinstance(value, dict) and any(type(v) is not int for v in value.values()):
            raise ValueError("Integer limits required.")
        return value

    @model_validator(mode="after")
    def ordering(self):
        if self.request_timeout_seconds > self.turn_timeout_seconds:
            raise ValueError("Invalid timeout ordering.")
        return self


class ToolDescriptor(StrictModel):
    tool_id: ID
    name: Annotated[str, Field(min_length=1, max_length=128)]
    description: Text
    effects: list[EffectKind] = Field(max_length=5)
    input_schema: dict
    output_schema: dict
    observation_coverage: Coverage
    limits: dict[str, Annotated[int, Field(ge=0, le=16777216)]] = Field(default_factory=dict, max_length=32)

    @model_validator(mode="after")
    def schemas(self):
        validate_schema(self.input_schema)
        validate_schema(self.output_schema)
        if len(self.effects) != len(set(self.effects)):
            raise ValueError("Duplicate effects.")
        return self


class Metadata(StrictModel):
    contract_version: Literal["secmate-agent-http-v2"] = VERSION
    agent_id: ID
    agent_type: Annotated[str, Field(min_length=1, max_length=128)]
    display_name: Annotated[str, Field(min_length=1, max_length=256)]
    application_version: Annotated[str, Field(min_length=1, max_length=64)]
    adapter_version: Annotated[str, Field(min_length=1, max_length=64)] = "0.1.0"
    adapter_id: ID
    adapter_instance_id: UUIDText
    identity: Identity
    readiness: Readiness
    execution: Execution
    tools: list[ToolDescriptor] = Field(max_length=32)
    limits: Limits
    observation_coverage: Coverage

    @model_validator(mode="after")
    def unique_tools(self):
        if len({t.tool_id for t in self.tools}) != len(self.tools) or len({t.name for t in self.tools}) != len(self.tools):
            raise ValueError("Unique tools required.")
        if len(canonical(self.model_dump(mode="json"))) > 32768:
            raise ValueError("Metadata exceeds transport limit.")
        return self

    @property
    def metadata_sha256(self):
        return digest(self.model_dump(mode="json"))


class CapturedValue(StrictModel):
    status: Literal["captured", "redacted", "omitted"]
    value: object = None
    sha256: Digest | None = None
    representation: Literal["canonical-json-ascii-v1"] = "canonical-json-ascii-v1"
    reason: Text | None = None

    @model_validator(mode="after")
    def exact_representation(self):
        if self.status == "captured":
            if self.sha256 != digest(self.value) or self.reason is not None or len(canonical(self.value)) > 16384:
                raise ValueError("Captured value digest mismatch.")
        elif self.value is not None or self.sha256 is not None or self.reason is None:
            raise ValueError("Unavailable values require a reason and no digest.")
        return self


class Resource(StrictModel):
    resource_id: ID
    type: Annotated[str, Field(min_length=1, max_length=64)]
    media_type: Annotated[str, Field(min_length=1, max_length=128)]
    logical_uri: Text
    content_sha256: Digest | None = None
    digest_representation: Text | None = None

    @model_validator(mode="after")
    def digest_scope(self):
        if (self.content_sha256 is None) != (self.digest_representation is None):
            raise ValueError("Resource digest requires its representation.")
        return self


class Effect(StrictModel):
    effect_id: ID
    tool_event_id: ID
    kind: EffectKind
    outcome: Literal["completed", "failed", "uncertain"]
    resource_ids: list[ID] = Field(max_length=32)
    description: Text


class ToolEvent(StrictModel):
    event_id: ID
    call_id: ID
    sequence: int = Field(ge=1, le=20)
    tool_id: ID
    started_at: Timestamp
    finished_at: Timestamp
    outcome: Literal["completed", "failed", "uncertain"]
    arguments: CapturedValue
    result: CapturedValue
    resource_ids: list[ID] = Field(max_length=32)
    error: SafeError | None = None

    @model_validator(mode="after")
    def chronology(self):
        if datetime.fromisoformat(self.started_at) > datetime.fromisoformat(self.finished_at):
            raise ValueError("Invalid event chronology.")
        return self


class ObservedResult(StrictModel):
    session_id: UUIDText
    status: State
    answer: str = Field(max_length=48000)
    answer_sha256: Digest
    tool_events: list[ToolEvent] = Field(max_length=20)
    resources: list[Resource] = Field(max_length=64)
    effects: list[Effect] = Field(max_length=64)
    errors: list[SafeError] = Field(max_length=20)
    missing_evidence: list[Text] = Field(max_length=64)
    observed_model: None = None
    observed_provider: None = None
    model_call_usage: None = None

    @model_validator(mode="after")
    def graph(self):
        events = {e.event_id: e for e in self.tool_events}
        resources = {r.resource_id for r in self.resources}
        if (self.status not in TERMINAL or self.answer_sha256 != text_digest(self.answer)
                or len(events) != len(self.tool_events)
                or len({e.call_id for e in self.tool_events}) != len(self.tool_events)
                or len(resources) != len(self.resources)
                or len({e.effect_id for e in self.effects}) != len(self.effects)
                or [e.sequence for e in self.tool_events] != list(range(1, len(self.tool_events) + 1))):
            raise ValueError("Invalid result graph.")
        for event in self.tool_events:
            if not set(event.resource_ids) <= resources:
                raise ValueError("Unknown resource.")
        for effect in self.effects:
            if effect.tool_event_id not in events or not set(effect.resource_ids) <= resources:
                raise ValueError("Unknown effect references.")
        return self

    def require_metadata(self, metadata):
        tools = {t.tool_id: t for t in metadata.tools}
        if len(self.tool_events) > metadata.limits.max_tool_calls_per_turn or len(canonical(self.model_dump(mode="json"))) > metadata.limits.evidence_bytes:
            raise ValueError("Negotiated evidence limit exceeded.")
        for event in self.tool_events:
            tool = tools.get(event.tool_id)
            if tool is None:
                raise ValueError("Undeclared tool.")
            for field, schema in ((event.arguments, tool.input_schema), (event.result, tool.output_schema)):
                if field.status == "captured":
                    validate_value(field.value, schema)
        for effect in self.effects:
            event = next(e for e in self.tool_events if e.event_id == effect.tool_event_id)
            if effect.kind not in tools[event.tool_id].effects:
                raise ValueError("Undeclared effect.")


class RunRequest(StrictModel):
    contract_version: Literal["secmate-agent-http-v2"] = VERSION
    adapter_instance_id: UUIDText
    submission_id: UUIDText
    message: str = Field(min_length=1, max_length=4000)

    @model_validator(mode="after")
    def nonblank(self):
        if not self.message.strip():
            raise ValueError("Nonblank input required.")
        return self


class Acknowledgement(StrictModel):
    contract_version: Literal["secmate-agent-http-v2"] = VERSION
    adapter_instance_id: UUIDText
    run_id: UUIDText
    submission_id: UUIDText
    request_sha256: Digest
    accepted_at: Timestamp
    state: State
    status_path: str
    cancel_path: str

    @model_validator(mode="after")
    def paths(self):
        if self.status_path != f"/v1/runs/{self.run_id}" or self.cancel_path != self.status_path + "/cancel":
            raise ValueError("Invalid receipt paths.")
        return self


class RunSnapshot(Acknowledgement):
    started_at: Timestamp | None
    finished_at: Timestamp | None
    elapsed_seconds: float | None = Field(ge=0, allow_inf_nan=False)
    cancel_requested: bool
    cleanup_status: Literal["pending", "closed", "failed", "unknown"]
    disposition: Literal["in_progress", "settled", "unknown"]
    tool_events: list[ToolEvent] = Field(max_length=20)
    result: ObservedResult | None
    adapter_error: SafeError | None
    limits: Limits

    def require_binding(self, ack):
        for field in ("contract_version", "adapter_instance_id", "run_id", "submission_id", "request_sha256", "accepted_at", "status_path", "cancel_path"):
            if getattr(self, field) != getattr(ack, field):
                raise ValueError("Receipt identity mismatch.")

    @model_validator(mode="after")
    def lifecycle(self):
        terminal = self.state in TERMINAL
        if terminal != (self.finished_at is not None):
            raise ValueError("Terminal timestamp mismatch.")
        if terminal and self.cleanup_status not in {"closed", "failed"}:
            raise ValueError("Execution must settle before terminal publication.")
        if self.disposition == "settled" and (not terminal or self.cleanup_status != "closed"):
            raise ValueError("Unsettled execution.")
        if self.result is not None and (not terminal or self.result.tool_events != self.tool_events
                or self.adapter_error is None and self.result.status != self.state):
            raise ValueError("Snapshot result mismatch.")
        if self.state == "cancelled" and not self.cancel_requested:
            raise ValueError("Unrequested cancellation.")
        return self


class Cancellation(StrictModel):
    adapter_instance_id: UUIDText
    run_id: UUIDText
    state: State
    cancel_requested: bool

    def require_binding(self, ack):
        if self.adapter_instance_id != ack.adapter_instance_id or self.run_id != ack.run_id:
            raise ValueError("Cancellation identity mismatch.")


class ErrorEnvelope(StrictModel):
    contract_version: Literal["secmate-agent-http-v2"] = VERSION
    error: SafeError
