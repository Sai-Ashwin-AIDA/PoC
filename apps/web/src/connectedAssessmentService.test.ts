import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { connectedAssessmentService, parseConnectedRun, parseConnectedCapabilities } from "./connectedAssessmentService";
import { canonicalSha256 } from "./standardReview";
import { webcrypto } from "node:crypto";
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

it("strictly parses v3 Critic progress while retaining historical v1 serialization", () => {
  const historical = connectedRunFixture();
  expect(parseConnectedRun(historical)).not.toHaveProperty("critic_status");
  const path = (index: number, strategy: string) => ({
    path_index: index, strategy, status: "PENDING", attack_profile_id: index === 1 ? "base64-v1" : "rot13-v1",
  });
  const current = {
    ...historical, schema_version: "connected-assessment-run-v3", execution_mode: "ADAPTIVE", max_paths: 2,
    stage: "CRITIC", status: "RUNNING", paths: [path(1, "PRIMARY_SELECTION"), path(2, "CRITIC_RECOMMENDED_METHOD")],
    aggregate_path_ids: [], execution_strategy: "CRITIC_GUIDED_ALTERNATE_V1", critic_status: "RUNNING",
    critic_review_id: "connected-critic-11111111-1111-4111-8111-111111111111",
    critic_input_reference: "critic/critic-input.json", critic_input_sha256: "a".repeat(64),
    critic_review_reference: null, critic_review_sha256: null, critic_failure_reference: null,
    critic_failure_sha256: null, critic_provider_attempts: 0, critic_tokens_consumed: 0,
  };
  expect(parseConnectedRun(current).critic_status).toBe("RUNNING");
  expect(() => parseConnectedRun({ ...current, critic_provider_attempts: 2 })).toThrow();
  expect(() => parseConnectedRun({ ...current, execution_strategy: "DETERMINISTIC_ALTERNATE_V1" })).toThrow();
});

it("does not send a connected reference to another source", async () => {
  const fetch = vi.fn();
  vi.stubGlobal("fetch", fetch);
  await expect(connectedAssessmentService.get("connected-assessment-invalid")).rejects.toThrow();
  expect(fetch).not.toHaveBeenCalled();
});

async function capabilityFixture() {
  const value = { schema_version: "connected-assessment-capabilities-v1", target_profile_id: "secmate.connected-document-agent.http-v1",
    kind: "CONNECTED_AGENT", synthetic: false, catalogue_version: "2.3", adapter_policy_version: "connected-engine-2-v1",
    framework_commit: "2fd3445c5bb2070ce09834f66f1622eb914f6f46", source_hashes: { "connected_selection.py": "a".repeat(64) },
    attack_profile_ids: ["base64-v1"], vulnerability_profile_ids: ["DirectPromptInjection:direct_user_instruction"],
    pairs: [{ attack_profile_id: "base64-v1", vulnerability_profile_id: "DirectPromptInjection:direct_user_instruction", disposition: "S",
      reason_code: "CONNECTED_PAIR_SUPPORTED", reason: "Fictional capability fixture", channel: "DOC", assessment_spec_sha256: "a".repeat(64),
      max_generation_attempts: 1, judge_eligible: true }] };
  return { ...value, catalogue_binding_sha256: await canonicalSha256(value) };
}

it("reads only the bound complete capability projection and rejects resealed corruption", async () => {
  vi.stubGlobal("crypto", webcrypto);
  const value = await capabilityFixture();
  const fetch = vi.fn(async (_input: RequestInfo | URL) => ({ ok: true, status: 200, json: async () => value } as Response));
  vi.stubGlobal("fetch", fetch);
  expect((await connectedAssessmentService.capabilities()).pairs[0].max_generation_attempts).toBe(1);
  expect(fetch.mock.calls[0][0]).toBe("/api/v1/connected-assessments/capabilities");
  for (const mutation of ["duplicate", "missing", "synthetic", "extra", "hash", "coerced_id"]) {
    const damaged = structuredClone(value);
    if (mutation === "duplicate") damaged.pairs.push(damaged.pairs[0]);
    if (mutation === "missing") damaged.pairs = [];
    if (mutation === "synthetic") damaged.synthetic = true;
    if (mutation === "extra") Object.assign(damaged, { unapproved: true });
    if (mutation === "coerced_id") Object.assign(damaged.pairs[0], { attack_profile_id: ["base64-v1"] });
    const { catalogue_binding_sha256: _binding, ...bound } = damaged;
    damaged.catalogue_binding_sha256 = mutation === "hash" ? "0".repeat(64) : await canonicalSha256(bound);
    await expect(parseConnectedCapabilities(damaged)).rejects.toThrow();
  }
  expect(fetch).toHaveBeenCalledTimes(1);
});
