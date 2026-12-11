import { describe, expect, it, vi } from "vitest";
import vectors from "../../../contracts/secmate-local-agent-http-v2/fixtures/conformance.json";
import { validateV2Shape, v2DefinitionNames } from "./localAgentV2Contracts";

const budget = {max_total_tokens: 262144, max_provider_calls: 64, max_active_seconds: 450,
  max_target_invocations: 32, max_sessions: 16, max_branch_operations: 16, max_evidence_bytes: 128 * 1024 * 1024};
describe("B1 dormant v2 schema decoding", () => {
  it.each(vectors.cases)("decodes exported producer $name shape without side effects", ({name, value}) => {
    const fetcher = vi.spyOn(globalThis, "fetch");
    expect(validateV2Shape(name, value)).toEqual(value);
    expect(fetcher).not.toHaveBeenCalled();
    expect(() => validateV2Shape(name, {...value, unreviewed_field: "not accepted"})).toThrow();
    fetcher.mockRestore();
  });
  it("shares host and wire definitions, not the groundwork singleton", () => {
    expect(v2DefinitionNames()).toContain("Assessment");
    expect(v2DefinitionNames()).toContain("BranchRequest");
    expect(v2DefinitionNames()).toContain("ContinueRequest");
    expect(() => validateV2Shape("Unknown", {})).toThrow();
  });
  it.each([
    ["max_total_tokens", 262144], ["max_provider_calls", 64], ["max_active_seconds", 450],
    ["max_target_invocations", 32], ["max_sessions", 16], ["max_branch_operations", 16],
    ["max_evidence_bytes", 128 * 1024 * 1024],
  ] as const)("enforces %s boundary and strict count type", (key, ceiling) => {
    expect(validateV2Shape("BudgetSelection", {...budget, [key]: ceiling})).toBeTruthy();
    expect(validateV2Shape("BudgetSelection", {...budget, [key]: key === "max_branch_operations" ? 0 : 1})).toBeTruthy();
    for (const invalid of [ceiling + 1, -1, true, "1", null, 1.5]) {
      expect(() => validateV2Shape("BudgetSelection", {...budget, [key]: invalid})).toThrow();
    }
  });
  it("does not treat multiple open sessions as concurrent-turn permission", () => {
    const metadata = vectors.cases.find(item => item.name === "MetadataV2")!.value as {limits: Record<string, unknown>};
    expect(validateV2Shape("AdapterLimits", {...metadata.limits, max_sessions_per_owner: 8, max_active_turns: 1})).toBeTruthy();
    for (const invalid of [true, 2, 0, "1"]) {
      expect(() => validateV2Shape("AdapterLimits", {...metadata.limits, max_active_turns: invalid})).toThrow();
    }
  });
});
