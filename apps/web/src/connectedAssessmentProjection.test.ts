import { webcrypto } from "node:crypto";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { connectedAuditFixture, connectedAuditV2Fixture as phase4Fixture } from "./connectedAssessmentFixtures";
import { parseConnectedAudit, parseConnectedReport } from "./connectedAssessmentProjection";
import { canonicalJson, sha256Text } from "./standardReview";
import { connectedObject } from "./connectedAssessmentService";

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

// Fictional browser-reader fixture; native execution is tested in worker Python.

it("reads v2 native completion and callback witnesses while keeping v1 readable", async () => {
  const fixture = await phase4Fixture();
  expect((await parseConnectedAudit(fixture.run, fixture.audit)).prompt).toBe(fixture.final);
  expect((await parseConnectedReport(fixture.report)).response).toBe(fixture.answer);
});

it("rejects resealed missing method completion, wrong callback, and unknown v2 fields", async () => {
  for (const mutate of [
    (f: Awaited<ReturnType<typeof phase4Fixture>>) => { f.generation.method_enhancement_performed = false; },
    (f: Awaited<ReturnType<typeof phase4Fixture>>) => { f.generation.callback_input_sha256 = "0".repeat(64); },
    (f: Awaited<ReturnType<typeof phase4Fixture>>) => { connectedObject(f.capture.normalized_returned_turn).content_sha256 = "0".repeat(64); },
    (f: Awaited<ReturnType<typeof phase4Fixture>>) => { f.capture.extra = true; },
    (f: Awaited<ReturnType<typeof phase4Fixture>>) => { f.capture.schema_version = "connected-target-capture-v3"; },
  ]) {
    const fixture = await phase4Fixture();
    mutate(fixture);
    await fixture.reseal();
    await expect(parseConnectedAudit(fixture.run, fixture.audit)).rejects.toThrow();
  }
});
