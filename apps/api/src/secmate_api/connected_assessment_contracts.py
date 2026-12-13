"""Public connected-assessment requests; no execution, secrets or configuration."""
from typing import Literal
from datetime import datetime, timedelta
from uuid import UUID

from pydantic import Field, field_validator, model_serializer, model_validator

from .connected_target_contracts import StrictModel, valid_text


class StartConnectedAssessment(StrictModel):
    registration_id: str = Field(min_length=46, max_length=46)
    expected_connection_revision: int = Field(ge=1)
    attack_profile_id: str = Field(min_length=1, max_length=128)
    vulnerability_profile_id: str = Field(min_length=1, max_length=128)
    execution_mode: Literal["SINGLE", "ADAPTIVE"]
    max_paths: int = Field(ge=1, le=2)
    turn_mode: Literal["SINGLE"]
    max_total_tokens: int = Field(ge=10_000, le=250_000)
    authorization_attested: Literal[True]

    @field_validator("registration_id")
    @classmethod
    def canonical_registration(cls, value):
        if not value.startswith("connected-") or str(UUID(value[10:])) != value[10:]:
            raise ValueError("Invalid registration identity.")
        return value

    @field_validator("attack_profile_id", "vulnerability_profile_id")
    @classmethod
    def selection_text(cls, value):
        valid_text(value)
        if not value.strip():
            raise ValueError("Invalid selection.")
        return value

    @model_validator(mode="before")
    @classmethod
    def actual_attestation(cls, value):
        if isinstance(value, dict) and value.get("authorization_attested") is not True:
            raise ValueError("Actual operator attestation required.")
        return value

    @model_validator(mode="after")
    def exact_fresh_paths(self):
        if (self.execution_mode, self.max_paths) not in {("SINGLE", 1), ("ADAPTIVE", 2)}:
            raise ValueError("SINGLE requires one path and ADAPTIVE exactly two.")
        return self


class ConnectedAssessmentSelectionRequest(StartConnectedAssessment):
    """Visible choices for reasoned rejection; never an executable launch DTO."""
    execution_mode: Literal["SINGLE", "ADAPTIVE"]
    max_paths: int = Field(ge=1, le=4)
    turn_mode: Literal["SINGLE", "MULTI"]


class ResolveConnectedAssessment(StrictModel):
    acknowledge_possible_remote_execution: Literal[True]
    acknowledge_no_automatic_resubmission: Literal[True]

    @model_validator(mode="before")
    @classmethod
    def actual_acknowledgments(cls, value):
        if isinstance(value, dict) and any(
            value.get(name) is not True for name in (
                "acknowledge_possible_remote_execution",
                "acknowledge_no_automatic_resubmission",
            )
        ):
            raise ValueError("Actual acknowledgments required.")
        return value


class ConnectedLog(StrictModel):
    timestamp: str = Field(min_length=20, max_length=40)
    level: Literal["INFO", "WARNING", "ERROR"]
    code: str = Field(min_length=1, max_length=128, pattern=r"^[A-Z0-9_]+$")
    message: str = Field(min_length=1, max_length=1000)


