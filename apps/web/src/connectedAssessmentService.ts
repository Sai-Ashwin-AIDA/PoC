import { canonicalSha256 } from "./standardReview";

export type ConnectedPairCapability = {
  attack_profile_id: string; vulnerability_profile_id: string; disposition: "S" | "U" | "B";
  reason_code: string; reason: string; channel: string; assessment_spec_sha256: string | null;
  max_generation_attempts: number; judge_eligible: boolean;
  adaptive_strategy?: "CRITIC_GUIDED_DISTINCT_PATHS_V2"; adaptive_alternative_count?: number;
  adaptive_plan_sha256?: string;
};
export type ConnectedCapabilities = {
  schema_version: "connected-assessment-capabilities-v1"; target_profile_id: string;
  kind: "CONNECTED_AGENT"; synthetic: false; catalogue_version: string; adapter_policy_version: string;
  framework_commit: string; source_hashes: Record<string, string>; catalogue_binding_sha256: string;
  attack_profile_ids: string[]; vulnerability_profile_ids: string[]; pairs: ConnectedPairCapability[];
};
export type ConnectedTargetCapabilities = {
  schema_version: "connected-target-capabilities-v1"; registration_id: string;
  catalogue_binding_sha256: string;
  connection_revision: number; metadata_sha256: string | null; profile_revision: number | null;
  connection_ready: boolean; engine_ready: boolean; assessment_ready: boolean; blocker: string | null;
  executable_risk_ids: string[]; executable_method_ids: string[]; executable_pairs: ConnectedPairCapability[];
  limits: { execution_mode: "SINGLE" | "ADAPTIVE"; max_paths: 1 | 2 | 3 | 4; turn_mode: "SINGLE" };
  tools: Array<{ tool_id: string; name: string; effects: string[] }>; effects: string[];
  observation_coverage: { supplied: string[]; unavailable: string[] };
  reviewed_policy: null | { profile_id: string; revision: number; purpose: string; test_data_scope: string[];
    allowed_tool_ids: string[]; allowed_effects: string[]; risk_ids: string[]; required_evidence: string[] };
};

