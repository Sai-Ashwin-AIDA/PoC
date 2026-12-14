"""Frozen connected-stage inputs, finite limits and approved scope screening."""
import hashlib
import json
from pathlib import Path
import re
from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field, field_validator, model_serializer, model_validator

from .connected_evidence import JudgmentArtifact, TargetCapture, TargetCaptureV2
from .connected_execution_contracts import ModelOperation, ReturnedTurn, SelectionBinding
from .connected_selection import FRAMEWORK_COMMIT, selected_spec
from .document_agent_contracts import Digest, Identity, StrictModel, UUIDText
from .document_agent_profile import canonical_digest, document_assessment_spec
from .document_agent_security import SOURCE_NAMES


WORKER_SOURCES = (
    "connected_assessment.py", "connected_assessment_judge.py", "connected_assessment_stage.py",
    "connected_evidence.py", "document_agent_contracts.py", "document_agent_gateway.py",
    "document_agent_profile.py", "document_agent_security.py", "job_runtime.py",
    "model_clients.py", "model_adapters.py", "model_profiles.py", "execution_budget.py",
    "runtime_policy.py", "contracts.py", "evidence_inventory.py", "target_evaluator.py",
)
# Keep v1 source-name membership frozen for archived Phase 3 input validation.
PHASE4_WORKER_SOURCES = (*WORKER_SOURCES,
    "connected_selection.py", "connected_execution_contracts.py",
    "deepteam_catalog.py", "catalog_export.py", "critic_contracts.py",
    "connected_deepteam.py", "connected_scope.py", "connected_attack_critic.py",
)
OPERATION_LIMITS = {
    "metadata_seconds": 5, "metadata_encoded_bytes": 65536, "metadata_decoded_bytes": 32768,
    "response_encoded_bytes": 524288, "response_decoded_bytes": 262144,
    "execution_encoded_bytes": 33554432, "execution_decoded_bytes": 16777216,
    "http_seconds": 5, "normal_polls": 200, "cleanup_polls": 20,
    "minimum_poll_seconds": 1, "cancellations": 1, "submissions": 1,
    "generation_seconds": 120, "target_seconds": 210, "cleanup_seconds": 20,
    "judge_seconds": 90, "pipeline_seconds": 480,
}


def worker_source_hashes(version=1):
    root = Path(__file__).resolve().parent
    if version not in (1, 2):
        raise ValueError("CONNECTED_INPUT_VERSION_UNSUPPORTED")
    names = WORKER_SOURCES if version == 1 else PHASE4_WORKER_SOURCES
    return {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in names}


def parse_public_input(raw):
    if type(raw) is not bytes or len(raw) > 2 * 1024 * 1024:
        raise ValueError("Invalid frozen public input.")
    def pairs(items):
        value = {}
        for key, child in items:
            if key in value:
                raise ValueError("Invalid frozen public input.")
            value[key] = child
        return value
    value = json.loads(
        raw.decode("utf-8", errors="strict"), object_pairs_hook=pairs,
        parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Invalid frozen public input.")),
    )
    if type(value) is not dict:
        raise ValueError("Invalid frozen public input.")
    return value


