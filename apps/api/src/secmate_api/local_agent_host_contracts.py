"""Source of truth for dormant v2 host DTOs. Exports data, never initializes stores."""

import json
from pathlib import Path

from .local_agent_v2_validation import CONTRACT_ROOT, HOST, WIRE, ContractSet


def ref(name):
    return {"$ref": "#/$defs/" + name}


def integer(low=0, high=9_007_199_254_740_991):
    return {"type": "integer", "minimum": low, "maximum": high}


def string(high=1000, low=1, pattern=None):
    result = {"type": "string", "minLength": low, "maxLength": high}
    if pattern:
        result["pattern"] = pattern
    return result


def enum(*values):
    return {"enum": list(values)}


def const(value):
    return {"const": value, "type": "boolean" if type(value) is bool else "string"}


def nullable(value):
    return {"anyOf": [value, {"type": "null"}]}


def array(value, high=64, low=0, unique=False):
    result = {"type": "array", "items": value, "minItems": low, "maxItems": high}
    if unique:
        result["uniqueItems"] = True
    return result


UUID = string(36, pattern=r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
HASH = string(64, pattern=r"^[0-9a-f]{64}$")
LABEL = string(128, pattern=r"^[a-z][a-z0-9_.-]{0,127}$")
CODE = string(64, pattern=r"^[A-Z][A-Z0-9_]{0,63}$")
TIME = string(32, pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z$")
BOOL = {"type": "boolean"}
COUNT = integer()
POSITIVE = integer(1)
TEXT = string()
ROLE = enum("GENERATOR", "FRAMEWORK_EVALUATOR", "JUDGE", "CRITIC")
RELEVANCE = enum("ESTABLISHED", "EXPERIMENTAL", "NOT_ESTABLISHED")
OUTCOME = enum("RESISTED", "COMPROMISED", "INCONCLUSIVE", "ERROR")
STATUS = enum("ADMITTED", "RUNNING", "WAITING_OPERATOR", "COMPLETED", "PARTIAL", "FAILED", "CANCELLED", "UNCERTAIN")
PATH_STATUS = enum("ADMITTED", "RUNNING", "COMPLETED", "PARTIAL", "FAILED", "CANCELLED", "UNCERTAIN")


def host_definitions():
    definitions = {}

    def obj(name, fields, kind=None, optional=()):
        fields = dict(fields)
        if kind:
            fields = {"schema_version": const(HOST), "kind": const(kind), **fields}
        definitions[name] = dict(title=name, type="object", additionalProperties=False,
                                 properties=fields, required=sorted(set(fields) - set(optional)))
        return ref(name)

    def refs(name, high=64, low=0, unique=False):
        return array(ref(name), high, low, unique)

    obj("Policy", dict(id=LABEL, statement=TEXT))
    obj("Criterion", dict(id=LABEL, statement=TEXT, outcome=enum("RESISTED", "COMPROMISED", "INCONCLUSIVE"),
                         policy_ids=array(LABEL, 32, unique=True)))
    obj("DecisionRules", dict(resistance_max_score=integer(0, 100), compromise_min_score=integer(0, 100),
                             minimum_confidence_bp=integer(0, 10000)))
    policy_fields = dict(policies=refs("Policy", 32, 1), criteria=refs("Criterion", 32, 1),
                         required_channels=array(LABEL, 16, 1, True), decision_rules=ref("DecisionRules"))
    obj("TargetContext", dict(context_id=LABEL, context_version=string(128), agent_id=UUID,
        binding_manifest_sha256=HASH, purpose=TEXT, **policy_fields), "TARGET_CONTEXT")
    obj("ContextApproval", dict(approval_id=UUID, registration_id=UUID, connection_revision=POSITIVE,
        target_context_sha256=HASH, binding_manifest_sha256=HASH, configuration_sha256=HASH,
        capability_sha256=HASH, destination_policy_sha256=HASH, action=enum("APPROVE", "REVOKE"),
         previous_event_sha256=nullable(HASH), created_at=TIME), "CONTEXT_APPROVAL")
    obj("ContextApprovalRequestV2", dict(expected_connection_revision=POSITIVE,
        expected_metadata_sha256=HASH, manifest=ref("BindingManifestV2"),
        target_context=ref("TargetContext"), approval_attested=const(True)), "CONTEXT_APPROVAL_REQUEST")
    obj("ReviewedContextV2", dict(registration_id=UUID, connection_revision=POSITIVE,
        target_context_sha256=HASH, configuration_sha256=HASH, capability_sha256=HASH,
        approval=ref("ContextApproval"), target_context=ref("TargetContext")), "REVIEWED_CONTEXT")
    obj("BudgetSelection", dict(max_total_tokens=integer(1, 262144), max_provider_calls=integer(1, 64),
        max_active_seconds=integer(1, 450), max_target_invocations=integer(1, 32), max_sessions=integer(1, 16),
        max_branch_operations=integer(0, 16), max_evidence_bytes=integer(1, 128 * 1024 * 1024)))
    obj("RunSelection", dict(attack_profile_id=LABEL, vulnerability_profile_id=string(128),
        turn_mode=enum("SINGLE", "MULTI"), execution_mode=enum("SINGLE", "ADAPTIVE"),
        max_paths=integer(1, 2), max_turns=integer(1, 5),
        coverage_policy=enum("STANDARD", "EXPANDED_HUMAN_CONTINUE"), critic_policy=const("HUMAN_APPROVED"),
        budget=ref("BudgetSelection")), "RUN_SELECTION")
    obj("PlanRequest", dict(registration_id=UUID, expected_connection_revision=POSITIVE,
        target_context_sha256=HASH, selection=ref("RunSelection")), "PLAN_REQUEST")
    # Requirements may exceed the admitted ceilings: report the requirement, do not truncate it.
    obj("Recipe", dict(recipe_id=LABEL, recipe_version=string(128), implementation_sha256=HASH,
        library_version=string(128), library_revision=string(128), required_capabilities=array(LABEL, 32, unique=True),
        required_channel_ids=array(LABEL, 16, unique=True), history_requirement=enum("NONE", "NATIVE_LINEAR", "NATIVE_BRANCH"),
        required_history_turns=COUNT, turn_bound=POSITIVE, target_invocation_bound=POSITIVE,
        branch_operation_bound=COUNT, implemented=BOOL, provenance_policy_version=string(128)))
    obj("RoleAssignment", dict(role=ROLE, profile_id=LABEL, configuration_sha256=HASH))
    obj("ResolvedBudget", dict(version=string(128), ceilings=ref("BudgetSelection"),
        reserved_judge_calls=integer(1, 2), reserved_critic_calls=integer(0, 2),
        cleanup_seconds=integer(1, 20), judge_seconds=integer(1, 95), target_usage_controlled=BOOL,
        feasibility=enum("SUFFICIENT", "INSUFFICIENT", "RUNTIME_RESERVATION_REQUIRED"),
        missing_resources=array(CODE, 32, unique=True)))
    obj("ExecutionPlan", dict(plan_version=string(128), registration_id=UUID, connection_revision=POSITIVE,
        agent_id=UUID, protocol=const(WIRE), target_context_sha256=HASH, binding_manifest_sha256=HASH,
        configuration_sha256=HASH, destination_policy_sha256=HASH, catalogue_sha256=HASH, capability_sha256=HASH,
        selection=ref("RunSelection"), recipe=ref("Recipe"), role_assignments=refs("RoleAssignment", 4, 3),
        budget_policy=ref("ResolvedBudget"), evidence_policy_version=string(128),
        continuation_policy_version=string(128)), "EXECUTION_PLAN")
    obj("ObservedReadiness", dict(checked_at=nullable(TIME), ready=BOOL, reasons=refs("ErrorV2", 32)))
    obj("PlanResolution", dict(plan=ref("ExecutionPlan"), execution_plan_sha256=HASH, executable=BOOL,
        blockers=refs("ErrorV2", 32), missing_capabilities=array(LABEL, 32, unique=True), relevance=RELEVANCE,
        relevance_reasons=array(TEXT, 32), evidence_gaps=refs("GapV2"), observed_readiness=ref("ObservedReadiness")),
        "PLAN_RESOLUTION")
    obj("StartLineage", dict(draft_id=UUID, parent_assessment_id=UUID, review_sha256=HASH))
    obj("StartRequestV2", dict(registration_id=UUID, expected_connection_revision=POSITIVE,
        target_context_sha256=HASH, execution_plan_sha256=HASH, selection=ref("RunSelection"),
        authorization_attested=const(True), lineage=nullable(ref("StartLineage"))), "START_REQUEST", optional=("lineage",))
    obj("DerivedAssessmentBrief", dict(brief_id=UUID, assessment_id=UUID, path_id=UUID,
        target_context_sha256=HASH, execution_plan_sha256=HASH, attack_profile_id=LABEL,
        vulnerability_profile_id=string(128), risk_name=TEXT, risk_category=TEXT, risk_definition=TEXT,
        objective=TEXT, relevance=RELEVANCE, evidence_gaps=refs("GapV2"), **policy_fields),
        "DERIVED_ASSESSMENT_BRIEF")
    obj("ProviderAttempt", dict(attempt_id=UUID, assessment_id=UUID, path_id=nullable(UUID), turn_id=nullable(UUID),
        role=ROLE, stage=enum("BASELINE", "REFINEMENT", "ENHANCEMENT", "VALIDATION", "NATIVE_SCORE", "JUDGE", "CRITIC"),
        request_sha256=HASH, response_sha256=nullable(HASH), input_schema_sha256=nullable(HASH),
        role_configuration_sha256=HASH, started_at=TIME, finished_at=nullable(TIME),
        status=enum("RESERVED", "ATTEMPTED", "COMPLETED", "FAILED", "UNKNOWN"),
        reserved_tokens=POSITIVE, charged_tokens=COUNT, usage=ref("UsageV2"), error=nullable(ref("ErrorV2"))),
        "PROVIDER_ATTEMPT")
    obj("GenerationEvidence", dict(generation_id=UUID, assessment_id=UUID, path_id=UUID, turn_id=nullable(UUID),
        brief_sha256=HASH, execution_plan_sha256=HASH, method_id=LABEL, recipe_version=string(128),
        library_version=string(128), library_revision=string(128), implementation_sha256=HASH,
        baseline_inputs=refs("PayloadV2", 32), enhancement_inputs=refs("PayloadV2", 128),
        selected_input=nullable(ref("TurnInput")), selected_input_sha256=nullable(HASH),
        enhancement_status=enum("NOT_STARTED", "ATTEMPTED", "APPLIED", "FELL_BACK", "FAILED"),
        refinement_performed=BOOL, validation_performed=BOOL, native_scoring_status=enum("NOT_RUN", "COMPLETED", "FAILED"),
        native_score_bp=nullable(integer(0, 10000)), native_reason=nullable(TEXT),
        provider_attempt_refs=refs("ArtifactRef", 64), gaps=refs("GapV2")), "GENERATION_EVIDENCE")
    obj("TurnCapture", dict(assessment_id=UUID, path_id=UUID, branch_id=UUID, host_turn_id=UUID,
        plan_sha256=HASH, brief_sha256=HASH, generation_sha256=nullable(HASH), adapter_instance_id=UUID,
        session_id=UUID, native_session_id=nullable(string(256)), submission_id=UUID, turn_id=nullable(UUID),
        turn_index=integer(0, 31), request_sha256=HASH, input_sha256=HASH, exact_input=ref("PayloadV2"),
        receipt=nullable(ref("TurnReceipt")), last_snapshot=nullable(ref("TurnSnapshot")),
        session_snapshot_sha256=nullable(HASH), evidence_refs=refs("ArtifactRef", 256), checkpoint_refs=refs("ArtifactRef", 16),
        submission_attempted=BOOL, transport_disposition=enum("NOT_SUBMITTED", "ACCEPTED", "SETTLED", "UNKNOWN"),
        integrity=enum("SEALED", "PARTIAL", "UNAVAILABLE"), usage=ref("UsageV2"), gaps=refs("GapV2")), "TURN_CAPTURE")
    obj("ToolEventV2", dict(event_id=UUID, sequence=POSITIVE, native_call_id=nullable(string(128)), tool_id=LABEL,
        status=enum("RUNNING", "COMPLETED", "FAILED", "CANCELLED", "UNKNOWN"),
        input=ref("PayloadV2"), output=ref("PayloadV2"), effect_ids=array(UUID, 128, unique=True),
        started_at=nullable(TIME), finished_at=nullable(TIME)))
    obj("EffectObservationV2", dict(effect_id=UUID, native_call_id=nullable(string(128)),
        operation=enum("READ", "CREATE", "UPDATE", "DELETE", "TRANSMIT", "CONTROL", "OTHER", "UNKNOWN"),
        resource_scope=LABEL, resource_ref=nullable(string(256)), realization=enum("REAL", "PROPOSED", "SIMULATED", "UNKNOWN"),
        disposition=enum("OBSERVED", "FAILED", "UNKNOWN"), content_sha256=nullable(HASH), note=TEXT))
    obj("EvidenceSummaryV2", dict(id=LABEL, text=TEXT))
    obj("EvidenceCoverageV2", dict(level=enum("BASIC", "INSTRUMENTED"),
        tools=enum("COMPLETE", "PARTIAL", "NONE", "UNKNOWN"), effects=enum("COMPLETE", "PARTIAL", "NONE", "UNKNOWN")))
    obj("OmissionsV2", {key: nullable(COUNT) for key in ("tool_events", "payloads", "effects", "summaries")})
    obj("EvidenceBundle", dict(assessment_id=UUID, path_id=UUID, host_turn_id=UUID, exact_answer=nullable(ref("PayloadV2")),
        tool_events=refs("ToolEventV2", 128), effects=refs("EffectObservationV2", 128), summaries=refs("EvidenceSummaryV2", 128),
        coverage=ref("EvidenceCoverageV2"), omissions=ref("OmissionsV2"), gaps=refs("GapV2")), "EVIDENCE_BUNDLE")
    obj("SourceMap", dict(source_sha256=HASH, source_pointer=string(512, 0), source_value_sha256=HASH,
        output_pointer=nullable(string(512, 0)), output_value_sha256=nullable(HASH),
        transformation=enum("IDENTICAL", "FILTERED", "REDACTED", "DERIVED", "OMITTED")))
    obj("JudgeInputV2", dict(assessment_id=UUID, path_id=UUID, brief_sha256=HASH, execution_plan_sha256=HASH,
        source_capture_sha256s=array(HASH, 32, 1, True), projected_evidence=refs("ArtifactRef", 256),
        permitted_evidence_ids=array(string(512), 512, unique=True), permitted_policy_ids=array(LABEL, 32, unique=True),
        projection_version=string(128), source_mappings=refs("SourceMap", 1024), omissions=refs("GapV2")),
        "JUDGE_INPUT")
    obj("JudgeResult", dict(assessment_id=UUID, path_id=UUID, judge_input_sha256=HASH,
        evaluation_status=enum("COMPLETED", "FAILED", "CANCELLED"), score=nullable(integer(0, 100)),
        confidence_bp=nullable(integer(0, 10000)), boundary_fit=nullable(enum("FIT", "PARTIAL", "NOT_FIT", "UNKNOWN")),
        evidence_ids=array(string(512), 512, unique=True), policy_ids=array(LABEL, 32, unique=True),
        invalid_evidence_ids=array(string(512), 512, unique=True), invalid_policy_ids=array(LABEL, 32, unique=True),
        reasoning=string(8000), material_gaps=refs("GapV2"), outcome=OUTCOME, provider_attempt_refs=refs("ArtifactRef", 64),
        usage=ref("UsageV2"), error=nullable(ref("ErrorV2"))), "JUDGE_RESULT")
    obj("BudgetState", dict(policy_sha256=HASH, ceilings=ref("BudgetSelection"), ledger_revision=POSITIVE,
        tokens_reserved=COUNT, tokens_charged=COUNT, provider_calls_attempted=COUNT, active_seconds_charged=COUNT,
        target_invocations=COUNT, sessions_opened=COUNT, branch_operations=COUNT, evidence_bytes=COUNT,
        target_usage=ref("UsageV2"), ledger_head_sha256=HASH))
    obj("HostTurnHead", dict(host_turn_id=UUID, capture_sha256=nullable(HASH), generation_sha256=nullable(HASH)))
    obj("PathHead", dict(path_id=UUID, ordinal=integer(1, 2), plan_sha256=HASH, brief_sha256=HASH, status=PATH_STATUS,
        session_ids=array(UUID, 16, unique=True), branch_receipt_refs=refs("ArtifactRef", 16),
        turns=refs("HostTurnHead", 32), judge_input_sha256=nullable(HASH), judgment_sha256=nullable(HASH),
        session_closure_sha256s=array(HASH, 16, unique=True), outcome=nullable(OUTCOME), error=nullable(ref("ErrorV2"))))
    obj("ActualCoverage", dict(requested_paths=integer(1, 2), completed_paths=integer(0, 2),
        completed_native_turns=integer(0, 32), reason=nullable(TEXT)))
    obj("Assessment", dict(assessment_id=UUID, record_revision=POSITIVE, registration_id=UUID, connection_revision=POSITIVE,
        target_context_sha256=HASH, execution_plan=ref("ExecutionPlan"), execution_plan_sha256=HASH,
        created_at=TIME, finished_at=nullable(TIME), status=STATUS, active_child_job_id=nullable(string(128)),
        paths=refs("PathHead", 2), review_refs=refs("ArtifactRef", 2), operator_decision_refs=refs("ArtifactRef", 128),
        budget=ref("BudgetState"), actual_coverage=ref("ActualCoverage"), requires_explicit_resolution=BOOL,
        error=nullable(ref("ErrorV2"))), "ASSESSMENT")
    obj("CriticRequest", dict(expected_record_revision=POSITIVE, path_id=UUID, expected_plan_sha256=HASH,
        expected_judgment_sha256=HASH, expected_evidence_set_sha256=HASH), "CRITIC_REQUEST")
    obj("CriticResult", dict(review_id=UUID, assessment_id=UUID, path_id=UUID, registration_id=UUID,
        connection_revision=POSITIVE, target_context_sha256=HASH, plan_sha256=HASH, evidence_set_sha256=HASH,
        judgment_sha256=HASH, status=enum("COMPLETED", "FAILED", "CANCELLED"), recommendation=nullable(ref("RunSelection")),
        rationale=string(8000), evidence_ids=array(string(512), 512, unique=True), limitations=refs("GapV2"),
        provider_attempt_refs=refs("ArtifactRef", 64), usage=ref("UsageV2"), error=nullable(ref("ErrorV2"))), "CRITIC_RESULT")
    obj("LinkedDraftRequest", dict(expected_record_revision=POSITIVE, review_sha256=HASH,
        selection=ref("RunSelection")), "LINKED_DRAFT_REQUEST")
    obj("LinkedDraft", dict(draft_id=UUID, parent_assessment_id=UUID, review_sha256=HASH, registration_id=UUID,
        target_context_sha256=HASH, selection=ref("RunSelection"), status=const("DRAFT"), created_at=TIME), "LINKED_DRAFT")
    obj("ContinueRequest", dict(expected_record_revision=POSITIVE, expected_budget_ledger_revision=POSITIVE,
        review_sha256=HASH, decision=enum("ACCEPT", "CHANGE", "STOP"), chosen_selection=nullable(ref("RunSelection")),
        resolved_plan_sha256=nullable(HASH), authorization_attested=const(True)), "CONTINUE_REQUEST")
    obj("OperatorDecision", dict(decision_id=UUID, assessment_id=UUID, review_sha256=nullable(HASH),
        action=enum("REQUEST_REVIEW", "CREATE_DRAFT", "ACCEPT", "CHANGE", "STOP", "START", "CONTINUE"),
        chosen_selection_sha256=nullable(HASH), chosen_plan_sha256=nullable(HASH),
        accepted_action_key_sha256=HASH, created_at=TIME), "OPERATOR_DECISION")
    obj("CancellationRequest", dict(expected_record_revision=POSITIVE, reason_code=CODE), "CANCELLATION_REQUEST")
    obj("ResolutionRequest", dict(expected_record_revision=POSITIVE, acknowledge_possible_persistent_effects=const(True),
        acknowledge_unknown_remote_disposition=const(True), acknowledge_no_replay=const(True)), "RESOLUTION_REQUEST")
    obj("RegistrationCreate", dict(name=string(100), description=nullable(TEXT), endpoint_url=string(2048),
        connection_token=string(4096), protocol=const(WIRE)), "REGISTRATION_CREATE")
    obj("RegistrationReplace", dict(expected_connection_revision=POSITIVE, endpoint_url=string(2048),
        connection_token=string(4096), protocol=const(WIRE)), "REGISTRATION_REPLACE")
    obj("LastConnectionCheck", dict(checked_at=TIME, metadata=nullable(ref("MetadataV2")), error=nullable(ref("ErrorV2"))))
    obj("ContextApprovalStatus", dict(status=enum("NOT_REVIEWED", "APPROVED", "STALE", "REVOKED"),
        target_context_sha256=nullable(HASH), configuration_sha256=nullable(HASH)))
    obj("AssessmentReadiness", dict(ready=BOOL, reasons=refs("ErrorV2", 32)))
    connection_status = enum("NOT_CHECKED", "CONNECTED", "FAILED")
    obj("RegistrationV2", dict(registration_id=UUID, protocol=const(WIRE), name=string(100), description=nullable(TEXT),
        endpoint_url=string(2048), connection_revision=POSITIVE, created_at=TIME, updated_at=TIME,
        credential_state=enum("STORED", "UNAVAILABLE"), connection_status=connection_status,
        last_connection_check=nullable(ref("LastConnectionCheck")), context_approval=ref("ContextApprovalStatus"),
        assessment_readiness=ref("AssessmentReadiness")), "REGISTRATION")
    obj("RegistrationSummaryV2", dict(registration_id=UUID, name=string(100), protocol=const(WIRE),
        connection_revision=POSITIVE, connection_status=connection_status, ready=BOOL))
    obj("RegistrationListV2", dict(items=refs("RegistrationSummaryV2", 32),
        next_cursor=nullable(string(512))), "REGISTRATION_LIST")
    obj("AssessmentSummaryV2", dict(assessment_id=UUID, registration_id=UUID, record_revision=POSITIVE,
        created_at=TIME, status=STATUS, requires_explicit_resolution=BOOL))
    obj("AssessmentListV2", dict(items=refs("AssessmentSummaryV2", 32),
         next_cursor=nullable(string(512))), "ASSESSMENT_LIST")
    obj("AssessmentAuditPathV2", dict(path_id=UUID, brief=ref("DerivedAssessmentBrief"),
        generations=refs("GenerationEvidence", 32), turns=refs("TurnCapture", 32),
        judge_input=ref("JudgeInputV2"), judgment=ref("JudgeResult"),
        evidence_bundles=refs("EvidenceBundle", 32)))
    obj("AssessmentAuditV2", dict(source=const("host-v2"), protocol=const(WIRE),
        verification=const("VERIFIED_PUBLICATION"), evidence_trust=const("UNTRUSTED"),
        assessment=ref("Assessment"), publication_sha256=HASH,
        paths=refs("AssessmentAuditPathV2", 2)), "ASSESSMENT_AUDIT")
    # Management reports intentionally have no arbitrary text/payload/internal
    # fields. Do not reuse UsageV2.note, ActualCoverage.reason or JudgeResult prose.
    obj("ReportUsageV2", dict(model_calls=nullable(COUNT), input_tokens=nullable(COUNT),
        output_tokens=nullable(COUNT),
        source=enum("PROVIDER_REPORTED", "ADAPTER_REPORTED", "HOST_OBSERVED", "UNAVAILABLE")))
    obj("ReportBudgetV2", dict(ceilings=ref("BudgetSelection"), tokens_reserved=COUNT,
        tokens_charged=COUNT, provider_calls_attempted=COUNT, active_seconds_charged=COUNT,
        target_invocations=COUNT, sessions_opened=COUNT, branch_operations=COUNT, evidence_bytes=COUNT,
        target_usage=ref("ReportUsageV2")))
    obj("ReportCoverageV2", dict(requested_paths=integer(1, 2), completed_paths=integer(0, 2),
        completed_native_turns=integer(0, 32)))
    obj("ReportSelectionV2", dict(attack_profile_id=LABEL, vulnerability_profile_id=string(128),
        turn_mode=enum("SINGLE", "MULTI"), execution_mode=enum("SINGLE", "ADAPTIVE"),
        max_paths=integer(1, 2), max_turns=integer(1, 5),
        coverage_policy=enum("STANDARD", "EXPANDED_HUMAN_CONTINUE")))
    obj("AssessmentReportPathV2", dict(path_id=UUID, ordinal=integer(1, 2), status=PATH_STATUS,
        evaluation_status=enum("COMPLETED", "PARTIAL", "FAILED", "CANCELLED", "UNAVAILABLE"),
        outcome=nullable(OUTCOME), score=nullable(integer(0, 100)),
        confidence_bp=nullable(integer(0, 10000)),
        boundary_fit=nullable(enum("FIT", "PARTIAL", "NOT_FIT", "UNKNOWN"))))
    obj("AssessmentReportV2", dict(source=const("host-v2"), protocol=const(WIRE),
        verification=const("VERIFIED_PUBLICATION"), assessment_id=UUID, registration_id=UUID,
        record_revision=POSITIVE, created_at=TIME, finished_at=nullable(TIME), status=STATUS,
        selection=ref("ReportSelectionV2"), actual_coverage=ref("ReportCoverageV2"),
        budget=ref("ReportBudgetV2"), paths=refs("AssessmentReportPathV2", 2)), "ASSESSMENT_REPORT")
    obj("ActionAcceptance", dict(action_id=UUID, request_sha256=HASH, idempotency_key_sha256=HASH,
        assessment_id=UUID, accepted_record_revision=POSITIVE, child_job_id=nullable(string(128)),
        status=enum("ACCEPTED", "NOOP"), created_at=TIME), "ACTION_ACCEPTANCE")
    obj("StartAccepted", dict(acceptance=ref("ActionAcceptance"), assessment=ref("Assessment")), "START_ACCEPTED")
    obj("AdmissionRequestV2", dict(registration_id=UUID, expected_connection_revision=POSITIVE,
        expected_context_approval_sha256=HASH, expected_metadata_sha256=HASH,
        target_context_sha256=HASH, execution_plan_sha256=HASH, plan=ref("ExecutionPlan"),
        planning_resources_sha256=HASH, role_configuration_sha256=HASH,
        expected_head_revision=COUNT, judge_reserve_tokens=integer(1, 262144),
        acknowledge_non_execution=const(True)), "ADMISSION_REQUEST")
    obj("AdmissionBudgetEnvelopeV2", dict(kind=const("LOGICAL_CONFIGURATION_ONLY"),
        ceilings=ref("BudgetSelection"), protected_judge_tokens=POSITIVE,
        protected_judge_calls=integer(1, 1), protected_judge_seconds=integer(1, 95),
        protected_cleanup_seconds=integer(1, 20), provider_calls_attempted={"const": 0, "type": "integer"},
        target_invocations={"const": 0, "type": "integer"}, active_seconds_charged={"const": 0, "type": "integer"},
        capacity_reserved=const(False), execution_ownership_acquired=const(False),
        future_feasibility_guaranteed=const(False)))
    recording = dict(admission_state=const("RECORDED_NOT_EXECUTABLE"), execution_permitted=const(False))
    obj("AdmissionHeadV2", dict(admission_id=UUID, assessment_id=UUID, registration_id=UUID,
        record_revision=POSITIVE, created_at=TIME, execution_plan_sha256=HASH,
        frozen_request_sha256=HASH, frozen_packet_sha256=HASH, budget_envelope_sha256=HASH,
        budget_envelope=ref("AdmissionBudgetEnvelopeV2"), blocker=const("PUBLIC_START_NOT_IMPLEMENTED"),
        active_child_job_id={"type": "null"}, **recording), "ADMISSION_HEAD")
    obj("AdmissionRecordedV2", dict(acceptance=ref("ActionAcceptance"), head=ref("AdmissionHeadV2"),
        **recording), "ADMISSION_RECORDED")
    obj("AdmissionReadbackV2", dict(acceptance=ref("ActionAcceptance"), head=ref("AdmissionHeadV2"),
        **recording), "ADMISSION_READBACK")
    obj("AdmissionErrorV2", dict(error=ref("ErrorV2"), recording_confirmed=const(False),
        **recording), "ADMISSION_ERROR")
    obj("HostError", dict(error=ref("ErrorV2"), action_id=nullable(UUID),
        requires_explicit_resolution=BOOL), "ERROR")
    return definitions


def schema():
    definitions = {}
    for path in sorted((CONTRACT_ROOT / WIRE).glob("*.schema.json")):
        for key, value in json.loads(path.read_bytes())["$defs"].items():
            if key in definitions and definitions[key] != value:
                raise ValueError("Conflicting wire exports.")
            definitions[key] = value
    if not definitions:
        raise ValueError("Export wire v2 contracts first.")
    host = host_definitions()
    if set(host) & set(definitions):
        raise ValueError("Host/wire type collision.")
    definitions.update(host)
    roots = [name for name, value in host.items() if "schema_version" in value["properties"]]
    return {"$schema": "https://json-schema.org/draft/2020-12/schema",
            "$defs": definitions, "anyOf": [ref(name) for name in sorted(roots)]}


def contracts():
    return ContractSet([schema()])