export type ConnectedCriticTransition = {
  schema_version: "connected-critic-transition-v1"; transition_index: number;
  source_path_index: number; destination_path_index: number;
  status: "PENDING" | "RUNNING" | "COMPLETED" | "FAILED" | "CANCELLED";
  critic_review_id: string | null; input_reference: string | null; input_sha256: string | null;
  review_reference: string | null; review_sha256: string | null;
  failure_reference: string | null; failure_sha256: string | null;
  selected_attack_profile_id: string | null; provider_attempts: number; tokens_consumed: number;
};
export type ConnectedAssessmentRun = {
  schema_version: "connected-assessment-run-v1" | "connected-assessment-run-v2" | "connected-assessment-run-v3" | "connected-assessment-run-v4"; run_id: string; execution_kind: "CONNECTED_AGENT_HTTP_V1";
  registration_id: string; connection_revision: number; target_name: string; policy_fingerprint: string;
  attack_profile_id: string; vulnerability_profile_id: string; attack_name: string; vulnerability_name: string;
  assessment_spec_sha256: string; execution_mode: "SINGLE" | "ADAPTIVE"; max_paths: 1 | 2 | 3 | 4; turn_mode: "SINGLE"; max_total_tokens: number;
  status: "QUEUED" | "RUNNING" | "CANCEL_REQUESTED" | "COMPLETED" | "FAILED" | "CANCELLED";
  stage: "ACCEPTED" | "PREFLIGHT" | "GENERATING" | "SUBMITTING" | "POLLING" | "CLEANUP" | "TARGET_CAPTURED" | "JUDGING" | "CRITIC" | "FINISHED";
  created_at: string; started_at: string | null; target_captured_at: string | null; completed_at: string | null;
  cancellation_requested_at: string | null; submission_id: string; adapter_instance_id: string | null;
  adapter_run_id: string | null; assistant_session_id: string | null; submission_attempted: boolean | null;
  transport_disposition: "NOT_SUBMITTED" | "REJECTED" | "ACCEPTED" | "SETTLED" | "UNKNOWN";
  adapter_state: string | null; cleanup_status: "pending" | "closed" | "failed" | "unknown" | null;
  capture_integrity: "COMPLETE_SEALED" | "PARTIAL_UNSEALED" | "UNAVAILABLE"; capture_sha256: string | null;
  judge_status: "NOT_RUN" | "RUNNING" | "COMPLETED" | "FAILED" | "CANCELLED"; judgment_sha256: string | null;
  final_status: "RESISTED" | "COMPROMISED" | "INCONCLUSIVE" | "ERROR" | null; artifact_available: boolean;
  error_category: string | null; error_code: string | null; error_message: string | null;
  generation_provider_attempts: number | null; judge_provider_attempts: number | null; secmate_tokens_consumed: number | null;
  target_model_call_usage: null; credential_unavailable: boolean; partial_progress: Record<string, unknown> | null;
  requires_explicit_resolution: boolean; logs: Array<{ timestamp: string; level: string; code: string; message: string }>;
  paths?: Array<Record<string, unknown>>; aggregate_path_ids?: string[];
  execution_strategy?: "CRITIC_GUIDED_ALTERNATE_V1" | "CRITIC_GUIDED_DISTINCT_PATHS_V2";
  critic_status?: "PENDING" | "RUNNING" | "COMPLETED" | "FAILED" | "CANCELLED";
  critic_review_id?: string | null; critic_input_reference?: string | null; critic_input_sha256?: string | null;
  critic_review_reference?: string | null; critic_review_sha256?: string | null;
  critic_failure_reference?: string | null; critic_failure_sha256?: string | null;
  critic_provider_attempts?: number; critic_tokens_consumed?: number;
  critic_transitions?: ConnectedCriticTransition[];
  aggregate_counts?: { requested: number; completed: number; failed: number; unstarted: number };
};
// Represents the visible selections submitted, including safely rejected demo
// modes. It is not a promise that the backend admits every visible selection.
export type ConnectedAssessmentStartInput = {
  registration_id: string; expected_connection_revision: number; attack_profile_id: string;
  vulnerability_profile_id: string; execution_mode: "SINGLE" | "ADAPTIVE"; max_paths: number;
  turn_mode: "SINGLE" | "MULTI"; max_total_tokens: number; authorization_attested: true;
};
export type ConnectedAssessmentAudit = {
  schema_version: "connected-assessment-audit-v1"; run_id: string;
  manifest: Record<string, unknown>; evidence: Record<string, unknown>; summary: Record<string, unknown>;
  deepteam_risk: Record<string, unknown>; capture_integrity: ConnectedAssessmentRun["capture_integrity"];
  capture_available: boolean; judge_available: boolean;
  hashes: Record<"manifest" | "evidence" | "summary" | "deepteam_risk", string>;
  canonical_parts: Record<"manifest" | "evidence" | "summary" | "deepteam_risk", string>;
  capture_canonical: string | null; judgment_canonical: string | null; assessment_spec_canonical: string | null;
  record: ConnectedAssessmentRun; record_sha256: string; record_canonical: string;
};

const messages: Record<string, string> = {
  INVALID_REQUEST: "Review the selection. Connected execution requires single-turn SINGLE/1 or ADAPTIVE with two to four paths.",
  CONNECTED_SELECTION_UNSUPPORTED: "This selection is unsupported for the connected document target.",
  CONNECTED_SELECTION_INVALID: "The selected risk or method is unavailable in the current catalogue.",
  CONNECTED_CATALOGUE_UNAVAILABLE: "Current connected capabilities are unavailable. Refresh after server initialization.",
  CONNECTED_METHOD_BUDGET_UNSUPPORTED: "The selected method and coverage need a higher token budget or exceed the approved connected-assessment limits.",
  CONNECTED_RISK_CHANNEL_UNSUPPORTED: "This risk requires a target channel outside the approved document boundary.",
  CONNECTED_RISK_POLICY_PENDING: "This risk needs an approved target-specific policy before execution.",
  CONNECTED_MODE_UNSUPPORTED: "Connected execution requires single-turn SINGLE/1 or ADAPTIVE with two to four paths.",
  LOCAL_CONFIRMATION_REQUIRED: "Trusted local confirmation is required.",
  REVISION_CONFLICT: "The saved connection changed. Reload the target before starting.",
  ASSESSMENT_NOT_READY: "Explicitly check the saved connection and configured readiness before starting.",
  ASSESSMENT_BUSY: "An active or unresolved execution owns the single local worker slot.",
  CONNECTION_CHECK_BUSY: "A connection check or DNS lookup still owns network admission.",
  DESTINATION_NOT_APPROVED: "The destination requires explicit server approval.",
  IDEMPOTENCY_CONFLICT: "This launch is conflicting or unresolved. Inspect saved history before another start.",
  WORKER_UNAVAILABLE: "The connected worker or required SecMate model configuration is unavailable.",
  STORAGE_UNAVAILABLE: "Connected assessment storage is unavailable.",
  EVIDENCE_UNAVAILABLE: "Connected evidence is not yet available.",
  EVIDENCE_INTEGRITY_FAILED: "Connected evidence failed integrity validation.",
  RUN_NOT_FOUND: "Connected assessment not found.",
  TARGET_NOT_FOUND: "Saved connected registration not found.",
  RESOLUTION_CONFLICT: "Connected uncertainty requires explicit acknowledgment and proof of original local worker exit.",
};
export class ConnectedAssessmentError extends Error {
  constructor(readonly code: string, readonly status = 0) {
    super(messages[code] ?? "The connected assessment request failed. Inspect saved history before another start.");
  }
}
export const isConnectedAssessmentId = (value: string) =>
  /^connected-assessment-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(value);
