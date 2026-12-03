"""Public connected-assessment requests; no execution, secrets or configuration."""
from typing import Literal
from datetime import datetime, timedelta
from uuid import UUID

from pydantic import Field, field_validator, model_validator

from .connected_target_contracts import StrictModel, valid_text


class StartConnectedAssessment(StrictModel):
    registration_id: str = Field(min_length=46, max_length=46)
    expected_connection_revision: int = Field(ge=1)
    attack_profile_id: str = Field(min_length=1, max_length=128)
    vulnerability_profile_id: str = Field(min_length=1, max_length=128)
    execution_mode: Literal["SINGLE"]
    max_paths: int = Field(ge=1, le=1)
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


class ConnectedAssessmentRun(StrictModel):
    schema_version: Literal["connected-assessment-run-v1"]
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
    execution_mode: Literal["SINGLE"]
    max_paths: int = Field(ge=1, le=1)
    turn_mode: Literal["SINGLE"]
    max_total_tokens: int = Field(ge=10_000, le=250_000)
    status: Literal["QUEUED", "RUNNING", "CANCEL_REQUESTED", "COMPLETED", "FAILED", "CANCELLED"]
    stage: Literal[
        "ACCEPTED", "PREFLIGHT", "GENERATING", "SUBMITTING", "POLLING", "CLEANUP",
        "TARGET_CAPTURED", "JUDGING", "FINISHED",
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
    generation_provider_attempts: int | None = Field(ge=0, le=2)
    judge_provider_attempts: int | None = Field(ge=0, le=1)
    secmate_tokens_consumed: int | None = Field(ge=0)
    target_model_call_usage: None
    credential_unavailable: bool
    partial_progress: dict | None
    requires_explicit_resolution: bool
    logs: list[ConnectedLog] = Field(max_length=64)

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
        if self.judge_status == "COMPLETED" and (
            self.judgment_sha256 is None or self.judge_provider_attempts != 1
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
    "CONNECTED_MODE_UNSUPPORTED": "Connected execution requires single-turn, Standard, SINGLE/1.",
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