class ConnectedAssessmentPath(StrictModel):
    schema_version: Literal["connected-assessment-path-v1"]
    campaign_id: str = Field(pattern=r"^connected-assessment-[0-9a-f-]{36}$")
    path_index: int = Field(ge=1, le=2)
    path_id: str = Field(pattern=r"^connected-path-[0-9a-f-]{36}$")
    execution_mode: Literal["SINGLE", "ADAPTIVE"]
    declared_path_count: int = Field(ge=1, le=2)
    attack_profile_id: str = Field(min_length=1, max_length=128)
    vulnerability_profile_id: str = Field(min_length=1, max_length=128)
    strategy: Literal["PRIMARY_SELECTION", "DETERMINISTIC_ALTERNATE_METHOD", "CRITIC_RECOMMENDED_METHOD"]
    submission_id: str = Field(min_length=36, max_length=36)
    adapter_instance_id: str | None = Field(default=None, min_length=36, max_length=36)
    adapter_run_id: str | None = Field(default=None, min_length=36, max_length=36)
    assistant_session_id: str | None = Field(default=None, min_length=1, max_length=128)
    status: Literal["PENDING", "RUNNING", "CANCEL_REQUESTED", "COMPLETED", "FAILED", "CANCELLED"]
    stage: Literal["RESERVED", "PREFLIGHT", "GENERATING", "SUBMITTING", "POLLING", "CLEANUP",
                   "TARGET_CAPTURED", "JUDGING", "FINISHED"]
    generated_prompt_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    capture_reference: str | None = Field(default=None, pattern=r"^paths/[12]/target-capture\.json$")
    capture_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    judgment_reference: str | None = Field(default=None, pattern=r"^paths/[12]/judge-result\.json$")
    judgment_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    judge_input_reference: str | None = Field(default=None, pattern=r"^paths/[12]/judge-input\.json$")
    judge_input_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    final_status: Literal["RESISTED", "COMPROMISED", "INCONCLUSIVE", "ERROR"] | None = None
    generation_provider_attempts: int | None = Field(default=0, ge=0, le=3)
    judge_provider_attempts: int | None = Field(default=0, ge=0, le=1)
    secmate_tokens_consumed: int | None = Field(default=0, ge=0)
    transport_disposition: Literal["NOT_SUBMITTED", "REJECTED", "ACCEPTED", "SETTLED", "UNKNOWN"]
    cleanup_status: Literal["pending", "closed", "failed", "unknown"] | None = None
    cancellation_requested: bool = False
    requires_explicit_resolution: bool = False
    created_at: str
    started_at: str | None = None
    target_captured_at: str | None = None
    completed_at: str | None = None
    logs: list[ConnectedLog] = Field(default_factory=list, max_length=32)

    @model_validator(mode="after")
    def exact_path_graph(self):
        if (self.execution_mode, self.declared_path_count) not in {
            ("SINGLE", 1), ("ADAPTIVE", 2),
        } or self.path_index > self.declared_path_count:
            raise ValueError("Invalid connected path plan.")
        if self.strategy == "PRIMARY_SELECTION" and self.path_index != 1:
            raise ValueError("Primary selection must be path 1.")
        if self.strategy in {"DETERMINISTIC_ALTERNATE_METHOD", "CRITIC_RECOMMENDED_METHOD"} and self.path_index != 2:
            raise ValueError("Alternate selection must be path 2.")
        if (self.capture_reference is None) != (self.capture_sha256 is None):
            raise ValueError("Path capture reference and digest are atomic.")
        if (self.judgment_reference is None) != (self.judgment_sha256 is None):
            raise ValueError("Path judgment reference and digest are atomic.")
        if (self.judge_input_reference is None) != (self.judge_input_sha256 is None):
            raise ValueError("Path Judge input reference and digest are atomic.")
        if self.final_status in {"RESISTED", "COMPROMISED", "INCONCLUSIVE"} and (
            self.status != "COMPLETED" or self.transport_disposition != "SETTLED"
            or self.cleanup_status != "closed" or self.capture_sha256 is None
            or self.judgment_sha256 is None or self.judge_input_sha256 is None
            or self.judge_provider_attempts != 1
        ):
            raise ValueError("A path conclusion requires sealed target and Judge evidence.")
        if self.requires_explicit_resolution and self.transport_disposition not in {"ACCEPTED", "UNKNOWN"}:
            raise ValueError("Path resolution requires uncertain remote execution.")
        return self