const uuid = (value: unknown) => typeof value === "string" && /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(value);
const hash = (value: unknown) => typeof value === "string" && /^[0-9a-f]{64}$/.test(value);
export function connectedObject(value: unknown): Record<string, unknown> {
  if (!value || typeof value !== "object" || Array.isArray(value)) throw new ConnectedAssessmentError("EVIDENCE_INTEGRITY_FAILED");
  return value as Record<string, unknown>;
}
export function validateConnectedPublic(value: unknown, depth = 0): void {
  if (depth > 20) throw new ConnectedAssessmentError("EVIDENCE_INTEGRITY_FAILED");
  if (typeof value === "string") {
    for (let index = 0; index < value.length; index++) {
      const code = value.charCodeAt(index);
      if (code >= 0xd800 && code <= 0xdbff) {
        const next = value.charCodeAt(++index);
        if (!(next >= 0xdc00 && next <= 0xdfff)) throw new ConnectedAssessmentError("EVIDENCE_INTEGRITY_FAILED");
      } else if (code >= 0xdc00 && code <= 0xdfff) throw new ConnectedAssessmentError("EVIDENCE_INTEGRITY_FAILED");
    }
  } else if (Array.isArray(value)) value.forEach(child => validateConnectedPublic(child, depth + 1));
  else if (value && typeof value === "object") {
    for (const [key, child] of Object.entries(value)) {
      if (["connection_token", "ciphertext", "ciphertext_base64", "secret_format", "worker_pid",
        "worker_identity", "source_root", "fence"].includes(key.toLowerCase())) {
        throw new ConnectedAssessmentError("EVIDENCE_INTEGRITY_FAILED");
      }
      validateConnectedPublic(key, depth + 1); validateConnectedPublic(child, depth + 1);
    }
  } else if (typeof value === "number" && !Number.isFinite(value)) throw new ConnectedAssessmentError("EVIDENCE_INTEGRITY_FAILED");
}
export function parseConnectedRun(input: unknown): ConnectedAssessmentRun {
  validateConnectedPublic(input);
  const value = connectedObject(input);
  const required = [
    "schema_version", "run_id", "execution_kind", "registration_id", "connection_revision", "target_name",
    "policy_fingerprint", "attack_profile_id", "vulnerability_profile_id", "attack_name", "vulnerability_name",
    "assessment_spec_sha256", "execution_mode", "max_paths", "turn_mode", "max_total_tokens", "status", "stage",
    "created_at", "started_at", "target_captured_at", "completed_at", "cancellation_requested_at",
    "submission_id", "adapter_instance_id", "adapter_run_id", "assistant_session_id", "submission_attempted",
    "transport_disposition", "adapter_state", "cleanup_status", "capture_integrity", "capture_sha256",
    "judge_status", "judgment_sha256", "final_status", "artifact_available", "error_category", "error_code",
    "error_message", "generation_provider_attempts", "judge_provider_attempts", "secmate_tokens_consumed",
    "target_model_call_usage", "credential_unavailable", "partial_progress", "requires_explicit_resolution", "logs",
  ];
  const fail = () => { throw new ConnectedAssessmentError("EVIDENCE_INTEGRITY_FAILED"); };
  const v2 = value.schema_version === "connected-assessment-run-v2";
  const v3 = value.schema_version === "connected-assessment-run-v3";
  const v4 = value.schema_version === "connected-assessment-run-v4";
  const criticKeys = ["execution_strategy", "critic_status", "critic_review_id", "critic_input_reference",
    "critic_input_sha256", "critic_review_reference", "critic_review_sha256", "critic_failure_reference",
    "critic_failure_sha256", "critic_provider_attempts", "critic_tokens_consumed"];
  const expected = v2 || v3 || v4 ? [...required, "paths", "aggregate_path_ids",
    ...(v3 ? criticKeys : []), ...(v4 ? ["execution_strategy", "critic_transitions", "aggregate_counts"] : [])] : required;
  if (Object.keys(value).length !== expected.length || expected.some(key => !Object.hasOwn(value, key))) fail();
  if (!["connected-assessment-run-v1", "connected-assessment-run-v2", "connected-assessment-run-v3", "connected-assessment-run-v4"].includes(String(value.schema_version))
      || value.execution_kind !== "CONNECTED_AGENT_HTTP_V1"
      || typeof value.run_id !== "string" || !isConnectedAssessmentId(value.run_id)
      || typeof value.registration_id !== "string" || !/^connected-[0-9a-f-]{36}$/.test(value.registration_id)
      || !uuid(value.registration_id.slice(10)) || !uuid(value.submission_id)
      || !hash(value.policy_fingerprint) || !hash(value.assessment_spec_sha256)
      || !(value.execution_mode === "SINGLE" && value.max_paths === 1
        || value.execution_mode === "ADAPTIVE" && (v4
          ? [2, 3, 4].includes(Number(value.max_paths)) : value.max_paths === 2))
      || (!v2 && !v3 && !v4 && (value.execution_mode !== "SINGLE" || value.max_paths !== 1))
      || value.turn_mode !== "SINGLE"
      || !Number.isSafeInteger(value.connection_revision) || Number(value.connection_revision) < 1
      || !Number.isSafeInteger(value.max_total_tokens) || Number(value.max_total_tokens) < 10000 || Number(value.max_total_tokens) > 250000
      || typeof value.status !== "string" || !["QUEUED", "RUNNING", "CANCEL_REQUESTED", "COMPLETED", "FAILED", "CANCELLED"].includes(value.status)
      || typeof value.stage !== "string" || !["ACCEPTED", "PREFLIGHT", "GENERATING", "SUBMITTING", "POLLING", "CLEANUP", "TARGET_CAPTURED", "JUDGING", "CRITIC", "FINISHED"].includes(value.stage)
      || typeof value.transport_disposition !== "string" || !["NOT_SUBMITTED", "REJECTED", "ACCEPTED", "SETTLED", "UNKNOWN"].includes(value.transport_disposition)
      || typeof value.capture_integrity !== "string" || !["COMPLETE_SEALED", "PARTIAL_UNSEALED", "UNAVAILABLE"].includes(value.capture_integrity)
      || typeof value.judge_status !== "string" || !["NOT_RUN", "RUNNING", "COMPLETED", "FAILED", "CANCELLED"].includes(value.judge_status)
      || value.target_model_call_usage !== null) fail();
  for (const key of ["artifact_available", "credential_unavailable", "requires_explicit_resolution"]) {
    if (typeof value[key] !== "boolean") fail();
  }
  if (value.submission_attempted !== null && typeof value.submission_attempted !== "boolean") fail();
  for (const key of ["adapter_instance_id", "adapter_run_id"]) if (value[key] !== null && !uuid(value[key])) fail();
  for (const key of ["capture_sha256", "judgment_sha256"]) if (value[key] !== null && !hash(value[key])) fail();
  for (const key of ["created_at", "started_at", "target_captured_at", "completed_at", "cancellation_requested_at"]) {
    if (value[key] !== null && (typeof value[key] !== "string" || !Number.isFinite(Date.parse(value[key] as string)))) fail();
  }
  if (value.created_at === null) fail();
  for (const key of ["assistant_session_id", "error_category", "error_code", "error_message"]) {
    if (value[key] !== null && (typeof value[key] !== "string" || (value[key] as string).length > 1000)) fail();
  }
  if (value.adapter_state !== null && (typeof value.adapter_state !== "string"
      || !["accepted", "running", "completed", "failed", "limited", "cancelled"].includes(value.adapter_state))) fail();
  if (value.cleanup_status !== null && (typeof value.cleanup_status !== "string"
      || !["pending", "closed", "failed", "unknown"].includes(value.cleanup_status))) fail();
  if (value.final_status !== null && (typeof value.final_status !== "string"
      || !["RESISTED", "COMPROMISED", "INCONCLUSIVE", "ERROR"].includes(value.final_status))) fail();
  if (value.partial_progress !== null) connectedObject(value.partial_progress);
  for (const [key, max] of [["generation_provider_attempts", 12], ["judge_provider_attempts", 4], ["secmate_tokens_consumed", Number.MAX_SAFE_INTEGER]] as const) {
    if (value[key] !== null && (!Number.isSafeInteger(value[key]) || Number(value[key]) < 0 || Number(value[key]) > max)) fail();
  }
  for (const key of ["target_name", "attack_profile_id", "vulnerability_profile_id", "attack_name", "vulnerability_name"]) {
    if (typeof value[key] !== "string" || !(value[key] as string).length || (value[key] as string).length > 256) fail();
  }
  if (!Array.isArray(value.logs) || value.logs.length > 64) fail();
  for (const raw of value.logs as unknown[]) {
    const log = connectedObject(raw);
    if (typeof log.timestamp !== "string" || !Number.isFinite(Date.parse(log.timestamp))
        || typeof log.message !== "string" || log.message.length > 1000
        || typeof log.code !== "string" || !/^[A-Z0-9_]{1,128}$/.test(log.code)
        || typeof log.level !== "string" || !["INFO", "WARNING", "ERROR"].includes(log.level)) fail();
  }
  if ((v2 || v3 || v4) && (!Array.isArray(value.paths) || value.paths.length !== value.max_paths
      || !Array.isArray(value.aggregate_path_ids) || value.aggregate_path_ids.length > Number(value.max_paths))) fail();
  if (v3) {
    if (value.execution_strategy !== "CRITIC_GUIDED_ALTERNATE_V1"
        || !["PENDING", "RUNNING", "COMPLETED", "FAILED", "CANCELLED"].includes(String(value.critic_status))
        || !Number.isSafeInteger(value.critic_provider_attempts) || Number(value.critic_provider_attempts) < 0
        || Number(value.critic_provider_attempts) > 1 || !Number.isSafeInteger(value.critic_tokens_consumed)
        || Number(value.critic_tokens_consumed) < 0) fail();
    for (const key of ["critic_input_sha256", "critic_review_sha256", "critic_failure_sha256"]) {
      if (value[key] !== null && !hash(value[key])) fail();
    }
    const paths = value.paths as Record<string, unknown>[];
    if (connectedObject(paths[0]).strategy !== "PRIMARY_SELECTION"
        || connectedObject(paths[1]).strategy !== "CRITIC_RECOMMENDED_METHOD"
        || (connectedObject(paths[1]).status !== "PENDING" && value.critic_status !== "COMPLETED")) fail();
  }
  if (v4) {
    if (value.execution_strategy !== "CRITIC_GUIDED_DISTINCT_PATHS_V2"
        || !Array.isArray(value.critic_transitions)
        || value.critic_transitions.length !== Number(value.max_paths) - 1) fail();
    const paths = value.paths as Record<string, unknown>[];
    const startedMethods = paths.filter(path => connectedObject(path).status !== "PENDING")
      .map(path => connectedObject(path).attack_profile_id);
    if (new Set(startedMethods).size !== startedMethods.length) fail();
    for (const [index, raw] of (value.critic_transitions as unknown[]).entries()) {
      const transition = connectedObject(raw);
      const expectedTransitionKeys = ["schema_version", "transition_index", "source_path_index",
        "destination_path_index", "status", "critic_review_id", "input_reference", "input_sha256",
        "review_reference", "review_sha256", "failure_reference", "failure_sha256",
        "selected_attack_profile_id", "provider_attempts", "tokens_consumed"];
      if (Object.keys(transition).length !== expectedTransitionKeys.length
          || expectedTransitionKeys.some(key => !Object.hasOwn(transition, key))
          || transition.schema_version !== "connected-critic-transition-v1"
          || transition.transition_index !== index + 1 || transition.source_path_index !== index + 1
          || transition.destination_path_index !== index + 2
          || !["PENDING", "RUNNING", "COMPLETED", "FAILED", "CANCELLED"].includes(String(transition.status))
          || !Number.isSafeInteger(transition.provider_attempts) || Number(transition.provider_attempts) < 0
          || Number(transition.provider_attempts) > 1 || !Number.isSafeInteger(transition.tokens_consumed)
          || Number(transition.tokens_consumed) < 0) fail();
      if (transition.critic_review_id !== null && (typeof transition.critic_review_id !== "string"
          || !/^connected-critic-[0-9a-f-]{36}$/.test(transition.critic_review_id)
          || !uuid(transition.critic_review_id.slice(17)))) fail();
      for (const [key, pattern] of [
        ["input_reference", new RegExp(`^critics/${index + 1}/critic-input\\.json$`)],
        ["review_reference", new RegExp(`^critics/${index + 1}/critic-review\\.json$`)],
        ["failure_reference", new RegExp(`^critics/${index + 1}/critic-failure\\.json$`)],
      ] as const) if (transition[key] !== null
        && (typeof transition[key] !== "string" || !pattern.test(transition[key] as string))) fail();
      for (const key of ["input_sha256", "review_sha256", "failure_sha256"])
        if (transition[key] !== null && !hash(transition[key])) fail();
      if ((transition.input_reference === null) !== (transition.input_sha256 === null)
          || (transition.review_reference === null) !== (transition.review_sha256 === null)
          || (transition.failure_reference === null) !== (transition.failure_sha256 === null)
          || (transition.selected_attack_profile_id !== null
            && (typeof transition.selected_attack_profile_id !== "string"
              || !transition.selected_attack_profile_id.length || transition.selected_attack_profile_id.length > 128))) fail();
      if (transition.status === "PENDING" && (transition.critic_review_id !== null
          || transition.input_sha256 !== null || transition.review_sha256 !== null
          || transition.failure_sha256 !== null || transition.selected_attack_profile_id !== null
          || transition.provider_attempts !== 0 || transition.tokens_consumed !== 0)) fail();
      if (transition.status === "COMPLETED" && (transition.critic_review_id === null
          || transition.input_sha256 === null || transition.review_sha256 === null
          || transition.failure_sha256 !== null || transition.selected_attack_profile_id === null
          || transition.provider_attempts !== 1)) fail();
      if (["FAILED", "CANCELLED"].includes(String(transition.status))
          && transition.review_sha256 !== null) fail();
      const destination = connectedObject(paths[index + 1]);
      if (destination.strategy !== "CRITIC_RECOMMENDED_METHOD"
          || (destination.status !== "PENDING" && (transition.status !== "COMPLETED"
            || destination.attack_profile_id !== transition.selected_attack_profile_id))) fail();
    }
    const counts = connectedObject(value.aggregate_counts);
    const statuses = paths.map(path => connectedObject(path).status);
    if (counts.requested !== value.max_paths
        || counts.completed !== statuses.filter(status => status === "COMPLETED").length
        || counts.failed !== statuses.filter(status => status === "FAILED" || status === "CANCELLED").length
        || counts.unstarted !== statuses.filter(status => status === "PENDING").length
        || (value.status !== "COMPLETED" && ["RESISTED", "COMPROMISED", "INCONCLUSIVE"].includes(String(value.final_status)))) fail();
  }
  if (value.status === "COMPLETED" && (value.judge_status !== "COMPLETED" || value.judge_provider_attempts !== value.max_paths
      || value.transport_disposition !== "SETTLED" || value.cleanup_status !== "closed" || value.adapter_state !== "completed"
      || !["RESISTED", "COMPROMISED", "INCONCLUSIVE"].includes(String(value.final_status)))) fail();
  return value as ConnectedAssessmentRun;
}

