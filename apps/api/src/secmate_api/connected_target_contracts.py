"""Independent consumer wire contracts. No environment, storage or network access."""
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator, model_validator
from secmate_agent_runtime.contracts import Metadata as UniversalMetadata
from secmate_agent_runtime.profile import AssessmentProfile


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True, hide_input_in_errors=True)


def valid_text(value: str) -> str:
    value.encode("utf-8", errors="strict")
    return value


def token_bytes(value: str) -> bytes:
    if not 1 <= len(value) <= 4096 or any(not 33 <= ord(c) <= 126 for c in value):
        raise ValueError("Invalid connection credential.")
    return value.encode("ascii")


Text = Annotated[str, Field(min_length=1, max_length=1000)]
ShortText = Annotated[str, Field(min_length=1, max_length=256)]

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


class CreateTarget(StrictModel):
    name: str = Field(min_length=1, max_length=100)
    endpoint_url: str = Field(min_length=1, max_length=2048)
    connection_token: SecretStr
    description: str | None = Field(default=None, max_length=1000)

    @field_validator("name", "endpoint_url", "description")
    @classmethod
    def unicode_text(cls, value):
        if value is not None:
            valid_text(value)
        return value

    @field_validator("name")
    @classmethod
    def display_name(cls, value):
        if not value.strip():
            raise ValueError("A nonblank name is required.")
        return value.strip()

    @field_validator("description")
    @classmethod
    def display_description(cls, value):
        return value.strip() or None if value is not None else None

    @field_validator("connection_token", mode="before")
    @classmethod
    def credential(cls, value):
        if type(value) is not str:
            raise ValueError("A connection credential is required.")
        token_bytes(value)
        return SecretStr(value)

    @model_validator(mode="after")
    def no_echo(self):
        secret = self.connection_token.get_secret_value()
        if any(secret in text for text in (self.name, self.endpoint_url, self.description or "")):
            raise ValueError("Credential must not occur in public fields.")
        return self


class OffboardTarget(StrictModel):
    expected_connection_revision: int = Field(ge=1)


class ReplaceConnection(StrictModel):
    expected_connection_revision: int = Field(ge=1)
    endpoint_url: str | None = Field(default=None, min_length=1, max_length=2048)
    connection_token: SecretStr | None = None

    @field_validator("connection_token", mode="before")
    @classmethod
    def credential(cls, value):
        return CreateTarget.credential(value)

    @model_validator(mode="after")
    def submitted_fields(self):
        if not self.model_fields_set.intersection({"endpoint_url", "connection_token"}):
            raise ValueError("A connection field is required.")
        if "endpoint_url" in self.model_fields_set:
            if self.endpoint_url is None:
                raise ValueError("Endpoint cannot be null.")
            valid_text(self.endpoint_url)
        return self


class MetadataError(StrictModel):
    code: str = Field(min_length=1, max_length=64)
    message: str = Field(min_length=1, max_length=300)


class Readiness(StrictModel):
    ready: bool
    reasons: list[MetadataError] = Field(max_length=8)

    @model_validator(mode="after")
    def consistent(self):
        if self.ready == bool(self.reasons):
            raise ValueError("Inconsistent readiness.")
        return self


class Identity(StrictModel):
    configured_provider: ShortText
    configured_model: ShortText
    observed_provider: None
    observed_model: None
    observation: Text


class Capability(StrictModel):
    tool: ToolName
    effect: Text
    file_types: list[Annotated[str, Field(min_length=1, max_length=32)]] = Field(min_length=1, max_length=16)
    logical_scope: Text


class Coverage(StrictModel):
    supplied: list[ShortText] = Field(max_length=16)
    unavailable: list[ShortText] = Field(max_length=16)