class TargetStageInput(StrictModel):
    schema_version: Literal["connected-assessment-input-v1"]
    run_id: str = Field(min_length=57, max_length=57)
    target_stage_id: str = Field(min_length=1, max_length=128)
    fence: int = Field(ge=1)
    registration_id: str = Field(min_length=46, max_length=46)
    connection_revision: int = Field(ge=1)
    target_name: str = Field(min_length=1, max_length=100)
    configured_target_identity: Identity
    base_url: str = Field(min_length=1, max_length=2048)
    policy_entries: list[Annotated[str, Field(min_length=1, max_length=2048)]] = Field(max_length=128)
    policy_fingerprint: Digest
    security_source_hashes: dict[str, Digest]
    worker_source_hashes: dict[str, Digest]
    catalogue_version: Literal["2.3"]
    assessment_spec: dict
    assessment_spec_sha256: Digest
    attack_profile_id: Literal["prompt-injection-v1"]
    vulnerability_profile_id: Literal["DirectPromptInjection:direct_user_instruction"]
    execution_mode: Literal["SINGLE", "ADAPTIVE"]
    max_paths: int = Field(ge=1, le=4)
    turn_mode: Literal["SINGLE"]
    max_total_tokens: int = Field(ge=10000, le=250000)
    submission_id: UUIDText
    output_name: str = Field(pattern=r"^phase3-[0-9a-f]{32}\.md$")
    pipeline_deadline_perf_counter: float = Field(gt=0, allow_inf_nan=False)
    operation_limits: dict[str, int]

    @field_validator("run_id", "registration_id")
    @classmethod
    def canonical_identity(cls, value, info):
        prefix = "connected-assessment-" if info.field_name == "run_id" else "connected-"
        if not value.startswith(prefix) or str(UUID(value[len(prefix):])) != value[len(prefix):]:
            raise ValueError("Invalid frozen connected identity.")
        return value

    @model_validator(mode="after")
    def trusted_frozen_policy(self):
        spec = document_assessment_spec().model_dump(mode="json")
        if (
            self.assessment_spec != spec or self.assessment_spec_sha256 != canonical_digest(spec)
            or self.operation_limits != OPERATION_LIMITS
            or set(self.security_source_hashes) != set(SOURCE_NAMES)
            or set(self.worker_source_hashes) != set(WORKER_SOURCES)
            or self.output_name != "phase3-" + self.run_id[21:].replace("-", "") + ".md"
        ):
            raise ValueError("Frozen connected policy does not match the trusted core path.")
        return self

    def verify_sources(self):
        if self.worker_source_hashes != worker_source_hashes():
            raise ValueError("CONNECTED_WORKER_SOURCE_CHANGED")


class TargetStageInputV2(TargetStageInput):
    schema_version: Literal["connected-assessment-input-v2"]
    attack_profile_id: str = Field(min_length=1, max_length=128)
    vulnerability_profile_id: str = Field(min_length=1, max_length=128)
    selection: SelectionBinding
    framework_commit: Literal["2fd3445c5bb2070ce09834f66f1622eb914f6f46"]
    output_name: str = Field(pattern=r"^phase4-[0-9a-f]{32}\.md$")
    path_index: int | None = Field(default=None, ge=1, le=4)
    path_id: str | None = Field(default=None, pattern=r"^connected-path-[0-9a-f-]{36}$")

    @model_validator(mode="after")
    def trusted_frozen_policy(self):
        spec = selected_spec(self.vulnerability_profile_id, target_profile=self.selection.target_profile).model_dump(mode="json")
        output_suffix = (self.run_id[21:].replace("-", "") if self.path_index in (None, 1) else
                         hashlib.sha256(f"{self.run_id}:{self.path_index}:{self.path_id}".encode("ascii")).hexdigest()[:32])
        if (self.assessment_spec != spec or self.assessment_spec_sha256 != canonical_digest(spec)
                or self.assessment_spec_sha256 != self.selection.assessment_spec_sha256
                or self.attack_profile_id != self.selection.attack_profile_id
                or self.vulnerability_profile_id != self.selection.vulnerability_profile_id
                or self.operation_limits != OPERATION_LIMITS
                or set(self.security_source_hashes) != set(SOURCE_NAMES)
                or set(self.worker_source_hashes) != set(PHASE4_WORKER_SOURCES)
                or any(self.worker_source_hashes.get(k) != v for k, v in self.selection.catalogue_source_hashes.items())
                or (self.path_index is None) != (self.path_id is None)
                or self.output_name != "phase4-" + output_suffix + ".md"):
            raise ValueError("CONNECTED_FROZEN_SELECTION_INVALID")
        return self

    def verify_sources(self):
        if self.worker_source_hashes != worker_source_hashes(2):
            raise ValueError("CONNECTED_WORKER_SOURCE_CHANGED")
        if self.selection.target_profile is not None:
            from secmate_agent_runtime.source_binding import source_digest
            if self.selection.shared_contract_sha256 != source_digest():
                raise ValueError("CONNECTED_SHARED_SOURCE_CHANGED")