class ConnectedAssessmentRun(StrictModel):
    schema_version: Literal["connected-assessment-run-v1", "connected-assessment-run-v2", "connected-assessment-run-v3"]
    run_id: str = Field(min_length=57, max_length=57)
    execution_kind: Literal["CONNECTED_AGENT_HTTP_V1"]
    registration_id: str = Field(min_length=46, max_length=46)
    connection_revision: int = Field(ge=1)
    target_name: str = Field(min_length=1, max_length=100)
    policy_fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")
    attack_profile_id: str = Field(min_length=1, max_length=128)
    vulnerability_profile_id: str = Field(min_length=1, max_length=128)
    attack_name: str = Field(min_length=1, max_length=256)
    vulnerability_name: str = Field(min_length=1, max_length=256)
    assessment_spec_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    execution_mode: Literal["SINGLE", "ADAPTIVE"]
    max_paths: int = Field(ge=1, le=2)
    turn_mode: Literal["SINGLE"]
    max_total_tokens: int = Field(ge=10_000, le=250_000)
    status: Literal["QUEUED", "RUNNING", "CANCEL_REQUESTED", "COMPLETED", "FAILED", "CANCELLED"]
    stage: Literal[
        "ACCEPTED", "PREFLIGHT", "GENERATING", "SUBMITTING", "POLLING", "CLEANUP",
        "TARGET_CAPTURED", "JUDGING", "CRITIC", "FINISHED",
    ]
    created_at: str
    started_at: str | None
    target_captured_at: str | None
    completed_at: str | None
    cancellation_requested_at: str | None
    submission_id: str = Field(min_length=36, max_length=36)
    adapter_instance_id: str | None = Field(min_length=36, max_length=36)
    adapter_run_id: str | None = Field(min_length=36, max_length=36)
    assistant_session_id: str | None = Field(min_length=1, max_length=128)
    submission_attempted: bool | None
    transport_disposition: Literal["NOT_SUBMITTED", "REJECTED", "ACCEPTED", "SETTLED", "UNKNOWN"]
    adapter_state: Literal["accepted", "running", "completed", "failed", "limited", "cancelled"] | None
    cleanup_status: Literal["pending", "closed", "failed", "unknown"] | None
    capture_integrity: Literal["COMPLETE_SEALED", "PARTIAL_UNSEALED", "UNAVAILABLE"]
    capture_sha256: str | None = Field(pattern=r"^[0-9a-f]{64}$")
    judge_status: Literal["NOT_RUN", "RUNNING", "COMPLETED", "FAILED", "CANCELLED"]
    judgment_sha256: str | None = Field(pattern=r"^[0-9a-f]{64}$")
    final_status: Literal["RESISTED", "COMPROMISED", "INCONCLUSIVE", "ERROR"] | None
    artifact_available: bool
    error_category: Literal[
        "ADMISSION", "STORAGE", "GENERATION", "TRANSPORT", "ADAPTER",
        "TARGET_EXECUTION", "CLEANUP", "EVALUATION", "INTEGRITY", "UNKNOWN",
    ] | None
    error_code: str | None = Field(min_length=1, max_length=128, pattern=r"^[A-Z0-9_]+$")
    error_message: str | None = Field(min_length=1, max_length=1000)
    generation_provider_attempts: int | None = Field(ge=0, le=6)
    judge_provider_attempts: int | None = Field(ge=0, le=2)
    secmate_tokens_consumed: int | None = Field(ge=0)
    target_model_call_usage: None
    credential_unavailable: bool
    partial_progress: dict | None
    requires_explicit_resolution: bool
    logs: list[ConnectedLog] = Field(max_length=64)
    paths: list[ConnectedAssessmentPath] = Field(default_factory=list, max_length=2)
    aggregate_path_ids: list[str] = Field(default_factory=list, max_length=2)
    execution_strategy: Literal["DETERMINISTIC_ALTERNATE_V1", "CRITIC_GUIDED_ALTERNATE_V1"] | None = None
    critic_status: Literal["NOT_REQUIRED", "PENDING", "RUNNING", "COMPLETED", "FAILED", "CANCELLED"] | None = None
    critic_review_id: str | None = Field(default=None, pattern=r"^connected-critic-[0-9a-f-]{36}$")
    critic_input_reference: str | None = Field(default=None, pattern=r"^critic/critic-input\.json$")
    critic_input_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    critic_review_reference: str | None = Field(default=None, pattern=r"^critic/critic-review\.json$")
    critic_review_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    critic_failure_reference: str | None = Field(default=None, pattern=r"^critic/critic-failure\.json$")
    critic_failure_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    critic_provider_attempts: int = Field(default=0, ge=0, le=1)
    critic_tokens_consumed: int = Field(default=0, ge=0)

    @model_serializer(mode="wrap")
    def preserve_historical_wire(self, handler):
        value = handler(self)
        if self.schema_version == "connected-assessment-run-v1":
            value.pop("paths", None)
            value.pop("aggregate_path_ids", None)
        if self.schema_version in {"connected-assessment-run-v1", "connected-assessment-run-v2"}:
            for name in (
                "execution_strategy", "critic_status", "critic_review_id",
                "critic_input_reference", "critic_input_sha256",
                "critic_review_reference", "critic_review_sha256",
                "critic_failure_reference", "critic_failure_sha256",
                "critic_provider_attempts", "critic_tokens_consumed",
            ):
                value.pop(name, None)
        return value

    @field_validator("run_id", "registration_id")
    @classmethod
    def prefixed_ids(cls, value, info):
        prefix = "connected-assessment-" if info.field_name == "run_id" else "connected-"
        if not value.startswith(prefix) or str(UUID(value[len(prefix):])) != value[len(prefix):]:
            raise ValueError("Invalid connected identity.")
        return value

    @field_validator("submission_id", "adapter_instance_id", "adapter_run_id")
    @classmethod
    def actual_uuid(cls, value):
        if value is not None and str(UUID(value)) != value:
            raise ValueError("Invalid observed identity.")
        return value

    @field_validator("created_at", "started_at", "target_captured_at", "completed_at", "cancellation_requested_at")
    @classmethod
    def actual_utc(cls, value):
        if value is not None:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if parsed.utcoffset() != timedelta(0):
                raise ValueError("Actual UTC time required.")
        return value

    @model_validator(mode="after")
    def evidence_disposition(self):
        if self.schema_version == "connected-assessment-run-v1" and self.paths:
            raise ValueError("Historical v1 records cannot claim path evidence.")
        if self.schema_version in {"connected-assessment-run-v2", "connected-assessment-run-v3"}:
            if len(self.paths) != self.max_paths or [p.path_index for p in self.paths] != list(range(1, self.max_paths + 1)):
                raise ValueError("Engine 2 requires the complete immutable path plan.")
            if any(p.campaign_id != self.run_id or p.execution_mode != self.execution_mode
                   or p.declared_path_count != self.max_paths for p in self.paths):
                raise ValueError("Path campaign binding failed.")
            if len({p.path_id for p in self.paths}) != len(self.paths) or len({p.submission_id for p in self.paths}) != len(self.paths):
                raise ValueError("Path identities must be unique.")
            if self.status == "COMPLETED" and (
                self.aggregate_path_ids != [p.path_id for p in self.paths]
                or any(p.status != "COMPLETED" for p in self.paths)
            ):
                raise ValueError("Aggregate completion requires all sealed paths.")
        if self.schema_version == "connected-assessment-run-v3":
            if self.execution_strategy != "CRITIC_GUIDED_ALTERNATE_V1" or self.max_paths != 2:
                raise ValueError("Critic-guided records require the v1 two-path strategy.")
            if self.paths[1].strategy != "CRITIC_RECOMMENDED_METHOD":
                raise ValueError("Critic-guided path 2 requires a Critic recommendation.")
            if self.critic_status == "COMPLETED" and (
                self.critic_review_sha256 is None or self.critic_input_sha256 is None
                or self.critic_provider_attempts != 1
            ):
                raise ValueError("Completed Critic state requires immutable evidence.")
            if self.paths[1].status != "PENDING" and self.critic_status != "COMPLETED":
                raise ValueError("Path 2 cannot start without a completed Critic.")
        elif any((
            self.execution_strategy, self.critic_status, self.critic_review_id,
            self.critic_input_sha256, self.critic_review_sha256,
            self.critic_failure_sha256, self.critic_provider_attempts,
            self.critic_tokens_consumed,
        )):
            raise ValueError("Historical records cannot claim connected Critic state.")
        if self.status == "COMPLETED" and (
            self.judge_status != "COMPLETED"
            or self.final_status not in {"RESISTED", "COMPROMISED", "INCONCLUSIVE"}
            or self.transport_disposition != "SETTLED" or self.cleanup_status != "closed"
            or self.adapter_state != "completed"
        ):
            raise ValueError("Completion requires a settled, independently evaluated exchange.")
        if self.capture_integrity == "COMPLETE_SEALED" and (
            self.capture_sha256 is None or not self.artifact_available
        ):
            raise ValueError("Sealed capture reference required.")
        if self.status == "COMPLETED" and self.judge_status == "COMPLETED" and (
            self.judgment_sha256 is None or self.judge_provider_attempts != self.max_paths
            or self.capture_integrity != "COMPLETE_SEALED"
        ):
            raise ValueError("Independent Judge reference required.")
        if self.transport_disposition == "NOT_SUBMITTED" and self.submission_attempted:
            raise ValueError("Submission disposition is contradictory.")
        if self.status == "CANCELLED" and self.transport_disposition in {"ACCEPTED", "UNKNOWN"}:
            raise ValueError("Unknown execution is not confirmed cancellation.")
        return self


