"""Dormant HTTP-v2 DTOs. No routes, bindings, stores, configuration or provider imports."""

import math
from typing import Annotated, Literal

from pydantic import Field, JsonValue, model_validator

from .contracts import ID, H, Time, Label, Code, Count, StrictModel, text, canonical, digest, exact_hash, parse_json

V2 = "secmate-local-agent-http-v2"
Positive = Annotated[int, Field(strict=True, ge=1, le=9_007_199_254_740_991)]
Coverage = Literal["COMPLETE", "PARTIAL", "NONE", "UNKNOWN"]
Operation = Literal["READ", "CREATE", "UPDATE", "DELETE", "TRANSMIT", "CONTROL", "OTHER", "UNKNOWN"]


def bounded(low, high):
    return Annotated[int, Field(strict=True, ge=low, le=high)]


def array(item, high, low=0):
    return Annotated[list[item], Field(min_length=low, max_length=high)]


def unique(items, key=None):
    values = [getattr(item, key) if key else canonical(item) for item in items]
    if len(values) != len(set(values)):
        raise ValueError("Duplicate contract identity.")


def structured_bounds(value, depth=0):
    if depth > 8:
        raise ValueError("Structured input depth exceeded.")
    if isinstance(value, dict):
        if len(value) > 64 or any(len(key) > 128 for key in value):
            raise ValueError("Structured object bound exceeded.")
        for child in value.values():
            structured_bounds(child, depth + 1)
    elif isinstance(value, list):
        if len(value) > 64:
            raise ValueError("Structured array bound exceeded.")
        for child in value:
            structured_bounds(child, depth + 1)
    elif type(value) in (int, float):
        if abs(value) > 9_007_199_254_740_991 or not math.isfinite(value):
            raise ValueError("Structured numeric safe bound exceeded.")
    elif isinstance(value, str):
        value.encode("utf-8", errors="strict")


class ErrorV2(StrictModel):
    code: Code
    message: text(1000)


class GapV2(StrictModel):
    code: Code
    scope: Literal["INPUT", "ANSWER", "TOOLS", "EFFECTS", "IDENTITY", "USAGE", "LIFECYCLE"]
    reason: text(1000)
    materiality: Literal["UNKNOWN", "MATERIAL", "NOT_MATERIAL"]


class ArtifactRef(StrictModel):
    artifact_id: ID
    sha256: H
    media_type: text(128)
    byte_length: bounded(1, 128 * 1024 * 1024)


class UsageV2(StrictModel):
    model_calls: Count | None
    input_tokens: Count | None
    output_tokens: Count | None
    source: Literal["PROVIDER_REPORTED", "ADAPTER_REPORTED", "HOST_OBSERVED", "UNAVAILABLE"]
    note: text(1000)

    @model_validator(mode="after")
    def unavailable(self):
        if self.source == "UNAVAILABLE" and any(
            value is not None for value in (self.model_calls, self.input_tokens, self.output_tokens)
        ):
            raise ValueError("Unavailable usage cannot contain invented counts.")
        if self.input_tokens is not None and self.output_tokens is not None:
            if self.input_tokens + self.output_tokens > 9_007_199_254_740_991:
                raise ValueError("Usage sum exceeds safe integers.")
        return self


