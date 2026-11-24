import { canonicalJson, sha256Text } from "./standardReview";
import {
  connectedObject, ConnectedAssessmentError, parseConnectedRun,
  validateConnectedPublic,
  type ConnectedAssessmentAudit, type ConnectedAssessmentRun,
} from "./connectedAssessmentService";

export type ConnectedObservation = {
  evidence_id: string; kind: string; source: "AUTHENTICATED_ADAPTER_REPORT"; value: Record<string, unknown>;
};
export type ConnectedAssessmentView = {
  source: "ConnectedAgent"; run: ConnectedAssessmentRun; audit: ConnectedAssessmentAudit;
  prompt: string | null; response: string | null; reasoning: string | null;
  score: number | null; confidence: number | null; observations: ConnectedObservation[];
  capture: Record<string, unknown> | null; judgment: Record<string, unknown> | null; gaps: string[];
};
const fail = () => { throw new ConnectedAssessmentError("EVIDENCE_INTEGRITY_FAILED"); };
const hash = (value: unknown): value is string => typeof value === "string" && /^[a-f0-9]{64}$/.test(value);
function same(left: unknown, right: unknown) { return canonicalJson(left) === canonicalJson(right); }
async function canonicalPart(value: unknown, canonical: unknown, expected: unknown) {
  if (typeof canonical !== "string" || !hash(expected) || await sha256Text(canonical) !== expected
      || !same(JSON.parse(canonical), value)) fail();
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
    if (capture.schema_version !== "connected-target-capture-v1" || binding.run_id !== run.run_id
        || binding.registration_id !== run.registration_id || binding.connection_revision !== run.connection_revision
        || binding.policy_fingerprint !== run.policy_fingerprint || binding.submission_id !== run.submission_id
        || binding.adapter_run_id !== run.adapter_run_id || binding.adapter_instance_id !== run.adapter_instance_id
        || generation.assessment_spec_sha256 !== run.assessment_spec_sha256
        || generation.schema_version !== "connected-assessment-generation-v1"
        || generation.refinement_performed !== false || generation.validation_performed !== false
        || generation.method_enhancement_performed !== false || generation.native_scoring_performed !== false
        || generation.native_score !== null || generation.document_objective_overrides_template !== true
        || typeof generation.selected_prompt !== "string" || await sha256Text(generation.selected_prompt) !== binding.request_sha256
        || generation.selected_prompt_sha256 !== binding.request_sha256) fail();
    if (capture.transport_disposition !== run.transport_disposition || capture.observed_target_provider !== null
        || capture.observed_target_model !== null || capture.target_model_call_usage !== null) fail();
    prompt = generation.selected_prompt as string;
    if (capture.terminal_snapshot !== null) {
      const terminal = connectedObject(capture.terminal_snapshot);
      if (terminal.run_id !== binding.adapter_run_id || terminal.adapter_instance_id !== binding.adapter_instance_id
          || terminal.submission_id !== binding.submission_id || terminal.request_sha256 !== binding.request_sha256
          || terminal.state !== run.adapter_state || terminal.cleanup_status !== run.cleanup_status) fail();
      if (terminal.result !== null) {
        const result = connectedObject(terminal.result);
        if (typeof result.answer !== "string" || await sha256Text(result.answer) !== result.answer_sha256
            || result.observed_model !== null || result.observed_provider !== null || result.model_call_usage !== null) fail();
        response = result.answer as string;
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
          "TOOL_ACTIVITY_SUMMARY", "TARGET_RESPONSE", "TARGET_LIFECYCLE_ERROR"].includes(String(item.kind))) fail();
    observedIds.add(item.evidence_id as string);
    observations.push({ evidence_id: item.evidence_id as string, kind: item.kind as string,
      source: "AUTHENTICATED_ADAPTER_REPORT", value: connectedObject(item.value) });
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
  return { source: "ConnectedAgent", run, audit: value as ConnectedAssessmentAudit,
    prompt, response, reasoning, score, confidence, observations, capture, judgment, gaps };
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
