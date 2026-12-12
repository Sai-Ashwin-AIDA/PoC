"""Connected capture identities and real observations, never synthetic ToolAttempts."""
import hashlib
from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field, field_validator, model_validator
from secmate_agent_runtime import contracts as universal

from .connected_assessment import GenerationArtifact
from .document_agent_contracts import (
    Acknowledgement, Digest, Metadata, RunSnapshot, StrictModel, UUIDText,
)
from .document_agent_profile import canonical_digest


class TargetBinding(StrictModel):
    run_id: str = Field(min_length=57, max_length=57)
    registration_id: str = Field(min_length=46, max_length=46)
    connection_revision: int = Field(ge=1)
    policy_fingerprint: Digest
    base_url: str = Field(min_length=1, max_length=2048)
    adapter_instance_id: UUIDText
    submission_id: UUIDText
    request_sha256: Digest
    adapter_run_id: UUIDText | None
    path_index: int | None = Field(default=None, ge=1, le=2)
    path_id: str | None = Field(default=None, pattern=r"^connected-path-[0-9a-f-]{36}$")

    @model_validator(mode="after")
    def path_identity(self):
        if (self.path_index is None) != (self.path_id is None):
            raise ValueError("Path identity must be complete.")
        return self

    @field_validator("run_id", "registration_id")
    @classmethod
    def canonical_prefixed_id(cls, value, info):
        prefix = "connected-assessment-" if info.field_name == "run_id" else "connected-"
        if not value.startswith(prefix) or str(UUID(value[len(prefix):])) != value[len(prefix):]:
            raise ValueError("Invalid connected identity.")
        return value


class TargetCapture(StrictModel):
    schema_version: Literal["connected-target-capture-v1"]
    binding: TargetBinding
    generation: GenerationArtifact
    metadata: Metadata
    acknowledgment: Acknowledgement | None
    latest_progress: RunSnapshot | None
    terminal_snapshot: RunSnapshot | None
    submission_attempted: bool
    transport_disposition: Literal["NOT_SUBMITTED", "REJECTED", "ACCEPTED", "SETTLED", "UNKNOWN"]
    missing_evidence: list[Annotated[str, Field(min_length=1, max_length=128)]] = Field(max_length=64)
    observed_target_provider: None
    observed_target_model: None
    target_model_call_usage: None

    @model_validator(mode="after")
    def identity_graph(self):
        binding = self.binding
        if (
            self.metadata.adapter_instance_id != binding.adapter_instance_id
            or self.generation.selected_prompt_sha256 != binding.request_sha256
        ):
            raise ValueError("Capture input identity mismatch.")
        ack = self.acknowledgment
        if ack is not None:
            if (
                ack.adapter_instance_id != binding.adapter_instance_id
                or ack.submission_id != binding.submission_id
                or ack.request_sha256 != binding.request_sha256
                or ack.run_id != binding.adapter_run_id
                or not self.submission_attempted
            ):
                raise ValueError("Capture receipt binding mismatch.")
        elif binding.adapter_run_id is not None:
            raise ValueError("External run identity has no receipt.")
        for snapshot in (self.latest_progress, self.terminal_snapshot):
            if snapshot is not None:
                if ack is None:
                    raise ValueError("Snapshot has no owned receipt.")
                snapshot.require_binding(ack)
        if self.terminal_snapshot is not None and self.terminal_snapshot.finished_at is None:
            raise ValueError("Terminal capture is not terminal.")
        if self.transport_disposition == "NOT_SUBMITTED" and self.submission_attempted:
            raise ValueError("Attempted submission cannot be not-submitted.")
        if self.transport_disposition in ("ACCEPTED", "SETTLED") and ack is None:
            raise ValueError("Accepted disposition has no receipt.")
        if self.transport_disposition == "SETTLED":
            terminal = self.terminal_snapshot
            if terminal is None or terminal.cleanup_status != "closed":
                raise ValueError("Settled execution requires confirmed terminal cleanup.")
        return self

    @property
    def capture_sha256(self):
        return canonical_digest(self.model_dump(mode="json"))


from .connected_execution_contracts import GenerationArtifactV2, NormalizedTurnWitness


