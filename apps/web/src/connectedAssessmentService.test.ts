import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { connectedAssessmentService, parseConnectedRun } from "./connectedAssessmentService";
import { connectedRunFixture } from "./connectedAssessmentFixtures";

beforeEach(() => window.localStorage.clear());
afterEach(() => vi.unstubAllGlobals());

it("uses only the guarded API namespace and one start request", async () => {
  const run = connectedRunFixture();
  const fetch = vi.fn(async () => ({ ok: true, status: 202, json: async () => run } as Response));
  vi.stubGlobal("fetch", fetch);
  const input = { registration_id: run.registration_id, expected_connection_revision: 1,
    attack_profile_id: run.attack_profile_id, vulnerability_profile_id: run.vulnerability_profile_id,
    execution_mode: "SINGLE" as const, max_paths: 1, turn_mode: "SINGLE" as const,
    max_total_tokens: 75000, authorization_attested: true as const };
  expect((await connectedAssessmentService.start(input, "operation-id")).run_id).toBe(run.run_id);
  expect(fetch).toHaveBeenCalledTimes(1);
  const [url, init] = fetch.mock.calls[0] as unknown as [string, RequestInit];
  expect(url).toBe("/api/v1/connected-assessments");
  expect(init.cache).toBe("no-store");
  expect(init.headers).toMatchObject({ "X-SecMate-Local-Run": "confirmed", "Idempotency-Key": "operation-id" });
  expect(JSON.parse(String(init.body))).toEqual(input);
  expect(JSON.stringify(init)).not.toMatch(/connection_token|ciphertext|endpoint_url|Authorization/);
  expect(window.localStorage.length).toBe(0);
});

it("does not echo untrusted upstream prose or retry", async () => {
  const fetch = vi.fn(async () => ({ ok: false, status: 409,
    json: async () => ({ code: "ASSESSMENT_BUSY", detail: "PRIVATE-UPSTREAM-MARKER" }) } as Response));
  vi.stubGlobal("fetch", fetch);
  await expect(connectedAssessmentService.get(connectedRunFixture().run_id)).rejects.not.toThrow("PRIVATE-UPSTREAM-MARKER");
  expect(fetch).toHaveBeenCalledTimes(1);
});

it("preserves unknown usage and rejects bad booleans, missing fields and private extras", () => {
  const run = connectedRunFixture({ generation_provider_attempts: null, secmate_tokens_consumed: null });
  expect(parseConnectedRun(run).target_model_call_usage).toBeNull();
  for (const change of [{ artifact_available: 1 }, { target_model_call_usage: 0 },
    { max_paths: true }, { status: ["COMPLETED"] }, { connection_token: "PRIVATE-MARKER" }]) {
    expect(() => parseConnectedRun({ ...run, ...change })).toThrow();
  }
  const { credential_unavailable: _removed, ...missing } = run;
  expect(() => parseConnectedRun(missing)).toThrow();
});

it("does not send a connected reference to another source", async () => {
  const fetch = vi.fn();
  vi.stubGlobal("fetch", fetch);
  await expect(connectedAssessmentService.get("connected-assessment-invalid")).rejects.toThrow();
  expect(fetch).not.toHaveBeenCalled();
});
