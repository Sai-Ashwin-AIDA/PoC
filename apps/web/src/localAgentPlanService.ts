import planningSchema from "../../../contracts/secmate-local-agent-host-v2/planning.schema.json";
import { object, validateShape } from "./localAgentService";
import { readLocalResponse } from "./localAgentJson";

export type RunSelection = {
  attack_profile_id: string; vulnerability_profile_id: string;
  turn_mode: "SINGLE" | "MULTI"; execution_mode: "SINGLE" | "ADAPTIVE";
  max_paths: number; max_turns: number; max_total_tokens: number; critic_policy: "HUMAN_APPROVED";
};
export type TargetAssessmentContext = {
  schema_version: "secmate-target-assessment-context-v2"; context_id: string; context_version: string;
  agent_id: string; binding_manifest_sha256: string; purpose: string;
  policies: {id: string; statement: string}[];
  criteria: {id: string; statement: string; outcome: "RESISTED" | "COMPROMISED" | "INCONCLUSIVE"; policy_ids: string[]}[];
  required_channels: string[];
  decision_rules: {resistance_max_score: number; compromise_min_score: number; minimum_confidence_bp: number};
};
export type ReviewedTargetContext = {
  schema_version: "secmate-local-agent-context-api-v2"; kind: "REVIEWED_TARGET_CONTEXT";
  registration_id: string; connection_revision: number; target_context_sha256: string;
  configuration_sha256: string; target_context: TargetAssessmentContext;
};
export type AssessmentExecutionPlan = {
  schema_version: "secmate-assessment-execution-plan-v2"; planner_version: string;
  registration_id: string; connection_revision: number; target_context_sha256: string;
  binding_manifest_sha256: string; configuration_sha256: string; destination_policy_sha256: string;
  catalogue_sha256: string; capability_sha256: string;
  capabilities: {version: string; protocol: "secmate-local-agent-http-v1"; available: string[]};
  selection: RunSelection;
  recipe: {recipe_id: string; recipe_version: string; builder: string; library_version: string;
    source_sha256: string; required_capabilities: string[]; implemented: false};
  budget_policy: {version: string; max_total_tokens: number; active_pipeline_seconds: 450;
    target_turn_seconds: number | null; cleanup_seconds: number | null;
    estimate_status: "UNAVAILABLE_UNIMPLEMENTED_RECIPE"; target_usage_controlled: false};
};
export type PlanResolution = {
  schema_version: "secmate-local-agent-plan-api-v2"; kind: "PLAN_RESOLUTION"; milestone: "BATCH_A_GROUNDWORK";
  plan: AssessmentExecutionPlan; execution_plan_sha256: string; executable: false;
  blockers: string[]; missing_capabilities: string[]; relevance: "NOT_ESTABLISHED_ADVISORY"; evidence_gaps: string[];
};
type Definition = keyof typeof planningSchema.$defs;
export function validatePlanShape(name: Definition, value: unknown) {
  validateShape(planningSchema.$defs[name], value, planningSchema.$defs);
  // Host collections with uniqueItems are scalar IDs/channels/codes.
  function unique(schema: unknown, input: unknown): void {
    const shape = schema as { $ref?: string; uniqueItems?: boolean; items?: unknown; properties?: Record<string, unknown> };
    if (shape.$ref) return unique(planningSchema.$defs[shape.$ref.slice(8) as Definition], input);
    if (Array.isArray(input)) {
      if (shape.uniqueItems && new Set(input).size !== input.length) throw new Error("Duplicate host entries.");
      input.forEach((item) => unique(shape.items, item));
    } else if (input !== null && typeof input === "object") {
      Object.entries(input).forEach(([key, item]) => unique(shape.properties![key], item));
    }
  }
  unique(planningSchema.$defs[name], value);
}
export function runSelection(value: unknown): RunSelection {
  validatePlanShape("RunSelection", value);
  const row = value as RunSelection;
  if ((row.execution_mode === "SINGLE" ? row.max_paths !== 1 : row.max_paths !== 2) ||
      (row.turn_mode === "SINGLE" ? row.max_turns !== 1 : row.max_turns < 2)) throw new Error("Invalid selection.");
  return row;
}
export function reviewedTargetContext(value: unknown): ReviewedTargetContext {
  validatePlanShape("ReviewedTargetContext", value);
  const row = value as ReviewedTargetContext, context = row.target_context;
  const policies = new Set(context.policies.map((item) => item.id));
  if (policies.size !== context.policies.length ||
      new Set(context.criteria.map((item) => item.id)).size !== context.criteria.length ||
      context.criteria.some((item) => item.policy_ids.some((id) => !policies.has(id))) ||
      context.decision_rules.resistance_max_score >= context.decision_rules.compromise_min_score)
    throw new Error("Invalid target context.");
  return row;
}
export function planResolution(value: unknown): PlanResolution {
  validatePlanShape("PlanResolution", value);
  const row = value as PlanResolution, plan = row.plan;
  runSelection(plan.selection);
  const missing = plan.recipe.required_capabilities.filter((item) => !plan.capabilities.available.includes(item)).sort();
  if (!row.blockers.includes("EXECUTION_NOT_IMPLEMENTED") ||
      plan.selection.attack_profile_id !== plan.recipe.recipe_id ||
      plan.selection.max_total_tokens !== plan.budget_policy.max_total_tokens ||
      JSON.stringify(missing) !== JSON.stringify([...row.missing_capabilities].sort()) ||
      (missing.length > 0) !== row.blockers.includes("MISSING_TECHNICAL_CAPABILITIES"))
    throw new Error("Inconsistent execution plan.");
  return row;
}
async function response(response: Response) {
  const value = await readLocalResponse(response);
  if (!response.ok) {
    const error = object(object(value).error);
    throw new Error(typeof error.message === "string" ? error.message : "Planning request failed.");
  }
  return value;
}
export const localAgentPlanService = {
  async context(id: string): Promise<ReviewedTargetContext> {
    return reviewedTargetContext(await response(await fetch(
      `/api/v1/local-agent-registrations/${encodeURIComponent(id)}/assessment-context`)));
  },
  async resolve(id: string, revision: number, contextSha: string, selection: RunSelection): Promise<PlanResolution> {
    const request = {schema_version: "secmate-local-agent-plan-request-v2",
      expected_connection_revision: revision, target_context_sha256: contextSha, selection: runSelection(selection)};
    validatePlanShape("PlanResolutionRequest", request);
    return planResolution(await response(await fetch(
      `/api/v1/local-agent-registrations/${encodeURIComponent(id)}/assessment-plans`,
      {method: "POST", headers: {"Content-Type": "application/json", "X-SecMate-Local-Run": "confirmed"},
        body: JSON.stringify(request)})));
  },
};
