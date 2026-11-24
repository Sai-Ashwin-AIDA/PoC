"""Frozen connected-stage inputs, finite limits and approved scope screening."""
import hashlib
import json
from pathlib import Path
import re
from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field, field_validator, model_validator

from .connected_evidence import JudgmentArtifact, TargetCapture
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
OPERATION_LIMITS = {
    "metadata_seconds": 5, "metadata_encoded_bytes": 65536, "metadata_decoded_bytes": 32768,
    "response_encoded_bytes": 524288, "response_decoded_bytes": 262144,
    "execution_encoded_bytes": 33554432, "execution_decoded_bytes": 16777216,
    "http_seconds": 5, "normal_polls": 200, "cleanup_polls": 20,
    "minimum_poll_seconds": 1, "cancellations": 1, "submissions": 1,
    "generation_seconds": 120, "target_seconds": 210, "cleanup_seconds": 20,
    "judge_seconds": 90, "pipeline_seconds": 480,
}


def worker_source_hashes():
    root = Path(__file__).resolve().parent
    return {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in WORKER_SOURCES}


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
    execution_mode: Literal["SINGLE"]
    max_paths: int = Field(ge=1, le=1)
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


class StageCounters(StrictModel):
    generation_provider_attempts: int = Field(ge=0, le=2)
    secmate_tokens_consumed: int = Field(ge=0)
    calls_with_missing_usage: int = Field(ge=0, le=2)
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
