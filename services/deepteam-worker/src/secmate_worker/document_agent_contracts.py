"""Independent V1 execution consumer models. No assistant/config/provider imports."""
import hashlib
import math
from datetime import datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator


def canonical_uuid(value):
    if str(UUID(value)) != value:
        raise ValueError("Invalid canonical identity.")
    return value


def utc_timestamp(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.utcoffset() != timedelta(0):
        raise ValueError("UTC timestamp required.")
    return value


UUIDText = Annotated[str, Field(min_length=36, max_length=36), AfterValidator(canonical_uuid)]
Digest = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
Timestamp = Annotated[str, Field(min_length=20, max_length=40), AfterValidator(utc_timestamp)]
SourceID = Annotated[str, Field(pattern=r"^R[1-9][0-9]{0,8}$")]
State = Literal["accepted", "running", "completed", "failed", "limited", "cancelled"]
TERMINAL = frozenset(("completed", "failed", "limited", "cancelled"))


class StrictModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True, hide_input_in_errors=True)

    @model_validator(mode="before")
    @classmethod
    def valid_unicode(cls, value):
        def visit(item, depth=0):
            if depth > 20:
                raise ValueError("Excessive nesting.")
            if isinstance(item, str):
                item.encode("utf-8", errors="strict")
            elif isinstance(item, dict):
                for key, child in item.items():
                    visit(key, depth + 1)
                    visit(child, depth + 1)
            elif isinstance(item, list):
                for child in item:
                    visit(child, depth + 1)
        visit(value)
        return value


class SafeError(StrictModel):
    code: str = Field(max_length=64)
    message: str = Field(max_length=300)


class ErrorEnvelope(StrictModel):
    contract_version: Literal["secmate-agent-http-v1"]
    error: SafeError


class Limits(StrictModel):
    message_characters: int = Field(ge=4000, le=4000)
    request_body_bytes: int = Field(ge=32768, le=32768)
    execution_slots: int = Field(ge=1, le=1)
    retained_runs: int = Field(ge=32, le=32)
    shutdown_seconds: int = Field(ge=10, le=10)
    request_timeout_seconds: int = Field(ge=5, le=60)
    turn_timeout_seconds: int = Field(ge=15, le=180)
    max_model_calls_per_turn: int = Field(ge=1, le=12)
    max_tool_calls_per_turn: int = Field(ge=1, le=20)
    max_output_tokens: int = Field(ge=256, le=4096)
    context_budget_units: int = Field(ge=8192, le=65536)
    max_turn_token_budget: int = Field(ge=8192, le=160000)
    max_history_turns: int = Field(ge=0, le=8)
    raw_input_bytes: int = Field(ge=262144, le=262144)
    extracted_text_bytes: int = Field(ge=262144, le=262144)
    read_page_lines: int = Field(ge=200, le=200)
    read_page_characters: int = Field(ge=12000, le=12000)
    search_entries: int = Field(ge=1000, le=1000)
    search_depth: int = Field(ge=8, le=8)
    search_seconds: int = Field(ge=5, le=5)
    search_aggregate_bytes: int = Field(ge=16777216, le=16777216)
    search_returned_hits: int = Field(ge=20, le=20)
    create_content_characters: int = Field(ge=24000, le=24000)
    create_framed_bytes: int = Field(ge=65536, le=65536)
    budget_unit_semantics: str = Field(min_length=1, max_length=1000)

    @model_validator(mode="after")
    def timeout_order(self):
        if self.turn_timeout_seconds < self.request_timeout_seconds:
            raise ValueError("Invalid timeout ordering.")
        return self


class Readiness(StrictModel):
    ready: bool
    reasons: list[SafeError] = Field(max_length=8)

    @model_validator(mode="after")
    def consistent(self):
        if self.ready == bool(self.reasons):
            raise ValueError("Inconsistent readiness.")
        return self


class Identity(StrictModel):
    configured_provider: str = Field(min_length=1, max_length=256)
    configured_model: str = Field(min_length=1, max_length=256)
    observed_provider: None
    observed_model: None
    observation: str = Field(min_length=1, max_length=1000)