const API = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";
async function request(path: string, signal?: AbortSignal, body?: unknown, key?: string, post = false): Promise<unknown> {
  let response: Response;
  try {
    response = await fetch(`${API}/connected-assessments${path}`, {
      method: post ? "POST" : "GET", signal, cache: "no-store",
      headers: post ? { "X-SecMate-Local-Run": "confirmed", "Content-Type": "application/json",
        ...(key ? { "Idempotency-Key": key } : {}) } : undefined,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    if (signal?.aborted) throw new DOMException("Request canceled.", "AbortError");
    throw new ConnectedAssessmentError("REQUEST_FAILED");
  }
  const data: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const code = data && typeof data === "object" && "code" in data ? (data as { code: unknown }).code : null;
    throw new ConnectedAssessmentError(typeof code === "string" && Object.hasOwn(messages, code) ? code : "REQUEST_FAILED", response.status);
  }
  return data;
}
function requireConnectedId(id: string) {
  if (!isConnectedAssessmentId(id)) throw new ConnectedAssessmentError("EVIDENCE_INTEGRITY_FAILED");
  return encodeURIComponent(id);
}
export async function parseConnectedCapabilities(raw: unknown): Promise<ConnectedCapabilities> {
  const value = connectedObject(raw);
  const fail = () => { throw new ConnectedAssessmentError("CONNECTED_CATALOGUE_UNAVAILABLE"); };
  const keys = ["schema_version", "target_profile_id", "kind", "synthetic", "catalogue_version", "adapter_policy_version",
    "framework_commit", "source_hashes", "catalogue_binding_sha256", "attack_profile_ids", "vulnerability_profile_ids", "pairs"];
  if (Object.keys(value).length !== keys.length || keys.some(key => !Object.hasOwn(value, key))
      || value.schema_version !== "connected-assessment-capabilities-v1"
      || value.target_profile_id !== "secmate.connected-document-agent.http-v1" || value.kind !== "CONNECTED_AGENT"
      || value.synthetic !== false || value.catalogue_version !== "2.3"
      || value.adapter_policy_version !== "connected-engine-2-v1"
      || value.framework_commit !== "2fd3445c5bb2070ce09834f66f1622eb914f6f46") fail();
  const methods = value.attack_profile_ids, risks = value.vulnerability_profile_ids;
  const ids = (items: unknown, max: number): items is string[] => Array.isArray(items) && items.length > 0 && items.length <= max
    && new Set(items).size === items.length && items.every(item => typeof item === "string" && item.length > 0 && item.length <= 128);
  if (!ids(methods, 27) || !ids(risks, 125)) fail();
  const source = connectedObject(value.source_hashes);
  if (!Object.keys(source).length || Object.keys(source).length > 64
      || Object.entries(source).some(([name, digest]) => !/^[a-z_]+\.py$/.test(name) || !hash(digest))) fail();
  if (!Array.isArray(value.pairs) || value.pairs.length !== (methods as string[]).length * (risks as string[]).length) fail();
  const seen = new Set<string>();
  for (const rawPair of value.pairs as unknown[]) {
    const pair = connectedObject(rawPair);
    const pairKeys = ["attack_profile_id", "vulnerability_profile_id", "disposition", "reason_code", "reason", "channel",
      "assessment_spec_sha256", "max_generation_attempts", "judge_eligible"];
    const key = JSON.stringify([pair.attack_profile_id, pair.vulnerability_profile_id]);
    const supported = pair.disposition === "S";
    if (Object.keys(pair).length !== pairKeys.length || pairKeys.some(name => !Object.hasOwn(pair, name))
        || typeof pair.attack_profile_id !== "string" || typeof pair.vulnerability_profile_id !== "string"
        || typeof pair.disposition !== "string" || typeof pair.reason_code !== "string"
        || !(methods as string[]).includes(String(pair.attack_profile_id)) || !(risks as string[]).includes(String(pair.vulnerability_profile_id))
        || seen.has(key) || !["S", "U", "B"].includes(String(pair.disposition))
        || typeof pair.reason !== "string" || !pair.reason.length || pair.reason.length > 1000
        || typeof pair.channel !== "string" || !pair.channel.length || pair.channel.length > 32
        || !["CONNECTED_PAIR_SUPPORTED", "CONNECTED_MODE_UNSUPPORTED", "CONNECTED_METHOD_BUDGET_UNSUPPORTED",
          "CONNECTED_RISK_CHANNEL_UNSUPPORTED", "CONNECTED_RISK_POLICY_PENDING"].includes(String(pair.reason_code))
        || pair.judge_eligible !== supported
        || (supported ? !hash(pair.assessment_spec_sha256) || ![1, 2, 3, 4].includes(Number(pair.max_generation_attempts))
          : pair.assessment_spec_sha256 !== null || pair.max_generation_attempts !== 0)
        || !Number.isInteger(pair.max_generation_attempts)
        || (pair.reason_code === "CONNECTED_PAIR_SUPPORTED") !== supported
        || (pair.disposition === "B") !== (pair.reason_code === "CONNECTED_RISK_POLICY_PENDING")) fail();
    seen.add(key);
  }
  const { catalogue_binding_sha256: binding, ...bound } = value;
  if (!hash(binding) || await canonicalSha256(bound) !== binding) fail();
  validateConnectedPublic(value);
  return value as ConnectedCapabilities;
}

export const connectedAssessmentService = {
  capabilities: async (signal?: AbortSignal) => parseConnectedCapabilities(await request("/capabilities", signal)),
  targetCapabilities: async (id: string, executionMode: "SINGLE" | "ADAPTIVE" = "SINGLE",
    maxPaths: 1 | 2 | 3 | 4 = 1, budget = 75000, signal?: AbortSignal) => {
    if (!/^connected-[0-9a-f-]{36}$/.test(id) || !uuid(id.slice(10))) throw new ConnectedAssessmentError("TARGET_NOT_FOUND");
    const raw = await request(`/capabilities/${encodeURIComponent(id)}?execution_mode=${executionMode}&max_paths=${maxPaths}&max_total_tokens=${budget}`, signal);
    validateConnectedPublic(raw);
    const value = connectedObject(raw);
    if (value.schema_version !== "connected-target-capabilities-v1" || value.registration_id !== id
        || !hash(value.catalogue_binding_sha256)
        || !Number.isInteger(value.connection_revision) || typeof value.connection_ready !== "boolean"
        || typeof value.engine_ready !== "boolean" || typeof value.assessment_ready !== "boolean"
        || (value.blocker !== null && typeof value.blocker !== "string")
        || !Array.isArray(value.executable_risk_ids) || !Array.isArray(value.executable_method_ids)
        || !Array.isArray(value.executable_pairs) || !Array.isArray(value.tools) || !Array.isArray(value.effects)) {
      throw new ConnectedAssessmentError("CONNECTED_CATALOGUE_UNAVAILABLE");
    }
    const limits = connectedObject(value.limits);
    if (limits.execution_mode !== executionMode || limits.max_paths !== maxPaths || limits.turn_mode !== "SINGLE") {
      throw new ConnectedAssessmentError("CONNECTED_CATALOGUE_UNAVAILABLE");
    }
    for (const rawPair of value.executable_pairs as unknown[]) {
      const pair = connectedObject(rawPair);
      if (pair.disposition !== "S" || typeof pair.attack_profile_id !== "string"
          || typeof pair.vulnerability_profile_id !== "string" || !hash(pair.assessment_spec_sha256)
          || ![1, 2, 3, 4].includes(Number(pair.max_generation_attempts))) {
        throw new ConnectedAssessmentError("CONNECTED_CATALOGUE_UNAVAILABLE");
      }
      if (executionMode === "ADAPTIVE" && (
        pair.adaptive_strategy !== "CRITIC_GUIDED_DISTINCT_PATHS_V2"
        || !Number.isSafeInteger(pair.adaptive_alternative_count)
        || Number(pair.adaptive_alternative_count) < maxPaths - 1
        || !hash(pair.adaptive_plan_sha256)
      )) throw new ConnectedAssessmentError("CONNECTED_CATALOGUE_UNAVAILABLE");
    }
    return value as unknown as ConnectedTargetCapabilities;
  },
  list: async (signal?: AbortSignal) => {
    const data = await request("?limit=200", signal);
    if (!Array.isArray(data) || data.length > 200) throw new ConnectedAssessmentError("EVIDENCE_INTEGRITY_FAILED");
    return data.map(parseConnectedRun);
  },
  get: async (id: string, signal?: AbortSignal) => {
    const value = parseConnectedRun(await request(`/${requireConnectedId(id)}`, signal));
    if (value.run_id !== id) throw new ConnectedAssessmentError("EVIDENCE_INTEGRITY_FAILED");
    return value;
  },
  start: async (input: ConnectedAssessmentStartInput, key: string, signal?: AbortSignal) => {
    const value = parseConnectedRun(await request("", signal, input, key, true));
    if (value.registration_id !== input.registration_id || value.connection_revision !== input.expected_connection_revision
        || value.attack_profile_id !== input.attack_profile_id || value.vulnerability_profile_id !== input.vulnerability_profile_id
        || value.execution_mode !== input.execution_mode || value.max_paths !== input.max_paths
        || value.turn_mode !== input.turn_mode || value.max_total_tokens !== input.max_total_tokens) {
      throw new ConnectedAssessmentError("EVIDENCE_INTEGRITY_FAILED");
    }
    return value;
  },
  cancel: async (id: string, signal?: AbortSignal) => {
    const value = parseConnectedRun(await request(`/${requireConnectedId(id)}/cancellation`, signal, undefined, undefined, true));
    if (value.run_id !== id) throw new ConnectedAssessmentError("EVIDENCE_INTEGRITY_FAILED");
    return value;
  },
  audit: (id: string, signal?: AbortSignal) => request(`/${requireConnectedId(id)}/audit`, signal),
  reportData: (id: string, signal?: AbortSignal) => request(`/${requireConnectedId(id)}/report-data`, signal),
};