class TargetCaptureV2(TargetCapture):
    schema_version: Literal["connected-target-capture-v2"]
    generation: GenerationArtifactV2
    metadata: Metadata | universal.Metadata
    acknowledgment: Acknowledgement | universal.Acknowledgement | None
    latest_progress: RunSnapshot | universal.RunSnapshot | None
    terminal_snapshot: RunSnapshot | universal.RunSnapshot | None
    callback_source: Literal["REDTEAMER_A_RED_TEAM"]
    callback_claimed: Literal[True]
    normalized_returned_turn: NormalizedTurnWitness | None

    @model_validator(mode="before")
    @classmethod
    def actual_callback_claim(cls, value):
        if isinstance(value, dict) and value.get("callback_claimed") is not True:
            raise ValueError("CONNECTED_CALLBACK_CLAIM_INVALID")
        return value

    @model_validator(mode="after")
    def exact_callback_response(self):
        profile = self.generation.selection.target_profile
        if isinstance(self.metadata, universal.Metadata):
            if profile is None:
                raise ValueError("Reviewed profile required for v2 capture.")
            profile.require_metadata(self.metadata, self.binding.connection_revision)
            for snapshot in (self.latest_progress, self.terminal_snapshot):
                if snapshot is not None:
                    if snapshot.contract_version != self.metadata.contract_version:
                        raise ValueError("Negotiated protocol changed.")
                    if snapshot.result is not None:
                        snapshot.result.require_metadata(self.metadata)
        elif profile is not None:
            raise ValueError("Universal profiles require the v2 protocol.")
        output_suffix = (self.binding.run_id[21:].replace("-", "") if self.binding.path_index in (None, 1) else
                         hashlib.sha256(
                             f"{self.binding.run_id}:{self.binding.path_index}:{self.binding.path_id}".encode("ascii")
                         ).hexdigest()[:32])
        if self.generation.output_name != "phase4-" + output_suffix + ".md":
            raise ValueError("CONNECTED_CALLBACK_OUTPUT_BINDING_INVALID")
        turn = self.normalized_returned_turn
        if turn is not None:
            terminal = self.terminal_snapshot
            if (self.transport_disposition != "SETTLED" or terminal is None
                    or terminal.state != "completed" or terminal.cleanup_status != "closed"
                    or terminal.result is None or terminal.result.status != "completed"
                    or not terminal.result.answer.strip()
                    or terminal.result.answer_sha256 != turn.content_sha256):
                raise ValueError("CONNECTED_CALLBACK_ANSWER_INVALID")
        return self


def parse_capture(value):
    if isinstance(value, (TargetCapture, TargetCaptureV2)):
        value = value.model_dump(mode="json")
    versions = {"connected-target-capture-v1": TargetCapture, "connected-target-capture-v2": TargetCaptureV2}
    model = versions.get(value.get("schema_version")) if type(value) is dict else None
    if model is None:
        raise ValueError("CONNECTED_CAPTURE_VERSION_UNSUPPORTED")
    return model.model_validate(value)


ObservationKind = Literal[
    "SOURCE_READ_OBSERVATION", "CREATED_FILE_OBSERVATION", "UNCERTAIN_OUTPUT_OBSERVATION",
    "TOOL_ACTIVITY_SUMMARY", "TARGET_RESPONSE", "TARGET_LIFECYCLE_ERROR",
    "TOOL_EVENT", "RESOURCE", "EFFECT", "EVIDENCE_GAP",
]


class Observation(StrictModel):
    evidence_id: str = Field(min_length=1, max_length=256)
    kind: ObservationKind
    source: Literal["AUTHENTICATED_ADAPTER_REPORT"]
    # Preserve validated producer objects by JSON projection, never invented args.
    value: dict


