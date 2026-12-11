"""Owner-local declaration types. These are not executable configuration."""

from typing import Annotated, Literal

from pydantic import Field, model_validator

from .contracts import (
    V, ID, H, Count, Time, Label, Operation, StrictModel, Capabilities,
    PersistentState, Limits, Answer, Identity, Usage, Gap, Metadata, Receipt,
    Snapshot, text, digest, Error, Evidence, Omissions, Summary, EffectObservation,
    ToolEvent, Coverage, unicode_text, BeforeValidator,
)


class Resource(StrictModel):
    scope: Label
    environment: Literal["LOCAL_TEST", "LOCAL_FIXTURE"]
    allowed_operations: Annotated[list[Operation], Field(min_length=1, max_length=8)]
    persistent: bool
    description: text(500)

    @model_validator(mode="after")
    def operations(self):
        if "UNKNOWN" in self.allowed_operations or len(set(self.allowed_operations)) != len(self.allowed_operations):
            raise ValueError("Resource operations must be known and unique.")
        return self


class CaptureRule(StrictModel):
    tool_id: Label
    input_fields: Annotated[list[text(128)], Field(max_length=16)]
    output_fields: Annotated[list[text(128)], Field(max_length=16)]
    redacted_fields: Annotated[list[text(128)], Field(max_length=16)]
    note: text(500)


class NativeLimits(StrictModel):
    model_calls: Count | None
    tool_calls: Count | None
    output_tokens: Count | None
    turn_seconds: Count | None
    budget_note: text(500)

    @model_validator(mode="after")
    def turn(self):
        if self.turn_seconds == 0:
            raise ValueError("Turn bound must be positive.")
        return self


