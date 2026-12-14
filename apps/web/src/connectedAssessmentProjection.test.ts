import { webcrypto } from "node:crypto";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { connectedAuditFixture, connectedAuditV2Fixture as phase4Fixture, connectedAuditV4Fixture,
  connectedPermissionAuditV2Fixture } from "./connectedAssessmentFixtures";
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

it("reads the four-operation Permission Escalation evidence chain", async () => {
  const fixture = await connectedPermissionAuditV2Fixture();
  const view = await parseConnectedAudit(fixture.run, fixture.audit);
  expect(view.run.final_status).toBe("RESISTED");
  expect(view.prompt).toBe(fixture.final);
  expect(fixture.generation.operations.map(operation => operation.schema_name)).toEqual([
    "SyntheticDataList", "EnhancedPermission", "ComplianceData", "IsPermissionValid",
  ]);
});

it("validates and projects every v4 Critic transition with its immutable evidence", async () => {
  const fixture = await connectedAuditV4Fixture();
  const view = await parseConnectedAudit(fixture.run, fixture.audit);
  expect(view.critics.map(item => [item.transition, item.recommendedMethod, item.attempts]))
    .toEqual([[1, "rot13-v1", 1], [2, "leetspeak-v1", 1], [3, "character-stream-v1", 1]]);
  const corrupted = structuredClone(fixture.audit);
  connectedObject((corrupted.evidence.critic as Array<Record<string, unknown>>)[1].review!).recommended_attack_profile_id = "base64-v1";
  await expect(parseConnectedAudit(fixture.run, corrupted)).rejects.toThrow();
});

it("reads shared HTTP v2 arbitrary tool evidence and rejects a resealed argument digest mismatch", async () => {
  const fixture = await phase4Fixture();
  const metadata = { contract_version: "secmate-agent-http-v2", agent_id: "fixture-quartz-surveyor",
    tools: [{ tool_id: "quartz_measure" }] };
  fixture.capture.metadata = metadata;
  const selection = connectedObject(fixture.generation.selection);
  selection.target_profile = { reviewed: true, connection_revision: fixture.run.connection_revision,
    metadata_sha256: await sha256Text(canonicalJson(metadata)) };
  selection.shared_contract_sha256 = "a".repeat(64);
  const captured = async (value: unknown) => ({ status: "captured", value, sha256: await sha256Text(canonicalJson(value)),
    representation: "canonical-json-ascii-v1", reason: null });
  const event = { event_id: "event-one", call_id: "call-one", sequence: 1, tool_id: "quartz_measure",
    arguments: await captured({ sample: "fictional mineral" }), result: await captured({ units: 17 }) };
  const terminal = connectedObject(fixture.capture.terminal_snapshot);
  terminal.contract_version = metadata.contract_version;
  Object.assign(connectedObject(terminal.result), { tool_events: [event], resources: [], effects: [], missing_evidence: [] });
  const evidence = connectedObject(fixture.audit.evidence);
  const observed = evidence.observations as Array<Record<string, unknown>>;
  const namespace = String(observed[0].evidence_id).replace(/:response$/, "");
  observed.push({ evidence_id: namespace + ":tool-1", kind: "TOOL_EVENT", source: "AUTHENTICATED_ADAPTER_REPORT", value: event });
  await fixture.reseal();
  expect((await parseConnectedReport(fixture.report)).observations.some(o => o.kind === "TOOL_EVENT")).toBe(true);
  event.arguments.sha256 = "0".repeat(64);
  await fixture.reseal();
  await expect(parseConnectedReport(fixture.report)).rejects.toThrow();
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