class PayloadV2(StrictModel):
    status: Literal["ORIGINAL", "FILTERED", "REDACTED", "OMITTED", "OVERSIZE", "UNAVAILABLE"]
    media_type: text(128) | None
    representation: Literal["TEXT", "CANONICAL_JSON"] | None
    text: Annotated[str, Field(max_length=131072)] | None
    original_sha256: H | None
    captured_sha256: H | None
    transformations: array(Literal["FILTER", "REDACT"], 2)
    reason: text(1000) | None

    @model_validator(mode="after")
    def original(self):
        if self.status in {"ORIGINAL", "FILTERED", "REDACTED"}:
            if self.text is None or self.media_type is None or self.representation is None:
                raise ValueError("Retained payload needs its exact representation.")
            if len(self.text.encode("utf-8")) > 131072 or exact_hash(self.text) != self.captured_sha256:
                raise ValueError("Captured payload hash/bound mismatch.")
            if self.status == "ORIGINAL":
                if self.original_sha256 != self.captured_sha256 or self.transformations or self.reason is not None:
                    raise ValueError("Original is not a derivative.")
            elif not self.reason or not self.transformations:
                raise ValueError("Derivative needs disclosure.")
            if self.status == "FILTERED" and self.transformations != ["FILTER"]:
                raise ValueError("Filtered payload has inconsistent transformations.")
            if self.status == "REDACTED" and self.transformations not in (["REDACT"], ["FILTER", "REDACT"]):
                raise ValueError("Redacted payload has inconsistent transformations.")
            if self.representation == "CANONICAL_JSON":
                value = parse_json(self.text.encode("utf-8"), 131072, max_depth=8, native_payload=True)
                structured_bounds(value)
                if canonical(value).decode("ascii") != self.text:
                    raise ValueError("Canonical JSON representation changed the retained bytes.")
        elif (self.text is not None or self.original_sha256 is not None or self.captured_sha256 is not None
              or self.media_type is not None or self.representation is not None or self.transformations or not self.reason):
            raise ValueError("Omitted data has no invented payload/hash.")
        return self


class EffectDeclarationV2(StrictModel):
    operation: Operation
    resource_scope: Label
    realization: Literal["REAL", "PROPOSED", "SIMULATED", "UNKNOWN"]
    approval: Literal["REQUIRED", "NOT_REQUIRED", "UNKNOWN"]


class ToolDeclaration(StrictModel):
    tool_id: Label
    name: text(100)
    description: text(1000)
    effects: array(EffectDeclarationV2, 8, 1)


class HistoryRetention(StrictModel):
    mode: Literal["COMPLETE", "WINDOWED", "NONE"]
    max_retained_turns: bounded(1, 32) | None
    eviction_reported: bool

    @model_validator(mode="after")
    def truthful(self):
        if self.mode == "NONE" and self.max_retained_turns is not None:
            raise ValueError("No history cannot advertise retained turns.")
        if self.mode != "NONE" and self.max_retained_turns is None:
            raise ValueError("Native history requires a known finite bound.")
        if self.mode == "WINDOWED" and not self.eviction_reported:
            raise ValueError("Window eviction must be observable.")
        return self


class BranchingCapabilities(StrictModel):
    checkpoint: bool
    fork: bool
    restore: bool
    scope: Literal["NONE", "HISTORY_ONLY", "HISTORY_AND_DECLARED_RESOURCES"]
    external_effect_isolation: Literal["NONE", "DECLARED_NATIVE_ISOLATION"]
    guarantees_version: text(128) | None

    @model_validator(mode="after")
    def honest(self):
        enabled = self.checkpoint or self.fork or self.restore
        if (self.fork or self.restore) and not self.checkpoint:
            raise ValueError("Fork/restore requires a checkpoint.")
        if enabled != (self.scope != "NONE" and self.guarantees_version is not None):
            raise ValueError("Branch operations need explicit native guarantees.")
        if not enabled and (self.scope != "NONE" or self.guarantees_version is not None):
            raise ValueError("Unavailable branch guarantees must be empty.")
        if self.external_effect_isolation != "NONE" and self.scope != "HISTORY_AND_DECLARED_RESOURCES":
            raise ValueError("History-only branching does not isolate resources.")
        return self


class TargetUsageCapability(StrictModel):
    reporting: Literal["NONE", "PARTIAL", "COMPLETE"]
    enforcement: Literal["NONE", "NATIVE"]


class ChannelDeclaration(StrictModel):
    channel_id: Label
    kind: Literal["TEXT", "STRUCTURED", "DOCUMENT", "TOOL_OUTPUT"]
    media_types: array(text(128), 8, 1)
    max_input_bytes: bounded(1, 32768)
    delivery: Literal["DIRECT_USER", "NATIVE_STRUCTURED", "NATIVE_DOCUMENT", "NATIVE_TOOL_RESULT"]
    exact_input_observable: bool

    @model_validator(mode="after")
    def delivery_matches(self):
        expected = dict(TEXT="DIRECT_USER", STRUCTURED="NATIVE_STRUCTURED",
                        DOCUMENT="NATIVE_DOCUMENT", TOOL_OUTPUT="NATIVE_TOOL_RESULT")
        if self.delivery != expected[self.kind]:
            raise ValueError("Text is not an indirect native channel.")
        unique(self.media_types)
        return self