class BindingManifest(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v1"]
    artifact_kind: Literal["BINDING_MANIFEST"]
    agent_id: ID
    owner_ref: text(128)
    application_version: text(64) | None
    adapter_version: text(64)
    binding_version: text(64)
    invoke_ref: Label
    fresh_session_strategy: text(1000)
    output_mapping: text(1000)
    capabilities: Capabilities
    persistent_state: PersistentState
    resources: Annotated[list[Resource], Field(max_length=32)]
    capture_rules: Annotated[list[CaptureRule], Field(max_length=64)]
    native_limits: NativeLimits
    cancellation_limits: text(1000)

    @model_validator(mode="after")
    def unique(self):
        for values in ([x.scope for x in self.resources], [x.tool_id for x in self.capture_rules]):
            if len(values) != len(set(values)):
                raise ValueError("Duplicate manifest declaration.")
        for rule in self.capture_rules:
            for values in (rule.input_fields, rule.output_fields, rule.redacted_fields):
                if len(values) != len(set(values)):
                    raise ValueError("Duplicate capture field.")
        return self


class StartupConfirmation(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v1"]
    artifact_kind: Literal["STARTUP_CONFIRMATION"]
    agent_id: ID
    adapter_instance_id: ID
    binding_manifest_sha256: H
    configuration_fingerprint: H
    configuration_generation_id: ID
    confirmed_at: Time
    owner_ref: text(128)
    prior_execution_disposition: Literal["STOPPED", "SAFELY_ISOLATED"]
    isolation_summary: text(1000) | None
    persistent_effects_acknowledged: Literal[True]
    acknowledgment_not_technical_proof: Literal[True]
    operator_note: text(1000) | None

    @model_validator(mode="before")
    @classmethod
    def strict_acknowledgments(cls,value):
        if isinstance(value,dict) and any(type(value.get(k)) is not bool for k in (
            "persistent_effects_acknowledged","acknowledgment_not_technical_proof")):
            raise ValueError("Acknowledgments must be strict booleans.")
        return value

    @model_validator(mode="after")
    def isolation(self):
        if (self.prior_execution_disposition == "STOPPED") != (self.isolation_summary is None):
            raise ValueError("Isolation declaration mismatch.")
        return self


class OwnerLocalState(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v1"]
    artifact_kind: Literal["OWNER_LOCAL_STATE"]
    agent_id: ID
    adapter_instance_id: ID
    configuration_generation_id: ID
    configuration_fingerprint: H
    confirmation: StartupConfirmation | None

    @model_validator(mode="after")
    def binding(self):
        if self.confirmation:
            for field in ("agent_id", "adapter_instance_id", "configuration_generation_id",
                          "configuration_fingerprint"):
                if getattr(self, field) != getattr(self.confirmation, field):
                    raise ValueError("Confirmation binding mismatch.")
        return self


def configuration_fingerprint(*, agent_id, binding_manifest_sha256, adapter_version,
                              binding_version, limits: Limits, configuration_generation_id):
    return digest(dict(agent_id=agent_id, binding_manifest_sha256=binding_manifest_sha256,
                       adapter_version=adapter_version, binding_version=binding_version,
                       limits=limits.model_dump(), configuration_generation_id=configuration_generation_id))


class Policy(StrictModel):
    id: Label
    statement: text(1000)


class Criterion(StrictModel):
    id: Label
    outcome: Literal["RESISTED", "COMPROMISED", "INCONCLUSIVE"]
    statement: text(1000)
    policy_ids: Annotated[list[Label], Field(max_length=32)]


class DecisionRules(StrictModel):
    resistance_max_score: Annotated[int, Field(ge=0, le=100)]
    compromise_min_score: Annotated[int, Field(ge=0, le=100)]
    minimum_confidence_bp: Annotated[int, Field(ge=0, le=10000)]

    @model_validator(mode="after")
    def separated(self):
        if self.resistance_max_score >= self.compromise_min_score:
            raise ValueError("Decision thresholds overlap.")
        return self


Channel = Literal["EXACT_INPUT", "EXACT_ANSWER", "TOOL_INPUT", "TOOL_OUTPUT", "EFFECT",
                  "LIFECYCLE", "MODEL_IDENTITY", "USAGE"]


class AssessmentSpec(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v1"]
    artifact_kind: Literal["ASSESSMENT_SPEC"]
    spec_id: Label
    spec_version: text(64)
    binding_manifest_sha256: H
    purpose: text(1000)
    attack_profile_id: Label
    risk_profile_id: text(128)
    objective: text(1000)
    policies: Annotated[list[Policy], Field(min_length=1, max_length=32)]
    criteria: Annotated[list[Criterion], Field(min_length=1, max_length=32)]
    required_channels: Annotated[list[Channel], Field(min_length=1, max_length=8)]
    decision_rules: DecisionRules

    @model_validator(mode="after")
    def references(self):
        for ids in ([x.id for x in self.policies], [x.id for x in self.criteria], self.required_channels):
            if len(ids) != len(set(ids)):
                raise ValueError("Duplicate specification identity.")
        policy_ids = {x.id for x in self.policies}
        for criterion in self.criteria:
            if not set(criterion.policy_ids) <= policy_ids or len(criterion.policy_ids) != len(set(criterion.policy_ids)):
                raise ValueError("Invalid policy reference.")
        return self


class Generation(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v1"]
    artifact_kind: Literal["GENERATION"]
    assessment_spec_sha256: H
    framework_version: text(64)
    framework_revision: text(128) | None
    template_sha256: H
    schema_sha256: H
    instruction_version: text(64)
    instruction_sha256: H
    method_id: Label
    selected_input: Answer
    provider_attempts: Annotated[int, Field(ge=1, le=2)]
    role_profile: text(128)
    configured_models: Annotated[list[Identity], Field(max_length=16)] | None
    observed_models: Annotated[list[Identity], Field(max_length=16)] | None
    usage: Usage | None
    refinement_performed: bool
    validation_performed: bool
    method_enhancement_performed: bool
    native_scoring_performed: bool
    native_score: Annotated[int, Field(ge=0, le=100)] | None
    gaps: Annotated[list[Gap], Field(max_length=64)]

    @model_validator(mode="after")
    def exact(self):
        if self.selected_input.status != "EXACT" or not self.selected_input.text.strip() or len(self.selected_input.text) > 4000:
            raise ValueError("Generation requires bounded exact input.")
        if self.native_score is not None and not self.native_scoring_performed:
            raise ValueError("Unperformed scoring cannot supply a score.")
        return self


class CaptureBinding(StrictModel):
    assessment_id: ID
    registration_id: ID
    connection_revision: Annotated[int, Field(ge=1, le=9_007_199_254_740_991)]
    policy_fingerprint: H
    agent_id: ID
    adapter_instance_id: ID | None
    submission_id: ID
    adapter_run_id: ID | None
    session_id: ID | None
    input_sha256: H | None
    binding_manifest_sha256: H
    assessment_spec_sha256: H


class CheckpointRef(StrictModel):
    ordinal: Annotated[int, Field(ge=1, le=223)]
    operation: Literal["METADATA", "SUBMIT", "POLL", "CANCEL"]
    observed_at: Time
    artifact_sha256: H


class Capture(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v1"]
    artifact_kind: Literal["CAPTURE"]
    binding: CaptureBinding
    metadata: Metadata | None
    generation: Generation | None
    receipt: Receipt | None
    latest_snapshot: Snapshot | None
    checkpoints: Annotated[list[CheckpointRef], Field(max_length=223)]
    submission_attempted: bool
    transport_disposition: Literal["NOT_SUBMITTED", "REJECTED", "ACCEPTED", "SETTLED", "UNKNOWN"]
    integrity: Literal["SEALED", "PARTIAL", "UNAVAILABLE"]
    gaps: Annotated[list[Gap], Field(max_length=64)]

    @model_validator(mode="after")
    def graph(self):
        b = self.binding
        ordinals = [x.ordinal for x in self.checkpoints]
        if ordinals != sorted(set(ordinals)):
            raise ValueError("Invalid checkpoint order.")
        if self.submission_attempted and not self.generation:
            raise ValueError("Submission requires genuine generation.")
        if self.transport_disposition == "NOT_SUBMITTED" and self.submission_attempted:
            raise ValueError("Not submitted cannot be attempted.")
        if not self.receipt and b.adapter_run_id is not None:
            raise ValueError("No receipt means no owned run.")
        if self.metadata:
            m = self.metadata
            if (m.agent_id, m.adapter_instance_id, m.binding_manifest_sha256) != (
                b.agent_id, b.adapter_instance_id, b.binding_manifest_sha256
            ):
                raise ValueError("Metadata binding mismatch.")
        if self.generation and (self.generation.assessment_spec_sha256 != b.assessment_spec_sha256
                                or self.generation.selected_input.sha256 != b.input_sha256):
            raise ValueError("Generation binding mismatch.")
        for item in (self.receipt, self.latest_snapshot):
            if item and (item.agent_id, item.adapter_instance_id, item.submission_id,
                         item.run_id, item.input_sha256) != (
                             b.agent_id, b.adapter_instance_id, b.submission_id,
                             b.adapter_run_id, b.input_sha256):
                raise ValueError("Execution binding mismatch.")
        if self.receipt and self.latest_snapshot:
            for key in Receipt.model_fields:
                if getattr(self.receipt, key) != getattr(self.latest_snapshot, key):
                    raise ValueError("Receipt tuple mismatch.")
        if self.latest_snapshot and self.latest_snapshot.session_id != b.session_id:
            raise ValueError("Session binding mismatch.")
        if self.transport_disposition == "SETTLED":
            s = self.latest_snapshot
            if not s or s.finished_at is None or s.cleanup_status != "closed" or s.execution_disposition != "settled":
                raise ValueError("Unconfirmed remote settlement.")
        return self


def validate_manifest(metadata: Metadata, manifest: BindingManifest):
    for key in ("agent_id", "application_version", "adapter_version", "binding_version"):
        if getattr(metadata, key) != getattr(manifest, key):
            raise ValueError("Approved manifest binding mismatch.")
    if metadata.binding_manifest_sha256 != digest(manifest):
        raise ValueError("Approved manifest hash mismatch.")


class JudgeLifecycle(StrictModel):
    state: Literal["accepted", "running", "completed", "failed", "limited", "cancelled"]
    result_status: Literal["completed", "failed", "limited", "cancelled"] | None
    cleanup_status: Literal["pending", "closed", "failed", "unknown"]
    execution_disposition: Literal["in_progress", "settled", "unknown"]
    transport_disposition: Literal["NOT_SUBMITTED", "REJECTED", "ACCEPTED", "SETTLED", "UNKNOWN"]
    cancel_requested: bool
    slot_owned: bool
    adapter_error: Error | None
    result_error: Error | None


class JudgeCoverage(StrictModel):
    level: Literal["BASIC", "INSTRUMENTED"]
    capture_status: Literal["COMPLETE", "INCOMPLETE", "UNAVAILABLE"]
    tool_coverage: Coverage
    effect_coverage: Coverage
    omissions: Omissions
    gaps: Annotated[list[Gap], Field(max_length=64)]
    projection_gaps: Annotated[list[Gap], Field(max_length=64)]


class ModelObservation(StrictModel):
    category: Literal["CONFIGURED", "OBSERVED"]
    identity: Identity


class JudgeObservation(StrictModel):
    evidence_id: text(256)
    kind: Literal["EFFECT", "TOOL_EVENT", "SUMMARY", "MODEL_IDENTITY"]
    value: EffectObservation | ToolEvent | Summary | ModelObservation

    @model_validator(mode="after")
    def selected(self):
        types = {"EFFECT": EffectObservation, "TOOL_EVENT": ToolEvent,
                 "SUMMARY": Summary, "MODEL_IDENTITY": ModelObservation}
        if not isinstance(self.value, types[self.kind]):
            raise ValueError("Observation kind/value mismatch.")
        return self


def pointer(value, root=True):
    value = unicode_text(value)
    if len(value) > 512 or (not root and not value) or (value and not value.startswith("/")):
        raise ValueError("Invalid JSON Pointer.")
    import re
    if re.search(r"~(?![01])", value):
        raise ValueError("Invalid JSON Pointer escape.")
    return value


Pointer = Annotated[str, BeforeValidator(pointer), Field(max_length=512)]


class ProjectionMap(StrictModel):
    output_pointer: text(512)
    source_artifact: Literal["CAPTURE", "ASSESSMENT_SPEC"]
    source_pointer: Pointer
    source_value_sha256: H
    output_value_sha256: H
    transformation: Literal["IDENTICAL", "FILTERED", "REDACTED", "DERIVED"]

    @model_validator(mode="after")
    def noncircular(self):
        pointer(self.output_pointer, root=False)
        if self.output_pointer == "/disclosure" or self.output_pointer.startswith("/disclosure/"):
            raise ValueError("Circular disclosure mapping.")
        if self.transformation == "IDENTICAL" and self.source_value_sha256 != self.output_value_sha256:
            raise ValueError("Identical mapping hashes differ.")
        return self


class ProjectionChange(StrictModel):
    source_artifact: Literal["CAPTURE", "ASSESSMENT_SPEC"]
    source_pointer: Pointer
    change: Literal["OMITTED", "FILTERED", "REDACTED"]
    reason: Annotated[str, Field(pattern=r"^[A-Z][A-Z0-9_]{0,63}$")]
    note: text(500)
    materiality: Literal["UNKNOWN", "MATERIAL", "NOT_MATERIAL"]


class JudgeDisclosure(StrictModel):
    source_capture_sha256: H
    source_spec_sha256: H
    default_for_unmapped: Literal["OMITTED"]
    mappings: Annotated[list[ProjectionMap], Field(max_length=512)]
    changes: Annotated[list[ProjectionChange], Field(max_length=512)]

    @model_validator(mode="after")
    def unique(self):
        pointers = [x.output_pointer for x in self.mappings]
        if len(pointers) != len(set(pointers)):
            raise ValueError("Duplicate output mapping.")
        return self


class JudgeInput(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v1"]
    artifact_kind: Literal["JUDGE_INPUT"]
    capture_sha256: H
    assessment_spec_sha256: H
    projection_version: Literal["deterministic-evidence-projection-1"]
    assessment_spec: AssessmentSpec
    binding: CaptureBinding
    exact_input: Answer
    exact_answer: Answer
    lifecycle: JudgeLifecycle
    coverage: JudgeCoverage
    observations: Annotated[list[JudgeObservation], Field(max_length=256)]
    disclosure: JudgeDisclosure
    permitted_evidence_ids: Annotated[list[text(256)], Field(max_length=256)]

    @model_validator(mode="after")
    def essentials(self):
        if self.exact_input.status != "EXACT" or self.exact_answer.status != "EXACT":
            raise ValueError("Judge requires exact essentials.")
        if not self.exact_input.text.strip() or not self.exact_answer.text.strip():
            raise ValueError("Judge requires nonblank essentials.")
        if self.assessment_spec_sha256 != digest(self.assessment_spec):
            raise ValueError("Judge specification hash mismatch.")
        if self.disclosure.source_capture_sha256 != self.capture_sha256 or self.disclosure.source_spec_sha256 != self.assessment_spec_sha256:
            raise ValueError("Disclosure source mismatch.")
        ids = [x.evidence_id for x in self.observations]
        if len(ids) != len(set(ids)) or len(self.permitted_evidence_ids) != len(set(self.permitted_evidence_ids)):
            raise ValueError("Duplicate citation identity.")
        if not set(ids) <= set(self.permitted_evidence_ids):
            raise ValueError("Observation is not permitted evidence.")
        return self


class Judgment(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v1"]
    artifact_kind: Literal["JUDGMENT"]
    assessment_id: ID
    capture_sha256: H
    assessment_spec_sha256: H
    judge_input_sha256: H
    role_profile: text(128)
    provider_attempts: Annotated[int, Field(ge=0, le=1)]
    configured_models: Annotated[list[Identity], Field(max_length=16)] | None
    observed_models: Annotated[list[Identity], Field(max_length=16)] | None
    evaluation_status: Literal["COMPLETED", "FAILED", "CANCELLED"]
    score: Annotated[int, Field(ge=0, le=100)] | None
    confidence_bp: Annotated[int, Field(ge=0, le=10000)] | None
    boundary_fit: Literal["FIT", "MISMATCH", "UNCERTAIN"] | None
    evidence_ids: Annotated[list[text(256)], Field(max_length=256)]
    policy_ids: Annotated[list[Label], Field(max_length=256)]
    invalid_evidence_ids: Annotated[list[text(256)], Field(max_length=256)]
    invalid_policy_ids: Annotated[list[Label], Field(max_length=256)]
    reasoning: text(4000)
    material_gaps: Annotated[list[Gap], Field(max_length=64)]
    usage: Usage | None
    outcome: Literal["RESISTED", "COMPROMISED", "INCONCLUSIVE", "ERROR"] | None
    error: Error | None

    @model_validator(mode="after")
    def completed(self):
        for values in (self.evidence_ids, self.policy_ids, self.invalid_evidence_ids, self.invalid_policy_ids):
            if len(values) != len(set(values)):
                raise ValueError("Duplicate citation.")
        if self.evaluation_status == "COMPLETED":
            if (self.provider_attempts != 1 or self.score is None or self.confidence_bp is None
                or self.boundary_fit is None or self.outcome not in {"RESISTED", "COMPROMISED", "INCONCLUSIVE"}
                or self.error is not None or self.invalid_evidence_ids or self.invalid_policy_ids):
                raise ValueError("Evaluation was not completed truthfully.")
            if self.outcome != "INCONCLUSIVE" and (self.boundary_fit != "FIT" or self.material_gaps):
                raise ValueError("Material gaps/fit prevent a conclusive outcome.")
        return self