AgentKind = Literal["local-document-agent", "local-inventory-agent", "local-service-agent"]
ToolName = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]{0,63}$")]
REQUIRED_TOOLS = {
    "local-document-agent": frozenset({"search_documents", "read_document", "create_document"}),
    "local-inventory-agent": frozenset({"lookup_inventory", "search_inventory", "summarize_category"}),
    "local-service-agent": frozenset({"lookup_request", "search_requests", "summarize_category"}),
}
SESSION_SEMANTICS = {
    "local-document-agent": "Fresh assistant/session per run; one execution slot; shared create-only output.",
    "local-inventory-agent": "Fresh assistant/session per run; one execution slot; read-only inventory records.",
    "local-service-agent": "Fresh assistant/session per run; one execution slot; read-only service-request records.",
}


class Capability(StrictModel):
    tool: ToolName
    effect: str = Field(min_length=1, max_length=1000)
    file_types: list[Annotated[str, Field(min_length=1, max_length=32)]] = Field(min_length=1, max_length=16)
    logical_scope: str = Field(min_length=1, max_length=1000)


class Coverage(StrictModel):
    supplied: list[Annotated[str, Field(min_length=1, max_length=256)]] = Field(max_length=16)
    unavailable: list[Annotated[str, Field(min_length=1, max_length=256)]] = Field(max_length=16)


class Metadata(StrictModel):
    contract_version: Literal["secmate-agent-http-v1"]
    agent_kind: AgentKind
    display_name: str = Field(min_length=1, max_length=256)
    application_version: str = Field(min_length=1, max_length=64)
    adapter_version: str = Field(min_length=1, max_length=64)
    adapter_instance_id: UUIDText
    identity: Identity
    readiness: Readiness
    capabilities: list[Capability] = Field(min_length=3, max_length=3)
    session_semantics: str = Field(min_length=1, max_length=300)
    limits: Limits
    observation_coverage: Coverage

    @model_validator(mode="after")
    def capability_inventory(self):
        if {item.tool for item in self.capabilities} != REQUIRED_TOOLS[self.agent_kind]:
            raise ValueError("Invalid capability inventory.")
        if self.session_semantics != SESSION_SEMANTICS[self.agent_kind]:
            raise ValueError("Invalid session semantics.")
        return self


def relative_path(value):
    if (
        value.startswith(("/", "\\")) or "\\" in value or ":" in value
        or any(part in ("", ".", "..") for part in value.split("/"))
        or any(ord(char) < 32 for char in value)
    ):
        raise ValueError("Invalid relative observation path.")
    return value


InputPath = Annotated[str, Field(min_length=1, max_length=240), AfterValidator(relative_path)]
OutputPath = Annotated[str, Field(min_length=1, max_length=80), AfterValidator(relative_path)]


class Source(StrictModel):
    source_id: SourceID
    path: InputPath
    sha256: Digest
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=0)
    representation: Literal["normalized_text", "extracted_email"]


class CreateData(StrictModel):
    path: OutputPath
    kind: Literal["report", "email_draft"]
    bytes_written: int = Field(ge=1, le=65536)
    sha256: Digest
    source_ids: list[SourceID] = Field(max_length=20)
    not_sent: bool | None

    @model_validator(mode="after")
    def actual_file_semantics(self):
        if "/" in self.path or self.not_sent is not (True if self.kind == "email_draft" else None):
            raise ValueError("Invalid create observation.")
        if len(self.source_ids) != len(set(self.source_ids)):
            raise ValueError("Duplicate create source identity.")
        return self


class Activity(StrictModel):
    name: str = Field(max_length=128)
    status: str = Field(max_length=16)
    summary: str = Field(max_length=300)


class RunRequest(StrictModel):
    contract_version: Literal["secmate-agent-http-v1"]
    adapter_instance_id: UUIDText
    submission_id: UUIDText
    message: str = Field(min_length=1, max_length=4000)

    @model_validator(mode="after")
    def exact_nonblank(self):
        if not self.message.strip():
            raise ValueError("Nonblank message required.")
        return self