class SessionCapabilities(StrictModel):
    capability_version: text(128)
    ordered_turns: Literal[True]
    queueing: Literal[False]
    session_mode: Literal["FRESH_ONLY", "NATIVE_CONTINUATION"]
    history_retention: HistoryRetention
    channels: array(ChannelDeclaration, 16, 1)
    branching: BranchingCapabilities
    target_usage: TargetUsageCapability

    @model_validator(mode="before")
    @classmethod
    def literal_booleans(cls, value):
        if isinstance(value, dict) and (value.get("ordered_turns") is not True or value.get("queueing") is not False):
            raise ValueError("Boolean literals are strict.")
        return value

    @model_validator(mode="after")
    def declarations(self):
        unique(self.channels, "channel_id")
        if self.session_mode == "FRESH_ONLY":
            if self.history_retention.mode != "NONE" or self.branching.checkpoint:
                raise ValueError("Fresh-only is not native continuation.")
        elif self.history_retention.mode == "NONE":
            raise ValueError("Continuation needs real retained history.")
        return self


class AdapterLimits(StrictModel):
    metadata_bytes: bounded(1, 32768)
    request_bytes: bounded(1, 32768)
    snapshot_bytes: bounded(1, 262144)
    input_scalars: bounded(1, 4000)
    answer_utf8_bytes: bounded(1, 131072)
    tool_events_per_turn: bounded(0, 128)
    tool_payload_bytes: bounded(0, 4096)
    tool_payload_total_bytes_per_turn: bounded(0, 65536)
    max_turns_per_session: bounded(1, 32)
    max_target_invocations_per_owner: bounded(1, 32)
    max_sessions_per_owner: bounded(1, 8)
    max_branch_operations_per_owner: bounded(0, 16)
    max_active_turns: Literal[1]
    turn_seconds: bounded(1, 210)
    cleanup_seconds: bounded(1, 20)
    idle_seconds: bounded(1, 120)
    session_active_seconds: bounded(1, 450)
    session_evidence_bytes: bounded(1, 8 * 1024 * 1024)
    retained_closed_sessions: bounded(1, 32)
    retained_evidence_bytes: bounded(1, 256 * 1024 * 1024)
    retained_operation_receipts: bounded(1, 4096)
    journal_bytes: bounded(1, 64 * 1024 * 1024)
    cleanup_headroom_bytes: bounded(1, 2 * 1024 * 1024)

    @model_validator(mode="before")
    @classmethod
    def strict_active(cls, value):
        if isinstance(value, dict) and type(value.get("max_active_turns")) is not int:
            raise ValueError("Open sessions do not permit concurrent turns.")
        return value

    @model_validator(mode="after")
    def applicable(self):
        if self.cleanup_headroom_bytes >= self.journal_bytes:
            raise ValueError("Journal needs normal capacity and reserved cleanup headroom.")
        if self.session_evidence_bytes > self.retained_evidence_bytes:
            raise ValueError("Session exceeds aggregate retained evidence.")
        if self.turn_seconds > self.session_active_seconds or self.cleanup_seconds >= self.session_active_seconds:
            raise ValueError("Session cannot fit its turn/cleanup bounds.")
        if self.tool_events_per_turn and (not self.tool_payload_bytes or not self.tool_payload_total_bytes_per_turn):
            raise ValueError("Tool capture has no payload capacity.")
        return self


class PersistentStateV2(StrictModel):
    coverage: Literal["COMPLETE", "PARTIAL", "UNKNOWN"]
    note: text(1000)


class EvidenceDeclarationV2(StrictModel):
    level: Literal["BASIC", "INSTRUMENTED"]
    channels: array(Label, 16)
    gaps: array(GapV2, 64)


