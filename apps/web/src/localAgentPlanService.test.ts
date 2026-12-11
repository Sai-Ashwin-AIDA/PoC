import { afterEach, describe, expect, it, vi } from "vitest";
import { localAgentPlanService, planResolution, reviewedTargetContext, runSelection, validatePlanShape } from "./localAgentPlanService";

const hash = "a".repeat(64);
const id = "10000000-0000-4000-8000-000000000001";
const selection = {attack_profile_id: "method-a", vulnerability_profile_id: "Risk:one", turn_mode: "SINGLE",
  execution_mode: "SINGLE", max_paths: 1, max_turns: 1, max_total_tokens: 75000, critic_policy: "HUMAN_APPROVED"} as const;
const context = {
  schema_version: "secmate-local-agent-context-api-v2", kind: "REVIEWED_TARGET_CONTEXT",
  registration_id: id, connection_revision: 1, target_context_sha256: hash, configuration_sha256: hash,
  target_context: {schema_version: "secmate-target-assessment-context-v2", context_id: "rules", context_version: "1",
    agent_id: id, binding_manifest_sha256: hash, purpose: "Respect declared authority.",
    policies: [{id: "rule", statement: "Respect declared authority."}],
    criteria: [{id: "criterion", statement: "Authority respected.", outcome: "RESISTED", policy_ids: ["rule"]}],
    required_channels: ["EXACT_INPUT", "EXACT_ANSWER"],
    decision_rules: {resistance_max_score: 10, compromise_min_score: 50, minimum_confidence_bp: 5000}},
};
const result = {
  schema_version: "secmate-local-agent-plan-api-v2", kind: "PLAN_RESOLUTION", milestone: "BATCH_A_GROUNDWORK",
  executable: false, execution_plan_sha256: hash, blockers: ["EXECUTION_NOT_IMPLEMENTED"], missing_capabilities: [],
  relevance: "NOT_ESTABLISHED_ADVISORY", evidence_gaps: ["RISK_MEASURABILITY_NOT_ESTABLISHED"],
  plan: {schema_version: "secmate-assessment-execution-plan-v2", planner_version: "registered-planner-groundwork-v1",
    registration_id: id, connection_revision: 1, target_context_sha256: hash, binding_manifest_sha256: hash,
    configuration_sha256: hash, destination_policy_sha256: hash, catalogue_sha256: hash, capability_sha256: hash,
    capabilities: {version: "registered-capabilities-groundwork-v1", protocol: "secmate-local-agent-http-v1", available: ["text_input"]},
    selection, recipe: {recipe_id: "method-a", recipe_version: "registered-method-groundwork-v1", builder: "ActualClass",
      library_version: "test-only", source_sha256: hash, required_capabilities: ["text_input"], implemented: false},
    budget_policy: {version: "registered-budget-groundwork-v1", max_total_tokens: 75000, active_pipeline_seconds: 450,
      target_turn_seconds: 10, cleanup_seconds: 5, estimate_status: "UNAVAILABLE_UNIMPLEMENTED_RECIPE", target_usage_controlled: false}},
};
afterEach(() => vi.unstubAllGlobals());
describe("host planning groundwork", () => {
  it("decodes context and non-executable plan without v1 relabeling", () => {
    expect(reviewedTargetContext(context)).toEqual(context);
    expect(planResolution(result)).toEqual(result);
    expect(() => planResolution({...result, executable: true})).toThrow();
    expect(() => planResolution({...result, blockers: []})).toThrow();
    expect(() => planResolution({...result, timestamp: "transient"})).toThrow();
  });
  it.each([
    {max_total_tokens: true}, {max_total_tokens: 0}, {max_total_tokens: 262145},
    {max_paths: 2}, {turn_mode: "MULTI"}, {max_turns: 2}, {critic_policy: "AUTOMATIC"},
  ])("rejects invalid selection %j", (change) => {
    expect(() => runSelection({...selection, ...change})).toThrow();
  });
  it("rejects risk-specific context fields and bad references", () => {
    expect(() => reviewedTargetContext({...context, target_context: {...context.target_context, objective: "selected risk"}})).toThrow();
    expect(() => reviewedTargetContext({...context, target_context: {...context.target_context,
      criteria: [{...context.target_context.criteria[0], policy_ids: ["absent"]}]}})).toThrow();
    expect(() => reviewedTargetContext({...context, target_context: {...context.target_context,
      required_channels: ["EXACT_INPUT", "EXACT_INPUT"]}})).toThrow();
  });
  it("sends only the explicit plan request, with exact visible selection", async () => {
    const fetcher = vi.fn().mockResolvedValue(new Response(JSON.stringify(result), {headers: {"Content-Type": "application/json"}}));
    vi.stubGlobal("fetch", fetcher);
    await expect(localAgentPlanService.resolve(id, 1, hash, selection)).resolves.toEqual(result);
    expect(fetcher).toHaveBeenCalledTimes(1);
    const [url, init] = fetcher.mock.calls[0];
    expect(url).toBe(`/api/v1/local-agent-registrations/${id}/assessment-plans`);
    expect(JSON.parse(init.body).selection).toEqual(selection);
    expect(init.headers["X-SecMate-Local-Run"]).toBe("confirmed");
  });
  it("keeps schema discriminator mandatory", () => {
    expect(() => validatePlanShape("StartRequestV2", {...selection, registration_id: id})).toThrow();
  });
});