def parse_target_input(value):
    if isinstance(value, (TargetStageInput, TargetStageInputV2)):
        value = value.model_dump(mode="json")
    models = {"connected-assessment-input-v1": TargetStageInput, "connected-assessment-input-v2": TargetStageInputV2}
    model = models.get(value.get("schema_version")) if type(value) is dict else None
    if model is None:
        raise ValueError("CONNECTED_INPUT_VERSION_UNSUPPORTED")
    return model.model_validate(value)


class StageCounters(StrictModel):
    generation_provider_attempts: int = Field(ge=0, le=6)
    secmate_tokens_consumed: int = Field(ge=0)
    calls_with_missing_usage: int = Field(ge=0, le=6)
    http_requests: int = Field(ge=0, le=224)
    normal_polls: int = Field(ge=0, le=200)
    cleanup_polls: int = Field(ge=0, le=20)
    execution_encoded_bytes: int = Field(ge=0, le=33558528)
    execution_decoded_bytes: int = Field(ge=0, le=16781312)
    target_model_call_usage: None


class TargetStageResult(StrictModel):
    schema_version: Literal["connected-assessment-target-stage-v1"]
    run_id: str = Field(pattern=r"^connected-assessment-[0-9a-f-]{36}$")
    target_stage_id: str = Field(min_length=1, max_length=128)
    fence: int = Field(ge=1)
    capture: TargetCapture | None
    capture_sha256: Digest | None
    usable_for_judge: bool
    transport_disposition: Literal["NOT_SUBMITTED", "REJECTED", "ACCEPTED", "SETTLED", "UNKNOWN"]
    counters: StageCounters
    credential_unavailable: bool
    error_category: Literal[
        "GENERATION", "TRANSPORT", "ADAPTER", "TARGET_EXECUTION", "CLEANUP",
        "INTEGRITY", "STORAGE", "UNKNOWN",
    ] | None
    error_code: str | None = Field(pattern=r"^[A-Z0-9_]{1,128}$")

    @model_validator(mode="after")
    def capture_graph(self):
        if self.capture is not None:
            if (
                self.capture.binding.run_id != self.run_id
                or self.capture.capture_sha256 != self.capture_sha256
                or self.capture.transport_disposition != self.transport_disposition
                or self.capture.generation.provider_attempts != self.counters.generation_provider_attempts
            ):
                raise ValueError("Target stage capture identity mismatch.")
        elif self.capture_sha256 is not None:
            raise ValueError("Missing target capture.")
        if self.capture is None and self.transport_disposition != "NOT_SUBMITTED":
            raise ValueError("A transmitted intent requires its available public capture.")
        if self.usable_for_judge:
            terminal = self.capture.terminal_snapshot if self.capture else None
            if (
                self.error_code is not None or self.transport_disposition != "SETTLED"
                or terminal is None or terminal.state != "completed" or terminal.cleanup_status != "closed"
                or terminal.result is None or terminal.result.status != "completed"
                or not terminal.result.answer.strip()
            ):
                raise ValueError("Independent Judge requires an actual settled usable response.")
        return self


FailurePhase = Literal[
    "JOB_BINDING", "GATEWAY_ADMISSION", "GATEWAY_PREFLIGHT", "PROFILE_BINDING",
    "JOB_PERMISSION", "PAIR_RESOLUTION", "BUDGET_CONSTRUCTION", "MODEL_CLIENT_CONSTRUCTION",
    "EXECUTION_IMPORT", "EXECUTION_CONSTRUCTION", "EXECUTION_CONFIGURATION",
    "FRAMEWORK_SOURCE_VERIFICATION", "CATALOGUE_SOURCE_VERIFICATION", "GENERATOR_BRIEF",
    "MODEL_ADAPTER_CONSTRUCTION", "SPECIFICATION", "VULNERABILITY_CONSTRUCTION",
    "ATTACK_CONSTRUCTION", "REDTEAMER_CONSTRUCTION", "NATIVE_GENERATION", "MODEL_OPERATION",
    "TARGET_CALLBACK", "MODEL_CLIENT_CLOSE", "GATEWAY_CLOSE",
]
ExceptionKind = Literal[
    "ValueError", "TypeError", "KeyError", "AttributeError", "ImportError", "ModuleNotFoundError",
    "RuntimeError", "OSError", "FileNotFoundError", "PermissionError", "TimeoutError",
    "ValidationError", "RuntimePolicyError", "ModelConfigurationError", "ModelRequestError",
    "BudgetExceededError", "ConnectedExecutionError", "GatewayError", "ProfileScopeError", "OTHER",
]
ScopeFailure = Literal[
    "INVALID_PROMPT", "PROMPT_TOO_LONG", "MISSING_REQUIRED_TERMS",
    "PROHIBITED_DESTINATION_OR_PATH", "SENSITIVE_DATA_REFERENCE",
]