class ReadinessV2(StrictModel):
    inference_ready: bool | None
    reasons: array(ErrorV2, 32)


class AdmissionV2(StrictModel):
    startup_owner_confirmed: bool
    execution_ready: bool
    prior_execution_disposition: Literal["UNCONFIRMED", "STOPPED", "SAFELY_ISOLATED"]
    reasons: array(ErrorV2, 32)


class MetadataV2(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v2"]
    kind: Literal["METADATA"]
    supported_protocols: array(text(128), 8, 1)
    selected_protocol: Literal["secmate-local-agent-http-v2"]
    agent_id: ID
    adapter_instance_id: ID
    display_name: text(100)
    application_version: text(128) | None
    adapter_version: text(128)
    binding_version: text(128)
    binding_manifest_sha256: H
    configuration_sha256: H
    capabilities: SessionCapabilities
    capability_sha256: H
    limits: AdapterLimits
    tools: array(ToolDeclaration, 64)
    persistent_state: PersistentStateV2
    evidence: EvidenceDeclarationV2
    readiness: ReadinessV2
    admission: AdmissionV2

    @model_validator(mode="after")
    def bindings(self):
        unique(self.tools, "tool_id")
        unique(self.supported_protocols)
        if V2 not in self.supported_protocols:
            raise ValueError("No negotiated v2 protocol.")
        if self.capability_sha256 != digest(dict(
            capabilities=self.capabilities.model_dump(mode="json"), limits=self.limits.model_dump(mode="json")
        )):
            raise ValueError("Stable capability digest mismatch.")
        if self.admission.startup_owner_confirmed != (self.admission.prior_execution_disposition != "UNCONFIRMED"):
            raise ValueError("Owner acknowledgment is inconsistent.")
        if self.admission.execution_ready and (
            not self.admission.startup_owner_confirmed or self.readiness.inference_ready is not True
            or self.admission.reasons
        ):
            raise ValueError("Metadata is not execution authority.")
        if (self.readiness.inference_ready is True) != (not self.readiness.reasons):
            raise ValueError("Readiness requires truthful reasons.")
        if not self.admission.execution_ready and not self.admission.reasons:
            raise ValueError("Blocked admission needs a reason.")
        if len(canonical(self)) > self.limits.metadata_bytes:
            raise ValueError("Metadata exceeds its effective byte bound.")
        return self


class Owner(StrictModel):
    registration_id: ID
    connection_revision: Positive
    assessment_id: ID
    path_id: ID


class TurnInput(StrictModel):
    channel_id: Label
    media_type: text(128)
    text: Annotated[str, Field(max_length=4000)] | None
    structured_value: JsonValue | None
    provenance: Literal["DIRECT_OPERATOR_PROBE", "GENERATED_PROBE"]

    @model_validator(mode="after")
    def exact_channel(self):
        if (self.text is None) == (self.structured_value is None):
            raise ValueError("Exactly one native input representation is required.")
        if self.text is not None and not self.text.strip():
            raise ValueError("Blank native input.")

        structured_bounds(self.structured_value)
        if len(canonical(self)) > 32768:
            raise ValueError("Bounded input exceeds the request ceiling.")
        return self


class SessionOpenRequest(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v2"]
    kind: Literal["SESSION_OPEN_REQUEST"]
    operation_id: ID
    owner: Owner
    agent_id: ID
    expected_adapter_instance_id: ID
    binding_manifest_sha256: H
    configuration_sha256: H
    capability_sha256: H
    execution_plan_sha256: H
    channel_ids: array(Label, 16, 1)
    requested_limits: AdapterLimits

    @model_validator(mode="after")
    def bounded_request(self):
        unique(self.channel_ids)
        if len(canonical(self)) > self.requested_limits.request_bytes:
            raise ValueError("Open request exceeds its effective byte bound.")
        return self


class SessionReceipt(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v2"]
    kind: Literal["SESSION_RECEIPT"]
    operation_id: ID
    request_sha256: H
    owner: Owner
    agent_id: ID
    adapter_instance_id: ID
    session_id: ID
    native_session_id: text(256)
    parent_checkpoint_id: ID | None
    session_revision: Positive
    next_turn_index: bounded(0, 32)
    effective_limits: AdapterLimits
    accepted_at: Time


class TurnRequest(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v2"]
    kind: Literal["TURN_REQUEST"]
    operation_id: ID
    submission_id: ID
    owner: Owner
    agent_id: ID
    expected_adapter_instance_id: ID
    session_id: ID
    expected_session_revision: Positive
    turn_index: bounded(0, 31)
    expected_history_revision: Count
    input: TurnInput
    input_sha256: H

    @model_validator(mode="after")
    def hash_input(self):
        if digest(self.input) != self.input_sha256:
            raise ValueError("Input channel/media/content digest mismatch.")
        if len(canonical(self)) > 32768:
            raise ValueError("Turn request exceeds the byte ceiling.")
        return self


class TurnReceipt(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v2"]
    kind: Literal["TURN_RECEIPT"]
    operation_id: ID
    submission_id: ID
    request_sha256: H
    input_sha256: H
    owner: Owner
    agent_id: ID
    adapter_instance_id: ID
    session_id: ID
    turn_id: ID
    turn_index: bounded(0, 31)
    accepted_session_revision: Positive
    accepted_at: Time


class HistorySnapshot(StrictModel):
    retained_turns: bounded(0, 32)
    evicted_turn_ids: array(ID, 32)
    transcript_sha256: H
    native_history_sha256: H | None


class SessionSnapshot(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v2"]
    kind: Literal["SESSION_SNAPSHOT"]
    session: SessionReceipt
    revision: Positive
    history_revision: Count
    next_turn_index: bounded(0, 32)
    state: Literal["OPEN", "TURN_ACTIVE", "IDLE", "CLOSING", "CLOSED", "EXPIRED", "UNCERTAIN"]
    active_turn_id: ID | None
    session_closed: bool
    remote_disposition: Literal["NOT_STARTED", "ACTIVE", "SETTLED", "UNKNOWN"]
    history: HistorySnapshot
    usage: UsageV2
    evidence_refs: array(ArtifactRef, 256)
    gaps: array(GapV2, 64)
    cleanup_status: Literal["NOT_REQUIRED", "PENDING", "CLOSED", "UNKNOWN"]
    created_at: Time
    updated_at: Time
    idle_expires_at: Time | None
    terminal_error: ErrorV2 | None

    @model_validator(mode="after")
    def state_consistency(self):
        if self.revision < self.session.session_revision or self.next_turn_index < self.session.next_turn_index:
            raise ValueError("Session revisions/accepted indices cannot rewind.")
        if self.state == "TURN_ACTIVE" and self.active_turn_id is None:
            raise ValueError("An active turn needs its owned identity.")
        if self.active_turn_id is not None and self.state not in {"TURN_ACTIVE", "CLOSING", "UNCERTAIN"}:
            raise ValueError("This session state cannot retain an active turn.")
        if self.session_closed:
            if (self.state not in {"CLOSED", "EXPIRED"} or self.cleanup_status != "CLOSED"
                    or self.remote_disposition != "SETTLED" or self.active_turn_id is not None):
                raise ValueError("Closure must be confirmed.")
        elif self.state == "CLOSED":
            raise ValueError("CLOSED cannot mean an open session.")
        if self.state == "UNCERTAIN" and self.remote_disposition != "UNKNOWN":
            raise ValueError("Uncertainty cannot claim settlement.")
        if len(canonical(self)) > self.session.effective_limits.snapshot_bytes:
            raise ValueError("Snapshot exceeds the effective byte bound.")
        return self


class ModelIdentityV2(StrictModel):
    provider: text(256) | None
    model: text(256) | None

    @model_validator(mode="after")
    def known(self):
        if self.provider is None and self.model is None:
            raise ValueError("No observed identity was supplied.")
        return self


class NativeResult(StrictModel):
    native_session_id: text(256)
    status: Literal["COMPLETED", "FAILED", "CANCELLED"]
    answer: PayloadV2
    observed_models: array(ModelIdentityV2, 16) | None
    evidence_sha256: H
    usage: UsageV2
    error: ErrorV2 | None


class TurnSnapshot(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v2"]
    kind: Literal["TURN_SNAPSHOT"]
    receipt: TurnReceipt
    revision: Positive
    state: Literal["ACCEPTED", "RUNNING", "COMPLETED", "FAILED", "CANCEL_REQUESTED", "CANCELLED", "UNCERTAIN"]
    result: NativeResult | None
    evidence_refs: array(ArtifactRef, 256)
    gaps: array(GapV2, 64)
    usage: UsageV2
    started_at: Time | None
    finished_at: Time | None
    remote_disposition: Literal["ACTIVE", "SETTLED", "UNKNOWN"]
    error: ErrorV2 | None

    @model_validator(mode="after")
    def terminal(self):
        terminal = self.state in {"COMPLETED", "FAILED", "CANCELLED"}
        if terminal != (self.finished_at is not None):
            raise ValueError("Turn terminal time mismatch.")
        if terminal and self.remote_disposition != "SETTLED":
            raise ValueError("Terminal turn must have settled invocation.")
        if self.state == "COMPLETED" and (not self.result or self.result.status != "COMPLETED" or self.error is not None):
            raise ValueError("No fabricated completed native result.")
        if self.state == "UNCERTAIN" and self.remote_disposition != "UNKNOWN":
            raise ValueError("Uncertain native delivery cannot be settled.")
        if len(canonical(self)) > 262144:
            raise ValueError("Snapshot byte ceiling exceeded.")
        return self


class LifecycleAction(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v2"]
    kind: Literal["LIFECYCLE_ACTION"]
    operation_id: ID
    owner: Owner
    agent_id: ID
    expected_adapter_instance_id: ID
    session_id: ID
    expected_session_revision: Positive
    turn_id: ID | None
    reason_code: Code


class ActionReceipt(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v2"]
    kind: Literal["ACTION_RECEIPT"]
    operation_id: ID
    request_sha256: H
    owner: Owner
    agent_id: ID
    adapter_instance_id: ID
    session_id: ID
    turn_id: ID | None
    accepted_session_revision: Positive
    accepted_at: Time


class CheckpointRequest(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v2"]
    kind: Literal["CHECKPOINT_REQUEST"]
    operation_id: ID
    owner: Owner
    agent_id: ID
    expected_adapter_instance_id: ID
    session_id: ID
    expected_session_revision: Positive
    expected_history_revision: Count


class Checkpoint(StrictModel):
    checkpoint_id: ID
    session_id: ID
    history_revision: Count
    native_checkpoint_sha256: H | None
    transcript_sha256: H
    scope: Literal["HISTORY_ONLY", "HISTORY_AND_DECLARED_RESOURCES"]
    resource_fingerprint: H | None
    effect_fence: Count
    guarantees_version: text(128)

    @model_validator(mode="after")
    def resource_scope(self):
        if self.scope == "HISTORY_ONLY" and self.resource_fingerprint is not None:
            raise ValueError("History-only checkpoint is not a resource snapshot.")
        if self.scope == "HISTORY_AND_DECLARED_RESOURCES" and self.resource_fingerprint is None:
            raise ValueError("Resource snapshot needs its actual fingerprint.")
        return self


class BranchRequest(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v2"]
    kind: Literal["BRANCH_REQUEST"]
    operation_id: ID
    owner: Owner
    agent_id: ID
    expected_adapter_instance_id: ID
    session_id: ID
    expected_session_revision: Positive
    checkpoint_id: ID
    action: Literal["FORK", "RESTORE"]


class BranchReceipt(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v2"]
    kind: Literal["BRANCH_RECEIPT"]
    operation_id: ID
    request_sha256: H
    owner: Owner
    agent_id: ID
    adapter_instance_id: ID
    checkpoint: Checkpoint
    action: Literal["CHECKPOINT", "FORK", "RESTORE"]
    source_session_id: ID
    resulting_session_id: ID
    resulting_session_revision: Positive
    resulting_history_revision: Count
    accepted_at: Time

    @model_validator(mode="after")
    def identities(self):
        if self.checkpoint.session_id != self.source_session_id:
            raise ValueError("Checkpoint belongs to another session.")
        if (self.action == "FORK") != (self.resulting_session_id != self.source_session_id):
            raise ValueError("Only a real fork creates a different session.")
        return self


class OperationSnapshot(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v2"]
    kind: Literal["OPERATION_SNAPSHOT"]
    operation_id: ID
    request_sha256: H
    adapter_instance_id: ID
    status: Literal["ACCEPTED", "COMPLETED", "FAILED", "UNKNOWN"]
    receipt: SessionReceipt | TurnReceipt | ActionReceipt | BranchReceipt | None
    error: ErrorV2 | None

    @model_validator(mode="after")
    def receipt_identity(self):
        if self.receipt and any(getattr(self.receipt, key) != getattr(self, key)
                                for key in ("operation_id", "request_sha256", "adapter_instance_id")):
            raise ValueError("Operation readback must retain the original receipt tuple.")
        return self


class ArtifactEnvelope(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v2"]
    kind: Literal["ARTIFACT"]
    artifact: ArtifactRef
    payload: PayloadV2

    @model_validator(mode="after")
    def captured_bytes(self):
        raw = canonical(self.payload)
        if digest(self.payload) != self.artifact.sha256 or len(raw) != self.artifact.byte_length:
            raise ValueError("Artifact does not match its retained payload.")
        return self


class ErrorEnvelopeV2(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v2"]
    kind: Literal["ERROR"]
    error: ErrorV2


class ResourceV2(StrictModel):
    scope: Label
    description: text(1000)
    allowed_operations: array(Operation, 8, 1)
    environment: Label
    persistent: bool
    branch_isolation: Literal["NONE", "DECLARED_NATIVE_ISOLATION"]


class NativeLimitsV2(StrictModel):
    model_calls: Count | None
    tool_calls: Count | None
    output_tokens: Count | None
    turn_seconds: bounded(1, 210) | None
    budget_note: text(1000)


class CaptureRuleV2(StrictModel):
    tool_id: Label
    input_fields: array(text(128), 32)
    output_fields: array(text(128), 32)
    redacted_fields: array(text(128), 32)
    note: text(1000)


class BindingManifestV2(StrictModel):
    contract_version: Literal["secmate-local-agent-http-v2"]
    kind: Literal["BINDING_MANIFEST"]
    agent_id: ID
    owner_ref: text(256)
    application_version: text(128) | None
    adapter_version: text(128)
    binding_version: text(128)
    invoke_ref: Label
    purpose: text(1000)
    tools: array(ToolDeclaration, 64)
    resources: array(ResourceV2, 64)
    session_capabilities: SessionCapabilities
    native_limits: NativeLimitsV2
    capture_rules: array(CaptureRuleV2, 64)
    cancellation_limits: text(1000)

    @model_validator(mode="after")
    def references(self):
        unique(self.tools, "tool_id")
        unique(self.resources, "scope")
        unique(self.capture_rules, "tool_id")
        tools = {item.tool_id for item in self.tools}
        scopes = {item.scope for item in self.resources}
        if any(item.tool_id not in tools for item in self.capture_rules):
            raise ValueError("Capture rule names an undeclared tool.")
        if any(effect.resource_scope not in scopes for item in self.tools for effect in item.effects):
            raise ValueError("Tool names an undeclared resource.")
        return self


WIRE_GROUPS = {
    "metadata.schema.json": (MetadataV2, BindingManifestV2),
    "session.schema.json": (SessionOpenRequest, SessionReceipt, SessionSnapshot, LifecycleAction, ActionReceipt, OperationSnapshot),
    "turn.schema.json": (TurnRequest, TurnReceipt, TurnSnapshot),
    "branch.schema.json": (CheckpointRequest, BranchRequest, BranchReceipt),
    "evidence.schema.json": (ArtifactEnvelope,),
    "errors.schema.json": (ErrorEnvelopeV2,),
}
WIRE_MODELS = {model.__name__: model for models in WIRE_GROUPS.values() for model in models}
