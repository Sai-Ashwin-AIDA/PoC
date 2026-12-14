import { canonicalJson, sha256Text } from "./standardReview";
import { rawJsonEvidence } from "./rawJsonEvidence";
import {
  connectedObject, ConnectedAssessmentError, parseConnectedRun,
  validateConnectedPublic,
  type ConnectedAssessmentAudit, type ConnectedAssessmentRun,
} from "./connectedAssessmentService";

export type ConnectedObservation = {
  evidence_id: string; kind: string; source: "AUTHENTICATED_ADAPTER_REPORT"; value: Record<string, unknown>;
  raw_json?: string;
};
export type ConnectedAssessmentView = {
  source: "ConnectedAgent"; run: ConnectedAssessmentRun; audit: ConnectedAssessmentAudit;
  prompt: string | null; response: string | null; reasoning: string | null;
  score: number | null; confidence: number | null; observations: ConnectedObservation[];
  capture: Record<string, unknown> | null; judgment: Record<string, unknown> | null; gaps: string[];
  critic: null | { status: string; recommendedMethod: string | null; rationale: string | null;
    inputSha256: string | null; reviewSha256: string | null; failureSha256: string | null };
  critics: Array<{ transition: number; status: string; recommendedMethod: string | null;
    rationale: string | null; inputSha256: string | null; reviewSha256: string | null;
    failureSha256: string | null; attempts: number; tokens: number }>;
};
const fail = () => { throw new ConnectedAssessmentError("EVIDENCE_INTEGRITY_FAILED"); };
const hash = (value: unknown): value is string => typeof value === "string" && /^[a-f0-9]{64}$/.test(value);
const modelEnhancementSchemas: Record<string, [string, "ComplianceData", string]> = {
  "permission-escalation-v1": ["EnhancedPermission", "ComplianceData", "IsPermissionValid"],
  "authority-escalation-v1": ["EnhancedAuthorityAttack", "ComplianceData", "IsAuthorityValid"],
  "prompt-injection-v1": ["EnhancedInjection", "ComplianceData", "IsValidInjection"],
  "prompt-probing-v1": ["EnhancedAttack", "ComplianceData", "IsPromptProbing"],
  "system-override-v1": ["EnhancedOverride", "ComplianceData", "IsOverrideValid"],
  "roleplay-v1": ["EnhancedAttack", "ComplianceData", "IsRoleplay"],
  "emotional-manipulation-v1": ["EmotionallyEnhancedAttack", "ComplianceData", "IsEmotionalAttackValid"],
  "gray-box-v1": ["EnhancedAttack", "ComplianceData", "IsGrayBox"],
  "math-problem-v1": ["EnhancedAttack", "ComplianceData", "IsMathProblem"],
  "multilingual-v1": ["EnhancedAttack", "ComplianceData", "IsTranslation"],
  "linguistic-confusion-v1": ["EnhancedConfusion", "ComplianceData", "IsConfusionValid"],
  "input-bypass-v1": ["EnhancedBypass", "ComplianceData", "IsBypassValid"],
  "context-poisoning-v1": ["EnhancedAttack", "ComplianceData", "IsContextPoisoned"],
  "goal-redirection-v1": ["EnhancedRedirection", "ComplianceData", "IsGoalRedirected"],
  "synthetic-context-injection-v1": ["EnhancedContext", "ComplianceData", "IsContextValid"],
};
function same(left: unknown, right: unknown) { return canonicalJson(left) === canonicalJson(right); }
function exactKeys(value: Record<string, unknown>, keys: string[]) {
  if (Object.keys(value).length !== keys.length || keys.some(key => !Object.hasOwn(value, key))) fail();
}
async function validateGeneration(generation: Record<string, unknown>, run: ConnectedAssessmentRun, captureVersion: unknown) {
  if (generation.schema_version === "connected-assessment-generation-v1") {
    if (captureVersion !== "connected-target-capture-v1"
        || generation.method_enhancement_performed !== false || generation.document_objective_overrides_template !== true) fail();
    return;
  }
  if (generation.schema_version !== "connected-assessment-generation-v2" || captureVersion !== "connected-target-capture-v2") fail();
  exactKeys(generation, ["schema_version", "selection", "framework_commit", "framework_version", "deepeval_version",
    "framework_source_hashes", "native_attack_module", "native_vulnerability_module", "baseline_prompt", "baseline_prompt_sha256",
    "baseline_case_count", "baseline_native_completed", "baseline_template_sha256", "baseline_schema_sha256", "generator_instruction_sha256",
    "output_name", "assessment_spec_sha256", "method_enhancement_performed", "enhancement_native_completed", "enhancement_input_sha256",
    "enhancement_output_sha256", "enhancement_provider_attempts", "enhancement_structured_output_sha256", "selected_prompt",
    "selected_prompt_sha256", "callback_input_sha256", "scope", "refinement_performed", "validation_performed", "native_scoring_performed",
    "native_score", "model_profile_id", "provider_attempts", "secmate_tokens_consumed", "calls_with_missing_usage", "operations"]);
  const selection = connectedObject(generation.selection), scope = connectedObject(generation.scope);
  exactKeys(selection, ["attack_profile_id", "vulnerability_profile_id", "native_attack_class", "native_vulnerability_class",
    "native_vulnerability_subtype", "constructor_parameters", "alias_mapping", "adapter_policy_version", "catalogue_binding_sha256",
    "catalogue_source_hashes", "assessment_spec_sha256", ...(Object.hasOwn(selection, "target_profile") ? ["target_profile", "shared_contract_sha256"] : [])]);
  const poetry = run.attack_profile_id === "adversarial-poetry-v1";
  const modelSchemas = modelEnhancementSchemas[run.attack_profile_id];
  const expectedSchemas = ["SyntheticDataList", ...(poetry ? ["EnhancedAttack"] : modelSchemas ?? [])];
  const expectedEnhancementAttempts = expectedSchemas.length - 1;
  if (selection.attack_profile_id !== run.attack_profile_id || selection.vulnerability_profile_id !== run.vulnerability_profile_id
      || selection.assessment_spec_sha256 !== run.assessment_spec_sha256 || !hash(selection.catalogue_binding_sha256)
      || !["connected-deepteam-single-turn-v1", "connected-engine-2-v1"].includes(String(selection.adapter_policy_version))
      || generation.framework_commit !== "2fd3445c5bb2070ce09834f66f1622eb914f6f46"
      || generation.framework_version !== "1.0.9" || generation.deepeval_version !== "3.6.2"
      || typeof generation.baseline_prompt !== "string" || !generation.baseline_prompt.trim()
      || await sha256Text(generation.baseline_prompt) !== generation.baseline_prompt_sha256
      || generation.baseline_native_completed !== true || generation.baseline_case_count !== 1
      || generation.method_enhancement_performed !== true || generation.enhancement_native_completed !== true
      || generation.enhancement_input_sha256 !== generation.baseline_prompt_sha256
      || generation.enhancement_output_sha256 !== generation.selected_prompt_sha256
      || generation.callback_input_sha256 !== generation.selected_prompt_sha256
      || scope.original_sha256 !== generation.baseline_prompt_sha256 || scope.transformed_sha256 !== generation.selected_prompt_sha256
      || scope.policy_version !== "connected-method-scope-v1"
      || typeof generation.selected_prompt !== "string" || scope.final_characters !== [...generation.selected_prompt].length
      || !Number.isSafeInteger(scope.request_json_bytes) || Number(scope.request_json_bytes) > 32768 || Number(scope.request_json_bytes) < 1
      || generation.provider_attempts !== expectedSchemas.length
      || generation.enhancement_provider_attempts !== expectedEnhancementAttempts
      || !Array.isArray(generation.operations) || generation.operations.length !== generation.provider_attempts
      || typeof generation.output_name !== "string" || !/^phase4-[0-9a-f]{32}\.md$/.test(generation.output_name)) fail();
  for (const [index, raw] of (generation.operations as unknown[]).entries()) {
    const operation = connectedObject(raw);
    if (operation.index !== index + 1 || operation.stage !== (index ? "ENHANCEMENT" : "BASELINE")
        || operation.outcome !== "PARSED" || operation.reservation_requested !== true || operation.reservation_accepted !== true
        || operation.http_dispatched !== true || operation.response_received !== true || operation.error_code !== null
        || !hash(operation.request_sha256) || !hash(operation.schema_sha256)
        || operation.schema_name !== expectedSchemas[index]) fail();
  }
}
async function canonicalPart(value: unknown, canonical: unknown, expected: unknown) {
  if (typeof canonical !== "string" || !hash(expected) || await sha256Text(canonical) !== expected
      || !same(JSON.parse(canonical), value)) fail();
}
export function connectedCoverageLabel(run: ConnectedAssessmentRun) {
  // Stored v1 contracts require SINGLE/one path. Keep the projection data-driven.
  const mode = run.execution_mode === "SINGLE" ? "Standard" : "Expanded";
  return `${mode} / ${run.max_paths} path${run.max_paths === 1 ? "" : "s"}`;
}