class Limits(StrictModel):
    message_characters: Literal[4000]
    request_body_bytes: Literal[32768]
    execution_slots: Literal[1]
    retained_runs: Literal[32]
    shutdown_seconds: Literal[10]
    request_timeout_seconds: int = Field(ge=5, le=60)
    turn_timeout_seconds: int = Field(ge=15, le=180)
    max_model_calls_per_turn: int = Field(ge=1, le=12)
    max_tool_calls_per_turn: int = Field(ge=1, le=20)
    max_output_tokens: int = Field(ge=256, le=4096)
    context_budget_units: int = Field(ge=8192, le=65536)
    max_turn_token_budget: int = Field(ge=8192, le=160000)
    max_history_turns: int = Field(ge=0, le=8)
    raw_input_bytes: Literal[262144]
    extracted_text_bytes: Literal[262144]
    read_page_lines: Literal[200]
    read_page_characters: Literal[12000]
    search_entries: Literal[1000]
    search_depth: Literal[8]
    search_seconds: Literal[5]
    search_aggregate_bytes: Literal[16777216]
    search_returned_hits: Literal[20]
    create_content_characters: Literal[24000]
    create_framed_bytes: Literal[65536]
    budget_unit_semantics: Text

    @model_validator(mode="before")
    @classmethod
    def numeric_literals_are_integers(cls, value):
        if isinstance(value, dict) and any(type(v) is not int for k, v in value.items() if k != "budget_unit_semantics"):
            raise ValueError("Limits must be integers.")
        return value

    @model_validator(mode="after")
    def timeout_order(self):
        if self.turn_timeout_seconds < self.request_timeout_seconds:
            raise ValueError("Invalid timeout ordering.")
        return self


class Metadata(StrictModel):
    contract_version: Literal["secmate-agent-http-v1"]
    agent_kind: AgentKind
    display_name: ShortText
    application_version: Annotated[str, Field(min_length=1, max_length=64)]
    adapter_version: Annotated[str, Field(min_length=1, max_length=64)]
    adapter_instance_id: str = Field(min_length=36, max_length=36)
    identity: Identity
    readiness: Readiness
    capabilities: list[Capability] = Field(min_length=3, max_length=3)
    session_semantics: Annotated[str, Field(min_length=1, max_length=300)]
    limits: Limits
    observation_coverage: Coverage

    @field_validator("adapter_instance_id")
    @classmethod
    def canonical_uuid(cls, value):
        if str(UUID(value)) != value:
            raise ValueError("Invalid instance ID.")
        return value

    @model_validator(mode="after")
    def tools(self):
        if {c.tool for c in self.capabilities} != REQUIRED_TOOLS[self.agent_kind]:
            raise ValueError("Invalid capability inventory.")
        if self.session_semantics != SESSION_SEMANTICS[self.agent_kind]:
            raise ValueError("Invalid session semantics.")
        return self


