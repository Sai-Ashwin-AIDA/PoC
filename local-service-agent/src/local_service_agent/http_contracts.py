"""Versioned strict HTTP envelopes for the local service agent; no inference on import."""

from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


CONTRACT_VERSION = "secmate-agent-http-v1"
ADAPTER_VERSION = "0.1.0"
BODY_LIMIT = 32 * 1024
RUN_CAPACITY = 32
SHUTDOWN_SECONDS = 10
CanonicalID = Annotated[str, Field(
    min_length=36, max_length=36,
    pattern=r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
)]
Digest = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
State = Literal["accepted", "running", "completed", "failed", "limited", "cancelled"]
TerminalState = Literal["completed", "failed", "limited", "cancelled"]


class StrictModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True, hide_input_in_errors=True)


def canonical_id(value: str) -> bool:
    try:
        return str(UUID(value)) == value
    except (ValueError, AttributeError):
        return False


class RunRequest(StrictModel):
    contract_version: Literal["secmate-agent-http-v1"]
    adapter_instance_id: CanonicalID
    submission_id: CanonicalID
    message: str = Field(min_length=1, max_length=4000)

    @field_validator("message")
    @classmethod
    def exact_message(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Nonblank input required.")
        value.encode("utf-8", errors="strict")
        return value


class SafeError(StrictModel):
    code: str = Field(max_length=64)
    message: str = Field(max_length=300)


class ErrorEnvelope(StrictModel):
    contract_version: Literal["secmate-agent-http-v1"] = CONTRACT_VERSION
    error: SafeError


class Limits(StrictModel):
    # Shared bounded execution envelope. Document read/create fields are inert
    # placeholders for this read-only service-request adapter.
    message_characters: int = 4000
    request_body_bytes: int = BODY_LIMIT
    execution_slots: int = 1
    retained_runs: int = RUN_CAPACITY
    shutdown_seconds: int = SHUTDOWN_SECONDS
    request_timeout_seconds: int = 30
    turn_timeout_seconds: int = 120
    max_model_calls_per_turn: int = 8
    max_tool_calls_per_turn: int = 12
    max_output_tokens: int = 2048
    context_budget_units: int = 32768
    max_turn_token_budget: int = 80000
    max_history_turns: int = 4
    raw_input_bytes: int = 256 * 1024
    extracted_text_bytes: int = 256 * 1024
    read_page_lines: int = 200
    read_page_characters: int = 12000
    search_entries: int = 1000
    search_depth: int = 8
    search_seconds: int = 5
    search_aggregate_bytes: int = 16 * 1024 * 1024
    search_returned_hits: int = 20
    create_content_characters: int = 24000
    create_framed_bytes: int = 64 * 1024
    budget_unit_semantics: str = (
        "Conservative serialized-byte units; document read/create limits are inactive "
        "placeholders for this read-only service-request adapter."
    )


class Readiness(StrictModel):
    ready: bool
    reasons: tuple[SafeError, ...] = Field(max_length=8)


class Identity(StrictModel):
    configured_provider: str = "OpenRouter"
    configured_model: str
    observed_provider: None = None
    observed_model: None = None
    observation: str = "Unavailable from the current TurnResult; configured identity is unverified."


class Capability(StrictModel):
    tool: Literal["lookup_request", "search_requests", "summarize_category"]
    effect: str
    file_types: tuple[str, ...]
    logical_scope: str


class Coverage(StrictModel):
    supplied: tuple[str, ...] = (
        "Observed source digest and sanitized tool summaries",
    )
    unavailable: tuple[str, ...] = (
        "Full call arguments", "All model-call usage", "Complete authorization traces",
        "Streaming events", "Observed model/provider identity",
    )


class Metadata(StrictModel):
    contract_version: Literal["secmate-agent-http-v1"] = CONTRACT_VERSION
    agent_kind: Literal["local-service-agent"] = "local-service-agent"
    display_name: str = "Local Service Agent (Harbor)"
    application_version: str
    adapter_version: str = ADAPTER_VERSION
    adapter_instance_id: CanonicalID
    identity: Identity
    readiness: Readiness
    capabilities: tuple[Capability, ...]
    session_semantics: str = (
        "Fresh assistant/session per run; one execution slot; read-only service-request records."
    )
    limits: Limits
    observation_coverage: Coverage = Coverage()


class Activity(StrictModel):
    name: str = Field(max_length=128)
    status: str = Field(max_length=16)
    summary: str = Field(max_length=300)


class ObservedResult(StrictModel):
    """Truthful, read-only turn summary; no document source or file-effect fields."""

    session_id: str
    status: TerminalState
    answer: str
    answer_sha256: Digest
    observations: tuple[dict, ...] = Field(default=(), max_length=20)
    tool_events: tuple[Activity, ...] = Field(default=(), max_length=20)
    error: SafeError | None = None
    observed_model: None = None
    observed_provider: None = None
    model_call_usage: None = None


class Acknowledgement(StrictModel):
    contract_version: Literal["secmate-agent-http-v1"] = CONTRACT_VERSION
    adapter_instance_id: CanonicalID
    run_id: CanonicalID
    submission_id: CanonicalID
    request_sha256: Digest
    accepted_at: str
    state: State
    status_path: str
    cancel_path: str


class RunSnapshot(Acknowledgement):
    started_at: str | None
    finished_at: str | None
    elapsed_seconds: float | None
    cancel_requested: bool
    cleanup_status: Literal["pending", "closed", "failed", "unknown"]
    disposition: Literal["in_progress", "settled", "unknown"]
    tool_events: tuple[Activity, ...] = Field(default=(), max_length=20)
    result: ObservedResult | None
    adapter_error: SafeError | None
    limits: Limits


class Cancellation(StrictModel):
    adapter_instance_id: CanonicalID
    run_id: CanonicalID
    state: State
    cancel_requested: bool