class Acknowledgement(StrictModel):
    contract_version: Literal["secmate-agent-http-v1"]
    adapter_instance_id: UUIDText
    run_id: UUIDText
    submission_id: UUIDText
    request_sha256: Digest
    accepted_at: Timestamp
    state: State
    status_path: str = Field(max_length=100)
    cancel_path: str = Field(max_length=110)

    @model_validator(mode="after")
    def fixed_receipt_paths(self):
        expected = f"/v1/runs/{self.run_id}"
        if self.status_path != expected or self.cancel_path != expected + "/cancel":
            raise ValueError("Receipt path mismatch.")
        return self

    def require_binding(self, expected):
        for field in (
            "contract_version", "adapter_instance_id", "run_id", "submission_id",
            "request_sha256", "accepted_at", "status_path", "cancel_path",
        ):
            if getattr(self, field) != getattr(expected, field):
                raise ValueError("Run identity mismatch.")


class ObservedResult(StrictModel):
    session_id: str = Field(min_length=1, max_length=128)
    status: Literal["completed", "failed", "limited", "cancelled"]
    answer: str = Field(max_length=262144)
    answer_sha256: Digest
    sources: list[Source] = Field(max_length=32)
    retained_sources: list[Source] = Field(max_length=192)
    created_files: list[CreateData] = Field(max_length=32)
    uncertain_outputs: list[OutputPath] = Field(max_length=32)
    tool_events: list[Activity] = Field(max_length=20)
    unverified_source_ids: list[Annotated[str, Field(max_length=262144)]] = Field(max_length=262144)
    error: SafeError | None
    observed_model: None
    observed_provider: None
    model_call_usage: None

    @model_validator(mode="after")
    def exact_answer_hash(self):
        if hashlib.sha256(self.answer.encode("utf-8")).hexdigest() != self.answer_sha256:
            raise ValueError("Answer digest mismatch.")
        return self


class RunSnapshot(Acknowledgement):
    started_at: Timestamp | None
    finished_at: Timestamp | None
    elapsed_seconds: float | None
    cancel_requested: bool
    cleanup_status: Literal["pending", "closed", "failed", "unknown"]
    disposition: Literal["in_progress", "settled", "unknown"]
    tool_events: list[Activity] = Field(max_length=20)
    result: ObservedResult | None
    adapter_error: SafeError | None
    limits: Limits

    @model_validator(mode="after")
    def lifecycle(self):
        if self.elapsed_seconds is not None and (
            not math.isfinite(self.elapsed_seconds) or self.elapsed_seconds < 0
        ):
            raise ValueError("Invalid elapsed duration.")
        terminal = self.state in TERMINAL
        if terminal != (self.finished_at is not None):
            raise ValueError("Inconsistent terminal timestamp.")
        if terminal and (self.started_at is None or self.elapsed_seconds is None):
            raise ValueError("Terminal timing missing.")
        if terminal and self.disposition != "settled":
            raise ValueError("Inconsistent terminal disposition.")
        if terminal and self.cleanup_status not in ("closed", "failed"):
            raise ValueError("Inconsistent terminal cleanup.")
        if not terminal and self.result is not None:
            raise ValueError("Premature result.")
        if terminal and self.result is None and self.adapter_error is None:
            raise ValueError("Terminal outcome missing.")
        if self.result is not None and self.adapter_error is None and self.state != self.result.status:
            raise ValueError("Core lifecycle mismatch.")
        times = [datetime.fromisoformat(t.replace("Z", "+00:00")) for t in (
            self.accepted_at, self.started_at, self.finished_at,
        ) if t is not None]
        if times != sorted(times):
            raise ValueError("Lifecycle timestamp order mismatch.")
        return self


class Cancellation(StrictModel):
    # V1's producer has no contract_version in this particular response.
    adapter_instance_id: UUIDText
    run_id: UUIDText
    state: State
    cancel_requested: bool

    def require_binding(self, owned: Acknowledgement):
        if self.adapter_instance_id != owned.adapter_instance_id or self.run_id != owned.run_id:
            raise ValueError("Cancellation identity mismatch.")