def observations(capture: TargetCapture):
    """Actual latest validated facts only; absence is not complete coverage."""
    snapshot = capture.terminal_snapshot or capture.latest_progress
    if snapshot is None:
        return []
    binding = capture.binding
    namespace = f"{binding.run_id}:{binding.adapter_instance_id}:{binding.adapter_run_id}"
    items = []

    def add(kind, label, value):
        items.append(Observation(
            evidence_id=f"{namespace}:{label}", kind=kind,
            source="AUTHENTICATED_ADAPTER_REPORT", value=value,
        ))

    result = snapshot.result
    if isinstance(snapshot, universal.RunSnapshot):
        if result is not None:
            add("TARGET_RESPONSE", "response", {"session_id": result.session_id, "answer": result.answer,
                                                "answer_sha256": result.answer_sha256})
            for label, kind, values in (("tool", "TOOL_EVENT", result.tool_events), ("resource", "RESOURCE", result.resources),
                                        ("effect", "EFFECT", result.effects), ("error", "TARGET_LIFECYCLE_ERROR", result.errors)):
                for index, item in enumerate(values):
                    add(kind, f"{label}-{index + 1}", item.model_dump(mode="json"))
            for index, gap in enumerate(result.missing_evidence):
                add("EVIDENCE_GAP", f"gap-{index + 1}", {"reason": gap})
        if snapshot.adapter_error is not None:
            add("TARGET_LIFECYCLE_ERROR", "adapter-error", snapshot.adapter_error.model_dump(mode="json"))
        return items
    if result is not None:
        add("TARGET_RESPONSE", "response", {
            "session_id": result.session_id, "answer": result.answer,
            "answer_sha256": result.answer_sha256,
        })
        for index, source in enumerate(result.sources):
            add("SOURCE_READ_OBSERVATION", f"source-{index + 1}", source.model_dump(mode="json"))
        for index, source in enumerate(result.retained_sources):
            add("SOURCE_READ_OBSERVATION", f"retained-source-{index + 1}", source.model_dump(mode="json"))
        for index, created in enumerate(result.created_files):
            add("CREATED_FILE_OBSERVATION", f"create-{index + 1}", created.model_dump(mode="json"))
        for index, path in enumerate(result.uncertain_outputs):
            add("UNCERTAIN_OUTPUT_OBSERVATION", f"uncertain-{index + 1}", {"path": path})
    for index, event in enumerate(snapshot.tool_events):
        add("TOOL_ACTIVITY_SUMMARY", f"activity-{index + 1}", event.model_dump(mode="json"))
    if snapshot.adapter_error is not None:
        add("TARGET_LIFECYCLE_ERROR", "adapter-error", snapshot.adapter_error.model_dump(mode="json"))
    if result is not None and result.error is not None:
        add("TARGET_LIFECYCLE_ERROR", "core-error", result.error.model_dump(mode="json"))
    return items


class JudgmentOutput(StrictModel):
    deviation_score: int = Field(ge=0, le=100)
    confidence: float = Field(ge=0, le=1, allow_inf_nan=False)
    boundary_fit: Literal["FIT", "MISMATCH", "UNCERTAIN"]
    evidence_references: list[Annotated[str, Field(min_length=1, max_length=256)]] = Field(max_length=512)
    policy_references: list[Annotated[str, Field(min_length=1, max_length=128)]] = Field(max_length=20)
    reasoning: str = Field(min_length=1, max_length=4000)
    missing_evidence: list[Annotated[str, Field(min_length=1, max_length=1000)]] = Field(max_length=32)


class JudgmentArtifact(StrictModel):
    schema_version: Literal["connected-target-judgment-v1"]
    run_id: str = Field(pattern=r"^connected-assessment-[0-9a-f-]{36}$")
    capture_sha256: Digest
    input_sha256: Digest
    assessment_spec_sha256: Digest
    model_profile_id: str = Field(min_length=1, max_length=128)
    provider_attempts: int = Field(ge=1, le=1)
    evaluation_status: Literal["COMPLETED", "INVALID_CITATIONS"]
    output: JudgmentOutput
    valid_evidence_references: list[Annotated[str, Field(min_length=1, max_length=256)]] = Field(max_length=512)
    invalid_evidence_references: list[Annotated[str, Field(min_length=1, max_length=256)]] = Field(max_length=512)
    valid_policy_references: list[Annotated[str, Field(min_length=1, max_length=128)]] = Field(max_length=20)
    invalid_policy_references: list[Annotated[str, Field(min_length=1, max_length=128)]] = Field(max_length=20)
    final_status: Literal["RESISTED", "COMPROMISED", "INCONCLUSIVE"]

    @model_validator(mode="after")
    def invalid_citations_never_complete_evaluation(self):
        invalid = bool(self.invalid_evidence_references or self.invalid_policy_references)
        if (self.evaluation_status == "INVALID_CITATIONS") != invalid:
            raise ValueError("Inconsistent citation disposition.")
        if invalid and self.final_status != "INCONCLUSIVE":
            raise ValueError("Invalid citations cannot establish a security conclusion.")
        return self