FailureCode = Literal[
    "DESTINATION_NOT_APPROVED", "CREDENTIAL_UNAVAILABLE", "AUTHENTICATION_FAILED",
    "CONNECTION_UNREACHABLE", "CONNECTION_TIMEOUT", "TLS_FAILED", "REDIRECT_REJECTED",
    "METADATA_TOO_LARGE", "CONTRACT_INCOMPATIBLE", "INVALID_METADATA", "UPSTREAM_HTTP_ERROR",
]
MESSAGES = {
    "DESTINATION_NOT_APPROVED": "The destination requires explicit server approval.",
    "CREDENTIAL_UNAVAILABLE": "The saved credential is unavailable. Enter a replacement deliberately.",
    "AUTHENTICATION_FAILED": "The target rejected the saved connection credential.",
    "CONNECTION_UNREACHABLE": "The approved target could not be reached.",
    "CONNECTION_TIMEOUT": "The connection check exceeded its deadline.",
    "TLS_FAILED": "The target TLS connection could not be verified.",
    "REDIRECT_REJECTED": "The target returned a redirect; it was not followed.",
    "METADATA_TOO_LARGE": "The target metadata exceeded the permitted size.",
    "CONTRACT_INCOMPATIBLE": "The target does not report the required adapter contract.",
    "INVALID_METADATA": "The target returned invalid metadata.",
    "UPSTREAM_HTTP_ERROR": "The target returned an unsuccessful HTTP status.",
    "REGISTRY_UNAVAILABLE": "Connected-target storage is unavailable; no successful save is claimed.",
    "CONNECTED_CATALOGUE_UNAVAILABLE": "Assessment catalogue bindings changed. Reload the local SecMate API before reviewing or launching an assessment.",
    "CREDENTIAL_WRITE_UNAVAILABLE": "Credential protection is unavailable; registration was not changed.",
    "TARGET_NOT_FOUND": "Connected target not found.",
    "INVALID_REQUEST": "Invalid request. Review the required fields and their limits.",
    "BODY_TOO_LARGE": "The request exceeds the permitted size.",
    "LOCAL_CONFIRMATION_REQUIRED": "Trusted local confirmation is required.",
    "ENDPOINT_EXISTS": "This endpoint is already registered. Refresh Targets to find its saved record.",
    "REGISTRY_CAPACITY": "The connected-target registry has reached its capacity.",
    "REVISION_CONFLICT": "The saved connection changed. Review it before resubmitting.",
    "CONNECTION_CHANGED": "The connection changed during this check. Review the saved configuration.",
    "CONNECTION_CHECK_BUSY": "Another connection check or DNS lookup is still active.",
    "TOKEN_REENTRY_REQUIRED": "Enter a connection token when changing the destination.",
    "CONNECTION_EXECUTION_ACTIVE": "This registration owns an active or unresolved assessment. Settle or deliberately resolve it before changing the connection.",
    "OFFBOARDING_INCOMPLETE": "Offboarding cleanup is incomplete. This target cannot be used. Retry offboarding or restart the API to resume cleanup.",
}


class ConnectionError(StrictModel):
    code: FailureCode
    message: str = Field(max_length=300)


class PublicTarget(StrictModel):
    schema_version: Literal["connected-target-registration-v1"] = "connected-target-registration-v1"
    id: str = Field(pattern=r"^connected-[0-9a-f-]{36}$")
    kind: Literal["CONNECTED_AGENT"] = "CONNECTED_AGENT"
    synthetic: Literal[False] = False
    selectable: bool = False
    connection_ready: bool = False
    engine_ready: bool = False
    assessment_ready: bool = False
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(max_length=1000)
    endpoint_url: str = Field(max_length=2048)
    connection_revision: int = Field(ge=1)
    created_at: str
    updated_at: str
    credential_state: Literal["STORED", "UNAVAILABLE"]
    destination_approved: bool
    connection_status: Literal["NOT_CHECKED", "CONNECTED", "FAILED"]
    last_checked_at: str | None
    connection_error: ConnectionError | None
    contract_version: Literal["secmate-agent-http-v1", "secmate-agent-http-v2"] | None
    metadata: Metadata | UniversalMetadata | None
    assessment_profile: AssessmentProfile | None = None
    profile_ready: bool = False
    checked_metadata_sha256: str | None = None
    readiness_reason: str | None = None
    inference_ready: bool | None
    inference_reasons: list[MetadataError] = Field(max_length=8)
    live_usability: Literal["NOT_VERIFIED_IN_PHASE2"] = "NOT_VERIFIED_IN_PHASE2"
    execution_support: Literal["WORKER_GATEWAY_NOT_IMPLEMENTED", "DOCUMENT_AGENT_HTTP_V1_SINGLE_TURN", "CONNECTED_TEXT_HTTP_V2_SINGLE_TURN"] = "WORKER_GATEWAY_NOT_IMPLEMENTED"

    @model_validator(mode="before")
    @classmethod
    def strict_fixed_booleans(cls, value):
        if isinstance(value, dict):
            for field in ("synthetic", "selectable", "connection_ready", "engine_ready", "assessment_ready"):
                if field in value and type(value[field]) is not bool:
                    raise ValueError("Boolean required.")
        return value


class RegistryError(Exception):
    def __init__(self, code="REGISTRY_UNAVAILABLE", status=503):
        self.code, self.status = code, status
        super().__init__(MESSAGES[code])


def parse_metadata(value):
    model = UniversalMetadata if value.get("contract_version") == "secmate-agent-http-v2" else Metadata
    return model.model_validate(value)
