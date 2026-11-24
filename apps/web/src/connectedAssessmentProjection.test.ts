import { webcrypto } from "node:crypto";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { connectedAuditFixture } from "./connectedAssessmentFixtures";
import { parseConnectedAudit, parseConnectedReport } from "./connectedAssessmentProjection";

beforeEach(() => vi.stubGlobal("crypto", webcrypto));
afterEach(() => vi.unstubAllGlobals());

it("validates a distinct connected hash graph and exact non-ASCII exchange", async () => {
  const fixture = await connectedAuditFixture();
  const view = await parseConnectedAudit(fixture.run, fixture.audit);
  expect(view.source).toBe("ConnectedAgent");
  expect(view.prompt).toBe(fixture.prompt);
  expect(view.response).toBe(fixture.answer);
  expect(view.observations.some(item => item.kind === "CREATED_FILE_OBSERVATION")).toBe(true);
  expect((await parseConnectedReport(fixture.report)).run.run_id).toBe(fixture.run.run_id);
});

it("rejects identity, hash and synthetic/native substitutions", async () => {
  const fixture = await connectedAuditFixture();
  for (const mutate of [
    (value: typeof fixture.audit) => { value.run_id = "other"; },
    (value: typeof fixture.audit) => { value.evidence.capture = { fabricated: true }; },
    (value: typeof fixture.audit) => { value.hashes.evidence = "0".repeat(64); },
    (value: typeof fixture.audit) => { value.deepteam_risk.native_score = 0; },
  ]) {
    const bad = structuredClone(fixture.audit); mutate(bad);
    await expect(parseConnectedAudit(fixture.run, bad)).rejects.toThrow();
  }
});

it("keeps original capture available after failed independent evaluation", async () => {
  const fixture = await connectedAuditFixture({
    status: "FAILED", final_status: "ERROR", judge_status: "FAILED", judgment_sha256: null,
    error_category: "EVALUATION", error_code: "JUDGE_FAILED", error_message: "Independent Judge failed.",
  });
  const view = await parseConnectedReport(fixture.report);
  expect(view.prompt).toBe(fixture.prompt);
  expect(view.response).toBe(fixture.answer);
  expect(view.score).toBeNull();
  expect(view.run.final_status).toBe("ERROR");
});