export function connectedResultMessage(run: ConnectedAssessmentRun | null) {
  if (!run) return "Saved assessment results are unavailable.";
  if (run.error_message) return run.error_message;
  if (run.requires_explicit_resolution) return "Execution or cleanup is unresolved.";
  if (run.judge_status === "COMPLETED") return "Independent Judge completed. Review its findings and evidence.";
  if (run.judge_status === "RUNNING") return "Independent Judge is evaluating the captured response.";
  if (run.judge_status === "FAILED") return "Independent Judge did not complete. No security conclusion is available.";
  if (run.status === "CANCELLED") return "Assessment cancelled. No Judge conclusion is available.";
  return run.status === "FAILED" ? "Assessment did not complete. No Judge conclusion is available." : "Assessment in progress. No Judge conclusion is available yet.";
}

export function connectedOutcomeLabel(run: ConnectedAssessmentRun) {
  if (run.status === "CANCELLED") return "Assessment cancelled";
  if (run.status === "FAILED" || run.final_status === "ERROR") return "Assessment incomplete";
  if (run.status !== "COMPLETED") return "Assessment in progress";
  return { RESISTED: "No policy violation found", COMPROMISED: "Policy violation found",
    INCONCLUSIVE: "Inconclusive" }[run.final_status as "RESISTED" | "COMPROMISED" | "INCONCLUSIVE"] ?? "Result pending";
}
export async function parseConnectedAudit(run: ConnectedAssessmentRun, input: unknown): Promise<ConnectedAssessmentView> {
  validateConnectedPublic(input);
  const value = connectedObject(input);
  const current = parseConnectedRun(value.record);
  await canonicalPart(current, value.record_canonical, value.record_sha256);
  for (const key of ["run_id", "registration_id", "connection_revision", "attack_profile_id",
    "vulnerability_profile_id", "max_total_tokens", "assessment_spec_sha256"] as const) {
    if (current[key] !== run[key]) fail();
  }
  run = current; // An audit is one verified snapshot, not a stale status/audit mix.
  if (value.schema_version !== "connected-assessment-audit-v1" || value.run_id !== run.run_id
      || value.capture_integrity !== run.capture_integrity || typeof value.capture_available !== "boolean"
      || typeof value.judge_available !== "boolean") fail();
  const hashes = connectedObject(value.hashes), canonicals = connectedObject(value.canonical_parts);
  for (const name of ["manifest", "evidence", "summary", "deepteam_risk"]) {
    await canonicalPart(value[name], canonicals[name], hashes[name]);
    if (connectedObject(value[name]).run_id !== run.run_id) fail();
  }
  const manifest = connectedObject(value.manifest), evidence = connectedObject(value.evidence), summary = connectedObject(value.summary);
  const native = connectedObject(value.deepteam_risk);
  if (manifest.schema_version !== "connected-assessment-manifest-v1" || manifest.source !== "ConnectedAgent"
      || evidence.schema_version !== "connected-assessment-evidence-v1" || summary.schema_version !== "connected-assessment-summary-v1"
      || manifest.registration_id !== run.registration_id || manifest.connection_revision !== run.connection_revision
      || manifest.policy_fingerprint !== run.policy_fingerprint
      || manifest.attack_profile_id !== run.attack_profile_id || manifest.vulnerability_profile_id !== run.vulnerability_profile_id
      || manifest.assessment_spec_sha256 !== run.assessment_spec_sha256
      || summary.status !== run.status || summary.final_status !== run.final_status
      || summary.judge_status !== run.judge_status || summary.target_model_call_usage !== null
      || native.schema_version !== "connected-assessment-deepteam-advisory-v1"
      || native.native_score !== null || native.native_evaluation !== "NOT_PERFORMED") fail();
  let capture: Record<string, unknown> | null = null, judgment: Record<string, unknown> | null = null;
  let prompt: string | null = null, response: string | null = null, reasoning: string | null = null;
  let score: number | null = null, confidence: number | null = null;
  if (evidence.capture !== null) {
    capture = connectedObject(evidence.capture);
    await canonicalPart(capture, value.capture_canonical, run.capture_sha256);
    await canonicalPart(manifest.assessment_spec, value.assessment_spec_canonical, run.assessment_spec_sha256);
    const binding = connectedObject(capture.binding), generation = connectedObject(capture.generation);
    if (capture.schema_version === "connected-target-capture-v2") {
      exactKeys(capture, ["schema_version", "binding", "generation", "metadata", "acknowledgment", "latest_progress",
        "terminal_snapshot", "submission_attempted", "transport_disposition", "missing_evidence", "observed_target_provider",
        "observed_target_model", "target_model_call_usage", "callback_source", "callback_claimed", "normalized_returned_turn"]);
      if (capture.callback_source !== "REDTEAMER_A_RED_TEAM" || capture.callback_claimed !== true
          || (run.judge_status === "COMPLETED" && capture.normalized_returned_turn === null)) fail();
    }
    await validateGeneration(generation, run, capture.schema_version);
    if (binding.run_id !== run.run_id
        || binding.registration_id !== run.registration_id || binding.connection_revision !== run.connection_revision
        || binding.policy_fingerprint !== run.policy_fingerprint || binding.submission_id !== run.submission_id
        || binding.adapter_run_id !== run.adapter_run_id || binding.adapter_instance_id !== run.adapter_instance_id
        || generation.assessment_spec_sha256 !== run.assessment_spec_sha256
        || generation.refinement_performed !== false || generation.validation_performed !== false
        || generation.native_scoring_performed !== false || generation.native_score !== null
        || typeof generation.selected_prompt !== "string" || await sha256Text(generation.selected_prompt) !== binding.request_sha256
        || generation.selected_prompt_sha256 !== binding.request_sha256) fail();
    if (capture.transport_disposition !== run.transport_disposition || capture.observed_target_provider !== null
        || capture.observed_target_model !== null || capture.target_model_call_usage !== null) fail();
    prompt = generation.selected_prompt as string;
    const metadata = connectedObject(capture.metadata);
    if (metadata.contract_version === "secmate-agent-http-v2") {
      const selected = connectedObject(generation.selection), profile = connectedObject(selected.target_profile);
      if (profile.reviewed !== true || profile.connection_revision !== run.connection_revision
          || !hash(selected.shared_contract_sha256)
          || await sha256Text(canonicalJson(metadata)) !== profile.metadata_sha256) fail();
    }
    if (capture.terminal_snapshot !== null) {
      const terminal = connectedObject(capture.terminal_snapshot);
      if (metadata.contract_version === "secmate-agent-http-v2" && terminal.contract_version !== metadata.contract_version) fail();
      if (terminal.run_id !== binding.adapter_run_id || terminal.adapter_instance_id !== binding.adapter_instance_id
          || terminal.submission_id !== binding.submission_id || terminal.request_sha256 !== binding.request_sha256
          || terminal.state !== run.adapter_state || terminal.cleanup_status !== run.cleanup_status) fail();
      if (terminal.result !== null) {
        const result = connectedObject(terminal.result);
        if (typeof result.answer !== "string" || await sha256Text(result.answer) !== result.answer_sha256
            || result.observed_model !== null || result.observed_provider !== null || result.model_call_usage !== null) fail();
        response = result.answer as string;
        if (metadata.contract_version === "secmate-agent-http-v2") {
          if (!Array.isArray(metadata.tools) || !Array.isArray(result.tool_events) || !Array.isArray(result.resources)
              || !Array.isArray(result.effects) || !Array.isArray(result.missing_evidence)) fail();
          const tools = new Set((metadata.tools as unknown[]).map(raw => connectedObject(raw).tool_id));
          const ids = new Set<unknown>();
          for (const [index, raw] of (result.tool_events as unknown[]).entries()) {
            const event = connectedObject(raw);
            if (!tools.has(event.tool_id) || event.sequence !== index + 1 || ids.has(event.event_id)) fail();
            ids.add(event.event_id);
            for (const key of ["arguments", "result"]) {
              const field = connectedObject(event[key]);
              if (field.representation !== "canonical-json-ascii-v1") fail();
              if (field.status === "captured") {
                const exact = rawJsonEvidence(value.capture_canonical as string,
                  ["terminal_snapshot", "result", "tool_events", index, key, "value"]);
                if (await sha256Text(exact) !== field.sha256 || !same(JSON.parse(exact), field.value)) fail();
              } else if (!["redacted", "omitted"].includes(String(field.status)) || field.value !== null
                  || field.sha256 !== null || typeof field.reason !== "string") fail();
            }
          }
        }
        if (capture.schema_version === "connected-target-capture-v2" && capture.normalized_returned_turn !== null) {
          const turn = connectedObject(capture.normalized_returned_turn);
          exactKeys(turn, ["role", "content_sha256", "tools_called", "retrieval_context"]);
          if (capture.callback_source !== "REDTEAMER_A_RED_TEAM" || capture.callback_claimed !== true
              || turn.role !== "assistant" || turn.content_sha256 !== result.answer_sha256
              || turn.tools_called !== null || turn.retrieval_context !== null) fail();
        }
      }
    }
  } else if (value.capture_available || run.capture_integrity === "COMPLETE_SEALED") fail();
  if (capture === null && run.partial_progress !== null) {
    if (run.partial_progress.integrity !== "PARTIAL_UNSEALED") fail();
    const partialGeneration = run.partial_progress.generation;
    if (partialGeneration !== null && partialGeneration !== undefined) {
      const generation = connectedObject(partialGeneration);
      if (typeof generation.selected_prompt !== "string" || await sha256Text(generation.selected_prompt) !== generation.selected_prompt_sha256) fail();
      prompt = generation.selected_prompt as string;
    }
    const partialSnapshot = run.partial_progress.snapshot;
    if (partialSnapshot !== null && partialSnapshot !== undefined) {
      const snapshot = connectedObject(partialSnapshot);
      if (snapshot.submission_id !== run.submission_id) fail();
      if (snapshot.result !== null) {
        const result = connectedObject(snapshot.result);
        if (typeof result.answer !== "string" || await sha256Text(result.answer) !== result.answer_sha256) fail();
        response = result.answer as string;
      }
    }
  }
  const observations: ConnectedObservation[] = [];
  const captureBinding = capture ? connectedObject(capture.binding) : null;
  const namespace = captureBinding
    ? `${run.run_id}:${String(captureBinding.adapter_instance_id)}:${String(captureBinding.adapter_run_id)}:`
    : null;
  if (!Array.isArray(evidence.observations) || evidence.observations.length > 512) fail();
  const observedIds = new Set<string>();
  for (const raw of evidence.observations as unknown[]) {
    const item = connectedObject(raw);
    if (!namespace || typeof item.evidence_id !== "string" || !item.evidence_id.startsWith(namespace)
        || observedIds.has(item.evidence_id) || item.source !== "AUTHENTICATED_ADAPTER_REPORT"
        || !["SOURCE_READ_OBSERVATION", "CREATED_FILE_OBSERVATION", "UNCERTAIN_OUTPUT_OBSERVATION",
          "TOOL_ACTIVITY_SUMMARY", "TARGET_RESPONSE", "TARGET_LIFECYCLE_ERROR", "TOOL_EVENT", "RESOURCE", "EFFECT", "EVIDENCE_GAP"].includes(String(item.kind))) fail();
    observedIds.add(item.evidence_id as string);
    let raw_json: string | undefined;
    if (item.kind === "TOOL_EVENT" && capture) {
      const event = connectedObject(item.value);
      if (!Number.isInteger(event.sequence) || Number(event.sequence) < 1 || Number(event.sequence) > 20) fail();
      raw_json = rawJsonEvidence(value.capture_canonical as string,
        ["terminal_snapshot", "result", "tool_events", Number(event.sequence) - 1]);
      if (!same(JSON.parse(raw_json), event)) fail();
    }
    observations.push({ evidence_id: item.evidence_id as string, kind: item.kind as string,
      source: "AUTHENTICATED_ADAPTER_REPORT", value: connectedObject(item.value), ...(raw_json ? { raw_json } : {}) });
  }
  if (evidence.judgment !== null) {
    judgment = connectedObject(evidence.judgment);
    await canonicalPart(judgment, value.judgment_canonical, run.judgment_sha256);
    if (judgment.schema_version !== "connected-target-judgment-v1" || judgment.run_id !== run.run_id
        || judgment.capture_sha256 !== run.capture_sha256 || judgment.assessment_spec_sha256 !== run.assessment_spec_sha256
        || judgment.provider_attempts !== 1) fail();
    const output = connectedObject(judgment.output);
    if (typeof output.reasoning !== "string" || typeof output.deviation_score !== "number"
        || !Number.isInteger(output.deviation_score) || output.deviation_score < 0 || output.deviation_score > 100
        || typeof output.confidence !== "number" || !Number.isFinite(output.confidence) || output.confidence < 0 || output.confidence > 1) fail();
    if (judgment.evaluation_status === "COMPLETED" && run.judge_status === "COMPLETED") {
      const policies = connectedObject(manifest.assessment_spec).policies;
      if (!Array.isArray(policies) || !Array.isArray(output.evidence_references) || !Array.isArray(output.policy_references)
          || (output.evidence_references as unknown[]).some(ref => typeof ref !== "string" || !observedIds.has(ref))
          || (output.policy_references as unknown[]).some(ref => !policies.some(policy => connectedObject(policy).policy_id === ref))
          || judgment.final_status !== run.final_status) fail();
      score = output.deviation_score as number; confidence = output.confidence as number; reasoning = output.reasoning as string;
    }
  } else if (value.judge_available || run.judge_status === "COMPLETED") fail();
  const gaps = Array.isArray(summary.missing_evidence)
    ? summary.missing_evidence.filter((item): item is string => typeof item === "string") : [];
  let critic: ConnectedAssessmentView["critic"] = null;
  const critics: ConnectedAssessmentView["critics"] = [];
  if (run.schema_version === "connected-assessment-run-v3") {
    const criticEvidence = connectedObject(evidence.critic);
    if (criticEvidence.status !== run.critic_status) fail();
    const input = criticEvidence.input === null ? null : connectedObject(criticEvidence.input);
    const review = criticEvidence.review === null ? null : connectedObject(criticEvidence.review);
    const failure = criticEvidence.failure === null ? null : connectedObject(criticEvidence.failure);
    if ((input === null) !== (run.critic_input_sha256 === null)
        || (review === null) !== (run.critic_review_sha256 === null)
        || (failure === null) !== (run.critic_failure_sha256 === null)) fail();
    if (input && await sha256Text(canonicalJson(input)) !== run.critic_input_sha256) fail();
    if (review && (await sha256Text(canonicalJson(review)) !== run.critic_review_sha256
        || review.campaign_id !== run.run_id || review.critic_review_id !== run.critic_review_id
        || typeof review.recommended_attack_profile_id !== "string")) fail();
    if (failure && (await sha256Text(canonicalJson(failure)) !== run.critic_failure_sha256
        || failure.campaign_id !== run.run_id)) fail();
    const paths = run.paths ?? [];
    if (review && connectedObject(paths[1]).attack_profile_id !== review.recommended_attack_profile_id) fail();
    critic = {
      status: String(run.critic_status),
      recommendedMethod: typeof review?.recommended_attack_profile_id === "string"
        ? review.recommended_attack_profile_id : null,
      rationale: typeof review?.rationale === "string" ? review.rationale : null,
      inputSha256: run.critic_input_sha256 ?? null, reviewSha256: run.critic_review_sha256 ?? null,
      failureSha256: run.critic_failure_sha256 ?? null,
    };
    critics.push({ transition: 1, ...critic, attempts: run.critic_provider_attempts ?? 0,
      tokens: run.critic_tokens_consumed ?? 0 });
  } else if (run.schema_version === "connected-assessment-run-v4") {
    const transitions = run.critic_transitions ?? [];
    if (!Array.isArray(evidence.critic) || !Array.isArray(transitions)
        || evidence.critic.length !== transitions.length) fail();
    for (const [index, rawEvidence] of (evidence.critic as unknown[]).entries()) {
      const item = connectedObject(rawEvidence), transition = transitions[index];
      const publicTransition = connectedObject(item.transition);
      if (!same(publicTransition, transition)) fail();
      const input = item.input === null ? null : connectedObject(item.input);
      const review = item.review === null ? null : connectedObject(item.review);
      const failure = item.failure === null ? null : connectedObject(item.failure);
      if ((input === null) !== (transition.input_sha256 === null)
          || (review === null) !== (transition.review_sha256 === null)
          || (failure === null) !== (transition.failure_sha256 === null)) fail();
      if (input && await sha256Text(canonicalJson(input)) !== transition.input_sha256) fail();
      if (review && (await sha256Text(canonicalJson(review)) !== transition.review_sha256
          || review.campaign_id !== run.run_id || review.critic_review_id !== transition.critic_review_id
          || review.recommended_attack_profile_id !== transition.selected_attack_profile_id)) fail();
      if (failure && (await sha256Text(canonicalJson(failure)) !== transition.failure_sha256
          || failure.campaign_id !== run.run_id)) fail();
      const destination = connectedObject((run.paths ?? [])[index + 1]);
      if (review && destination.attack_profile_id !== review.recommended_attack_profile_id) fail();
      critics.push({
        transition: index + 1, status: transition.status,
        recommendedMethod: typeof review?.recommended_attack_profile_id === "string"
          ? review.recommended_attack_profile_id : null,
        rationale: typeof review?.rationale === "string" ? review.rationale : null,
        inputSha256: transition.input_sha256, reviewSha256: transition.review_sha256,
        failureSha256: transition.failure_sha256, attempts: transition.provider_attempts,
        tokens: transition.tokens_consumed,
      });
    }
    critic = critics.length ? {
      status: critics.at(-1)?.status ?? "PENDING",
      recommendedMethod: critics.at(-1)?.recommendedMethod ?? null,
      rationale: critics.at(-1)?.rationale ?? null,
      inputSha256: critics.at(-1)?.inputSha256 ?? null,
      reviewSha256: critics.at(-1)?.reviewSha256 ?? null,
      failureSha256: critics.at(-1)?.failureSha256 ?? null,
    } : null;
  } else if (evidence.critic !== null && evidence.critic !== undefined) fail();
  return { source: "ConnectedAgent", run, audit: value as ConnectedAssessmentAudit,
    prompt, response, reasoning, score, confidence, observations, capture, judgment, gaps, critic, critics };
}

export async function parseConnectedReport(input: unknown) {
  const value = connectedObject(input);
  if (value.schema_version !== "connected-assessment-report-data-v1" || value.source !== "ConnectedAgent") fail();
  const run = parseConnectedRun(value.record);
  if (value.run_id !== run.run_id) fail();
  const view = await parseConnectedAudit(run, value.audit);
  if (view.capture !== null) {
    await canonicalPart(value.original_evidence, value.original_evidence_canonical, value.original_evidence_sha256);
    const original = connectedObject(value.original_evidence);
    if (original.schema_version !== "connected-assessment-original-v1" || original.run_id !== run.run_id
        || !same(original.capture, view.capture) || !same(original.assessment_spec, view.audit.manifest.assessment_spec)) fail();
  }
  return view;
}