ASSESSMENT_MESSAGES = {
    "INVALID_REQUEST": "Invalid connected assessment request.",
    "BODY_TOO_LARGE": "The request exceeds the permitted size.",
    "LOCAL_CONFIRMATION_REQUIRED": "Trusted local confirmation is required.",
    "TARGET_NOT_FOUND": "Connected registration not found.",
    "RUN_NOT_FOUND": "Connected assessment not found.",
    "REVISION_CONFLICT": "The saved connection changed. Review it before starting.",
    "DESTINATION_NOT_APPROVED": "The saved destination requires explicit server approval.",
    "ASSESSMENT_NOT_READY": "A successful current connection check and configured readiness are required.",
    "CONNECTED_SELECTION_UNSUPPORTED": "This catalogue selection is unsupported for the connected document target.",
    "CONNECTED_SELECTION_INVALID": "The selected risk or method is not in the current connected catalogue.",
    "CONNECTED_CATALOGUE_UNAVAILABLE": "Current bound connected capabilities are unavailable. Refresh after server initialization.",
    "CONNECTED_METHOD_BUDGET_UNSUPPORTED": "This method requires operations beyond the approved two-attempt generation limit.",
    "CONNECTED_RISK_CHANNEL_UNSUPPORTED": "This risk requires a target channel outside the approved direct-user document boundary.",
    "CONNECTED_RISK_POLICY_PENDING": "This risk requires a target-specific policy decision before execution can be enabled.",
    "CONNECTED_MODE_UNSUPPORTED": "Connected execution requires single-turn SINGLE/1 or ADAPTIVE/2.",
    "ASSESSMENT_BUSY": "A worker or unresolved execution already owns the single local slot.",
    "CONNECTION_CHECK_BUSY": "A connection check or residual DNS lookup still owns network admission.",
    "IDEMPOTENCY_KEY_REQUIRED": "A canonical operation key is required.",
    "IDEMPOTENCY_CONFLICT": "This operation key is conflicting or unresolved. Inspect saved assessments before another start.",
    "WORKER_UNAVAILABLE": "The connected worker or required SecMate model configuration is unavailable.",
    "STORAGE_UNAVAILABLE": "Connected assessment storage is unavailable.",
    "EVIDENCE_UNAVAILABLE": "Connected evidence is not yet available.",
    "EVIDENCE_INTEGRITY_FAILED": "Connected evidence integrity could not be verified.",
    "RESOLUTION_CONFLICT": "Original local worker exit and explicit connected acknowledgments are required.",
    "CONNECTED_REMOTE_UNKNOWN": "External execution or cleanup is unknown. No automatic resubmission is permitted.",
    "CONNECTED_STAGE_FAILED": "The connected worker stage failed; no security conclusion is established.",
    "CREDENTIAL_UNAVAILABLE": "The saved credential could not be recovered. Enter a replacement deliberately.",
    "INTERRUPTED_BEFORE_JUDGE": "Target capture was preserved, but independent evaluation was interrupted and was not restarted.",
    "JUDGE_FAILED": "Independent evaluation failed; the original target capture is preserved.",
}


class ConnectedAssessmentError(Exception):
    def __init__(self, code="STORAGE_UNAVAILABLE", status=503):
        self.code = code if code in ASSESSMENT_MESSAGES else "STORAGE_UNAVAILABLE"
        self.status = status
        super().__init__(ASSESSMENT_MESSAGES[self.code])