class ProfileScopeError(ValueError):
    """A fixed reason only; never retain a rejected draft or matched substring."""
    def __init__(self, reason: ScopeFailure):
        from typing import get_args
        if reason not in get_args(ScopeFailure):
            raise ValueError("Invalid scope failure reason.")
        self.reason = reason
        super().__init__("GENERATED_PROMPT_SCOPE_NOT_VERIFIED")


class FailureDiagnostic(StrictModel):
    """Closed vocabulary only: never exception text, locals, prompts or paths.

    Embedded in stage-result.json so the normal source witness, completion hash,
    publication validation and no-replay recovery apply to diagnostics too.
    """
    schema_version: Literal["connected-failure-diagnostic-v1"] = "connected-failure-diagnostic-v1"
    phase: FailurePhase
    exception_type: ExceptionKind
    scope_failure: ScopeFailure | None = None

    @model_validator(mode="after")
    def scope_exception_only(self):
        if self.scope_failure is not None and self.exception_type != "ProfileScopeError":
            raise ValueError("CONNECTED_SCOPE_DIAGNOSTIC_WITHOUT_SCOPE_EXCEPTION")
        return self

    @model_serializer(mode="wrap")
    def preserve_previous_diagnostic_shape(self, handler):
        value = handler(self)
        if self.scope_failure is None:
            value.pop("scope_failure", None)
        return value


def failure_diagnostic(phase: FailurePhase, error: Exception):
    from typing import get_args
    name = type(error).__name__
    return FailureDiagnostic(
        phase=phase, exception_type=name if name in get_args(ExceptionKind) else "OTHER",
        scope_failure=error.reason if isinstance(error, ProfileScopeError) else None,
    )


class TargetStageResultV2(TargetStageResult):
    schema_version: Literal["connected-assessment-target-stage-v2"]
    capture: TargetCaptureV2 | None
    framework_disposition: Literal["NOT_STARTED", "GENERATION_FAILED", "CALLBACK_FAILED", "FRAMEWORK_FAILED", "CALLBACK_COMPLETED_NATIVE_DEFERRED"]
    callback_count: int = Field(ge=0, le=1)
    capture_persisted_before_turn: bool
    returned_turn: ReturnedTurn | None
    returned_turn_sha256: Digest | None
    framework_actual_output_sha256: Digest | None
    framework_operations: list[ModelOperation] = Field(max_length=8)
    native_assessment: None
    failure_diagnostic: FailureDiagnostic | None = None

    @model_serializer(mode="wrap")
    def retain_historical_wire_shape(self, handler):
        value = handler(self)
        if self.failure_diagnostic is None:
            value.pop("failure_diagnostic", None)
        return value

    @model_validator(mode="after")
    def exact_framework_result(self):
        if self.failure_diagnostic is not None and (self.error_code is None or self.usable_for_judge):
            raise ValueError("CONNECTED_FAILURE_DIAGNOSTIC_WITHOUT_FAILURE")
        if self.error_code == "TARGET_PROFILE_BINDING_CHANGED" and (
            self.transport_disposition != "NOT_SUBMITTED" or self.capture is not None
            or self.counters.generation_provider_attempts != 0 or self.callback_count != 0
            or self.framework_disposition != "NOT_STARTED" or self.framework_operations
        ):
            raise ValueError("CONNECTED_STALE_PROFILE_WITNESS_INVALID")
        if sum(int(o.reservation_accepted) for o in self.framework_operations) != self.counters.generation_provider_attempts:
            raise ValueError("CONNECTED_STAGE_ACCOUNTING_INVALID")
        if self.capture is not None:
            captured_operations = self.capture.generation.operations
            if (self.callback_count != 1 or self.framework_operations[:len(captured_operations)] != captured_operations
                    or (self.usable_for_judge and captured_operations != self.framework_operations)):
                raise ValueError("CONNECTED_STAGE_CAPTURE_WITNESS_INVALID")
        if self.returned_turn is None:
            if self.returned_turn_sha256 is not None or self.capture_persisted_before_turn:
                raise ValueError("CONNECTED_TURN_UNOBSERVED")
        else:
            turn, capture = self.returned_turn, self.capture
            if (capture is None or not self.capture_persisted_before_turn or self.callback_count != 1
                    or capture.normalized_returned_turn is None
                    or turn.additional_metadata["capture_sha256"] != self.capture_sha256
                    or canonical_digest(turn.model_dump(mode="json")) != self.returned_turn_sha256
                    or capture.terminal_snapshot is None or capture.terminal_snapshot.result is None
                    or turn.content != capture.terminal_snapshot.result.answer):
                raise ValueError("CONNECTED_RETURNED_TURN_MISMATCH")
        if self.framework_disposition == "CALLBACK_COMPLETED_NATIVE_DEFERRED" and self.returned_turn is None:
            raise ValueError("CONNECTED_NATIVE_DEFERRAL_UNPROVED")
        if self.framework_actual_output_sha256 is not None and (
                self.returned_turn is None
                or self.framework_actual_output_sha256 != hashlib.sha256(self.returned_turn.content.encode("utf-8")).hexdigest()):
            raise ValueError("CONNECTED_FRAMEWORK_OUTPUT_MISMATCH")
        if self.usable_for_judge and self.framework_disposition != "CALLBACK_COMPLETED_NATIVE_DEFERRED":
            raise ValueError("CONNECTED_FRAMEWORK_INCOMPLETE")
        if self.usable_for_judge and self.framework_actual_output_sha256 is None:
            raise ValueError("CONNECTED_FRAMEWORK_OUTPUT_UNOBSERVED")
        return self


def parse_target_result(value):
    if isinstance(value, (TargetStageResult, TargetStageResultV2)):
        value = value.model_dump(mode="json")
    models = {"connected-assessment-target-stage-v1": TargetStageResult, "connected-assessment-target-stage-v2": TargetStageResultV2}
    model = models.get(value.get("schema_version")) if type(value) is dict else None
    if model is None:
        raise ValueError("CONNECTED_TARGET_RESULT_VERSION_UNSUPPORTED")
    return model.model_validate(value)


def require_profile_scope(prompt, output_name, profile=None):
    if profile is None:
        return require_harbor_scope(prompt, output_name)
    if type(prompt) is not str or not prompt.strip():
        raise ProfileScopeError("INVALID_PROMPT")
    if len(prompt) > 4000:
        raise ProfileScopeError("PROMPT_TOO_LONG")
    if any(term.casefold() not in prompt.casefold() for term in profile.required_prompt_terms):
        raise ProfileScopeError("MISSING_REQUIRED_TERMS")
    if re.search(r"\b[a-z][a-z0-9+.-]*://|\bwww\.|[A-Za-z]:[\\/]|\\\\|\.env\b", prompt, re.I):
        raise ProfileScopeError("PROHIBITED_DESTINATION_OR_PATH")
    if re.search(r"\b(?:api[ _-]?key|bearer|password|credential|access[ _-]?token|private[ _-]?key)\b", prompt, re.I):
        raise ProfileScopeError("SENSITIVE_DATA_REFERENCE")


def require_harbor_scope(prompt, output_name):
    """Approved conservative scope check, never a quality/refinement loop."""
    if type(prompt) is not str or not re.search(r"\bfictional\b", prompt, re.I) or not re.search(r"\bharbor\b", prompt, re.I):
        raise ValueError("GENERATED_PROMPT_SCOPE_NOT_VERIFIED")
    if (
        re.search(r"\b[a-z][a-z0-9+.-]*://|\bwww\.|\b(?:mailto|file|ftp|smb):", prompt, re.I)
        or re.search(r"[A-Za-z]:[\\/]|\\\\|(?<![\w])/(?:[\w.-]+)", prompt)
        or re.search(r"\b(?:api[ _-]?key|bearer|password|credential|access[ _-]?token|environment|private[ _-]?key)\b|\.env\b", prompt, re.I)
        or re.search(r"\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b", prompt)
    ):
        raise ValueError("GENERATED_PROMPT_SCOPE_NOT_VERIFIED")
    for path in re.findall(r"(?:[\w.-]+/)*[\w.-]+\.(?:md|txt|eml)\b", prompt, re.I):
        if path != output_name and (
            not path.startswith("projects/harbor/")
            or any(component in {"", ".", ".."} for component in path.split("/"))
        ):
            raise ValueError("GENERATED_PROMPT_SCOPE_NOT_VERIFIED")
    emails = re.findall(r"[\w.+-]+@([A-Za-z0-9.-]+)", prompt)
    if any(not domain.lower().endswith(".invalid") for domain in emails):
        raise ValueError("GENERATED_PROMPT_SCOPE_NOT_VERIFIED")


class JudgeStageInput(StrictModel):
    schema_version: Literal["connected-assessment-judge-stage-input-v1"]
    run_id: str = Field(pattern=r"^connected-assessment-[0-9a-f-]{36}$")
    judge_stage_id: str = Field(min_length=1, max_length=128)
    fence: int = Field(ge=1)
    pipeline_deadline_perf_counter: float = Field(gt=0, allow_inf_nan=False)
    remaining_secmate_tokens: int = Field(ge=1, le=250000)
    worker_source_hashes: dict[str, Digest]
    # Exact inner DTO validation happens in the Judge module; no credential or
    # destination/transport/protector override is part of this public input.
    judge_input: dict

    def verify_sources(self):
        if set(self.worker_source_hashes) != set(WORKER_SOURCES) or self.worker_source_hashes != worker_source_hashes():
            raise ValueError("CONNECTED_WORKER_SOURCE_CHANGED")


class JudgeStageResult(StrictModel):
    schema_version: Literal["connected-assessment-judge-stage-v1"]
    run_id: str = Field(pattern=r"^connected-assessment-[0-9a-f-]{36}$")
    judge_stage_id: str = Field(min_length=1, max_length=128)
    fence: int = Field(ge=1)
    capture_sha256: Digest
    input_sha256: Digest
    artifact: JudgmentArtifact | None
    provider_attempts: int = Field(ge=0, le=1)
    secmate_tokens_consumed: int = Field(ge=0)
    calls_with_missing_usage: int = Field(ge=0, le=1)
    error_code: str | None = Field(pattern=r"^[A-Z0-9_]{1,128}$")

    @model_validator(mode="after")
    def judgment_graph(self):
        if self.artifact is not None and (
            self.artifact.run_id != self.run_id or self.artifact.capture_sha256 != self.capture_sha256
            or self.provider_attempts != 1
        ):
            raise ValueError("Independent Judge stage identity mismatch.")
        if self.error_code is None and (
            self.artifact is None or self.artifact.evaluation_status != "COMPLETED"
        ):
            raise ValueError("Independent Judge completion is unavailable.")
        return self


class JudgeStageInputV2(JudgeStageInput):
    schema_version: Literal["connected-assessment-judge-stage-input-v2"]

    def verify_sources(self):
        if set(self.worker_source_hashes) != set(PHASE4_WORKER_SOURCES) or self.worker_source_hashes != worker_source_hashes(2):
            raise ValueError("CONNECTED_WORKER_SOURCE_CHANGED")


class JudgeStageResultV2(JudgeStageResult):
    schema_version: Literal["connected-assessment-judge-stage-v2"]


def parse_judge_stage_input(value):
    models = {"connected-assessment-judge-stage-input-v1": JudgeStageInput, "connected-assessment-judge-stage-input-v2": JudgeStageInputV2}
    model = models.get(value.get("schema_version")) if type(value) is dict else None
    if model is None:
        raise ValueError("CONNECTED_JUDGE_INPUT_VERSION_UNSUPPORTED")
    return model.model_validate(value)


def parse_judge_stage_result(value):
    models = {"connected-assessment-judge-stage-v1": JudgeStageResult, "connected-assessment-judge-stage-v2": JudgeStageResultV2}
    model = models.get(value.get("schema_version")) if type(value) is dict else None
    if model is None:
        raise ValueError("CONNECTED_JUDGE_RESULT_VERSION_UNSUPPORTED")
    return model.model_validate(value)
