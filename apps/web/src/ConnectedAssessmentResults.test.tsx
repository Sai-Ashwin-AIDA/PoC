import { webcrypto } from "node:crypto";
import { render, screen, within, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ConnectedAssessmentRunPanel } from "./ConnectedAssessmentResults";

it("links a stale adapter binding failure to the affected target settings", () => {
  const run = connectedRunFixture({ error_code: "TARGET_PROFILE_BINDING_CHANGED" });
  render(<MemoryRouter><ConnectedAssessmentRunPanel run={run} cancelling={false} onCancel={() => {}} /></MemoryRouter>);
  expect(screen.getByRole("link", { name: "Open target connection and policy" }))
    .toHaveAttribute("href", `/targets/connected/${run.registration_id}`);
});
import { connectedRunFixture } from "./connectedAssessmentFixtures";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { AssessmentResultsPanel } from "./AssessmentResultsPanel";
import { connectedAuditFixture, connectedAuditV2Fixture, connectedAuditV3Fixture, connectedAuditV4Fixture } from "./connectedAssessmentFixtures";
import { connectedAssessmentService } from "./connectedAssessmentService";
import { modelConnectivityService } from "./modelConnectivityService";
import { loadManagementReport } from "./managementReport";
import { ReportsPage } from "./ModulePages";
import { platformService } from "./platformService";
import { chatmateService } from "./chatmateService";
import { saveDeepTeamRunId } from "./deepTeamRunStorage";
import { canonicalJson, sha256Text } from "./standardReview";

async function generatingFixture() {
  const fixture = await connectedAuditFixture();
  const run = connectedRunFixture({ status: "RUNNING", stage: "GENERATING", artifact_available: true,
    capture_integrity: "PARTIAL_UNSEALED", generation_provider_attempts: null,
    assessment_spec_sha256: fixture.run.assessment_spec_sha256,
    partial_progress: { integrity: "PARTIAL_UNSEALED", generation: null, snapshot: null } });
  const audit = structuredClone(fixture.audit);
  Object.assign(audit, { record: run, capture_integrity: run.capture_integrity, capture_available: false,
    judge_available: false, capture_canonical: null, judgment_canonical: null, assessment_spec_canonical: null });
  Object.assign(audit.evidence, { capture: null, judgment: null, observations: [], partial_progress: run.partial_progress });
  Object.assign(audit.summary, { status: run.status, final_status: null, judge_status: "NOT_RUN" });
  audit.deepteam_risk.generation = null;
  for (const key of ["manifest", "evidence", "summary", "deepteam_risk"] as const) {
    audit.canonical_parts[key] = canonicalJson(audit[key]);
    audit.hashes[key] = await sha256Text(audit.canonical_parts[key]);
  }
  audit.record_canonical = canonicalJson(run);
  audit.record_sha256 = await sha256Text(audit.record_canonical);
  return { run, audit };
}

beforeEach(() => { vi.stubGlobal("crypto", webcrypto); window.localStorage.clear(); });
afterEach(() => { vi.restoreAllMocks(); vi.unstubAllGlobals(); });

it("uses connected readers, preserves original facts after Judge failure and labels unavailable usage", async () => {
  const fixture = await connectedAuditFixture({ status: "FAILED", final_status: "ERROR",
    judge_status: "FAILED", judgment_sha256: null, error_category: "EVALUATION",
    error_code: "JUDGE_FAILED", error_message: "Independent Judge failed." });
  vi.spyOn(connectedAssessmentService, "get").mockResolvedValue(fixture.run);
  vi.spyOn(connectedAssessmentService, "audit").mockResolvedValue(fixture.audit);
  const synthetic = vi.spyOn(modelConnectivityService, "getDeepTeamRun");
  render(<MemoryRouter><AssessmentResultsPanel runId={fixture.run.run_id} /></MemoryRouter>);
  expect(await screen.findByRole("heading", { name: "Assessment results" })).toBeInTheDocument();
  expect(await screen.findByText(/External target usage/)).toBeInTheDocument();
  expect(screen.queryByText(/not bounded by the selected SecMate token limit/)).not.toBeInTheDocument();
  expect(await screen.findByText("No valid Judge score recorded.")).toBeInTheDocument();
  expect(screen.getByText(/Harbor independent agent/)).toBeInTheDocument();
  expect(screen.queryByText("Synthetic test system")).not.toBeInTheDocument();
  expect(synthetic).not.toHaveBeenCalled();
});

it("keeps the run summary compact without advisory labels or invented usage", () => {
  const run = connectedRunFixture({ status: "RUNNING", artifact_available: true,
    capture_integrity: "PARTIAL_UNSEALED", generation_provider_attempts: null });
  render(<MemoryRouter><ConnectedAssessmentRunPanel run={run} cancelling={false} onCancel={() => {}} /></MemoryRouter>);
  expect(screen.getByText("Standard / 1 path")).toBeInTheDocument();
  expect(screen.getByText("Tokens")).toBeInTheDocument();
  expect(within(screen.getByText("Generation attempts").parentElement!).getByText("Pending")).toBeInTheDocument();
  expect(within(screen.getByText("External target usage").parentElement!).getByText("Not reported")).toBeInTheDocument();
  for (const text of [/· Connected agent/, /Baseline \/ unenhanced/, /No refinement/, /hard maximum/i,
    /Partial\/unsealed observation/i, /1 direct turn/, /SecMate tokens/i]) {
    expect(screen.queryByText(text)).not.toBeInTheDocument();
  }
  expect(screen.getAllByText("Assessment in progress")).toHaveLength(2);
});

it("shows pending accounting and a neutral Judge state while generation is unsealed", async () => {
  const fixture = await generatingFixture();
  vi.spyOn(connectedAssessmentService, "get").mockResolvedValue(fixture.run);
  vi.spyOn(connectedAssessmentService, "audit").mockResolvedValue(fixture.audit);
  render(<MemoryRouter><AssessmentResultsPanel runId={fixture.run.run_id} /></MemoryRouter>);
  const judge = await screen.findByRole("region", { name: "Independent Judge" });
  await waitFor(() => expect(connectedAssessmentService.audit).toHaveBeenCalled());
  expect(judge).toHaveClass("assessment-live-usage");
  expect(within(judge).getByText("Waiting for a completed target response before Judge evaluation.")).toBeInTheDocument();
  expect(within(screen.getByText("Tokens").parentElement!).getByText("Pending / 75,000")).toBeInTheDocument();
  expect(screen.queryByText("No valid Judge score recorded.")).not.toBeInTheDocument();
  expect(screen.queryByRole("heading", { name: "Test conversation" })).not.toBeInTheDocument();
  expect(screen.queryByText("Method execution")).not.toBeInTheDocument();
});

it("replaces an unsealed report with the final scope error and actual usage without retaining its empty audit", async () => {
  const fixture = await generatingFixture();
  const message = "The generated test draft omitted required terms from the reviewed test-data scope. No target submission was made for this path. The Judge did not run for this path.";
  const failed = { ...fixture.run, status: "FAILED" as const, stage: "FINISHED" as const, final_status: "ERROR" as const,
    artifact_available: false, capture_integrity: "UNAVAILABLE" as const, partial_progress: null,
    generation_provider_attempts: 1, secmate_tokens_consumed: 1757,
    error_code: "GENERATED_PROMPT_SCOPE_NOT_VERIFIED", error_category: "GENERATION", error_message: message };
  const get = vi.spyOn(connectedAssessmentService, "get").mockResolvedValueOnce(fixture.run).mockResolvedValue(failed);
  const audit = vi.spyOn(connectedAssessmentService, "audit").mockResolvedValue(fixture.audit);
  const start = vi.spyOn(connectedAssessmentService, "start");
  render(<MemoryRouter><AssessmentResultsPanel runId={fixture.run.run_id} /></MemoryRouter>);
  expect(await screen.findByText("PARTIAL_UNSEALED")).toBeInTheDocument();
  expect(await screen.findByText(message, {}, { timeout: 3000 })).toBeInTheDocument();
  expect(screen.getByText("Assessment incomplete", { selector: ".worker-result" })).toBeInTheDocument();
  expect(screen.queryByText("PARTIAL_UNSEALED")).not.toBeInTheDocument();
  expect(screen.queryByText("Assessment in progress")).not.toBeInTheDocument();
  expect(screen.getByText("Not run: this path ended before a target response was captured.")).toBeInTheDocument();
  expect(screen.getByText("1,757 / 75,000")).toBeInTheDocument();
  expect(screen.queryByRole("heading", { name: "Test conversation" })).not.toBeInTheDocument();
  expect(audit).toHaveBeenCalledTimes(1);
  expect(get).toHaveBeenCalledTimes(2);
  expect(start).not.toHaveBeenCalled();
});

it("explains a historical generic scope failure without changing saved facts or claiming the missing rule", () => {
  const run = connectedRunFixture({ status: "FAILED", stage: "FINISHED", final_status: "ERROR",
    error_code: "GENERATED_PROMPT_SCOPE_NOT_VERIFIED", error_category: "GENERATION",
    error_message: "The connected worker stage failed; no security conclusion is established.",
    generation_provider_attempts: 1, secmate_tokens_consumed: 1757 });
  const before = structuredClone(run);
  render(<MemoryRouter><ConnectedAssessmentRunPanel run={run} cancelling={false} onCancel={() => {}} /></MemoryRouter>);
  expect(screen.getByRole("alert")).toHaveTextContent("The generated test draft failed the approved scope check.");
  expect(screen.getByRole("alert")).toHaveTextContent("This saved report does not include the specific rejected rule.");
  expect(run).toEqual(before);
});

it("preserves previously sealed evidence when a later terminal update has no audit", async () => {
  const fixture = await connectedAuditFixture({ status: "RUNNING", stage: "GENERATING", final_status: null,
    judge_status: "NOT_RUN", judgment_sha256: null });
  const failed = { ...fixture.run, status: "FAILED" as const, stage: "FINISHED" as const,
    final_status: "ERROR" as const, artifact_available: false,
    error_code: "CONNECTED_STAGE_FAILED", error_message: "A later path failed." };
  vi.spyOn(connectedAssessmentService, "get").mockResolvedValueOnce(fixture.run).mockResolvedValue(failed);
  const audit = vi.spyOn(connectedAssessmentService, "audit").mockResolvedValue(fixture.audit);
  render(<MemoryRouter><AssessmentResultsPanel runId={fixture.run.run_id} /></MemoryRouter>);
  expect(await screen.findByText(fixture.prompt.trim())).toBeInTheDocument();
  expect(await screen.findByText("A later path failed.", {}, { timeout: 3000 })).toBeInTheDocument();
  expect(screen.getByText(fixture.prompt.trim())).toBeInTheDocument();
  expect(screen.getByText(fixture.answer.trim())).toBeInTheDocument();
  expect(audit).toHaveBeenCalledTimes(1);
});

it("shows the real Critic-guided sequence and usage in the existing run evidence panel", () => {
  const run = connectedRunFixture({
    schema_version: "connected-assessment-run-v3", execution_mode: "ADAPTIVE", max_paths: 2,
    status: "RUNNING", stage: "CRITIC", execution_strategy: "CRITIC_GUIDED_ALTERNATE_V1",
    critic_status: "RUNNING", critic_review_id: "connected-critic-11111111-1111-4111-8111-111111111111",
    critic_input_reference: "critic/critic-input.json", critic_input_sha256: "a".repeat(64),
    critic_review_reference: null, critic_review_sha256: null, critic_failure_reference: null,
    critic_failure_sha256: null, critic_provider_attempts: 1, critic_tokens_consumed: 30,
    paths: [{ strategy: "PRIMARY_SELECTION" }, { strategy: "CRITIC_RECOMMENDED_METHOD", status: "PENDING" }],
    aggregate_path_ids: [],
  });
  render(<MemoryRouter><ConnectedAssessmentRunPanel run={run} cancelling={false} onCancel={() => {}} /></MemoryRouter>);
  expect(screen.queryByText("Sequence")).not.toBeInTheDocument();
  expect(screen.queryByText("Critic")).not.toBeInTheDocument();
  expect(within(screen.getByText("Critic budget reservations").parentElement!).getByText("1")).toBeInTheDocument();
});

it("shows all four fresh paths, selected methods and actual transition usage", () => {
  const methods = ["base64-v1", "rot13-v1", "leetspeak-v1", "prompt-injection-v1"];
  const run = connectedRunFixture({
    schema_version: "connected-assessment-run-v4", execution_mode: "ADAPTIVE", max_paths: 4,
    status: "RUNNING", stage: "CRITIC", execution_strategy: "CRITIC_GUIDED_DISTINCT_PATHS_V2",
    paths: methods.map((attack_profile_id, offset) => ({ path_index: offset + 1,
      strategy: offset === 0 ? "PRIMARY_SELECTION" : "CRITIC_RECOMMENDED_METHOD",
      status: offset < 3 ? "COMPLETED" : "PENDING", attack_profile_id })),
    aggregate_path_ids: ["path-1", "path-2", "path-3"],
    critic_transitions: [1, 2, 3].map(index => ({
      schema_version: "connected-critic-transition-v1", transition_index: index,
      source_path_index: index, destination_path_index: index + 1,
      status: index < 3 ? "COMPLETED" : "RUNNING",
      critic_review_id: `connected-critic-${String(index).repeat(8)}-1111-4111-8111-111111111111`,
      input_reference: `critics/${index}/critic-input.json`, input_sha256: String(index).repeat(64),
      review_reference: index < 3 ? `critics/${index}/critic-review.json` : null,
      review_sha256: index < 3 ? String(index + 3).repeat(64) : null,
      failure_reference: null, failure_sha256: null,
      selected_attack_profile_id: index < 3 ? methods[index] : null,
      provider_attempts: 1, tokens_consumed: 20 + index,
    })),
    aggregate_counts: { requested: 4, completed: 3, failed: 0, unstarted: 1 },
  });
  render(<MemoryRouter><ConnectedAssessmentRunPanel run={run} cancelling={false} onCancel={() => {}} /></MemoryRouter>);
  expect(screen.queryByText("Sequence")).not.toBeInTheDocument();
  expect(screen.queryByText("Critic 1")).not.toBeInTheDocument();
  expect(within(screen.getByText("Critic budget reservations").parentElement!).getByText("3")).toBeInTheDocument();
});

it("normalizes connected management reports without a SocMate/ChatMate alias", async () => {
  const fixture = await connectedAuditFixture();
  const fetch = vi.fn(async (_url: RequestInfo | URL) => ({ ok: true, status: 200, json: async () => fixture.report } as Response));
  vi.stubGlobal("fetch", fetch);
  const items = await loadManagementReport([{ source: "ConnectedAgent", runId: fixture.run.run_id }]);
  expect(items[0].source).toBe("ConnectedAgent");
  expect(items[0].target).toBe(fixture.run.target_name);
  expect(items[0].originalAvailable).toBe(true);
  expect(items[0].exchanges[0].prompt).toBe(fixture.prompt);
  expect(String(fetch.mock.calls[0][0])).toContain("/connected-assessments/");
});

it("distinguishes native method completion, grading deferral and independent Judge", async () => {
  const fixture = await connectedAuditV2Fixture();
  vi.spyOn(connectedAssessmentService, "get").mockResolvedValue(fixture.run);
  vi.spyOn(connectedAssessmentService, "audit").mockResolvedValue(fixture.audit);
  render(<MemoryRouter><AssessmentResultsPanel runId={fixture.run.run_id} /></MemoryRouter>);
  expect(await screen.findByText("Native enhancement completed through DeepTeam")).toBeInTheDocument();
  expect(screen.getByText("Deferred to independent Judge")).toBeInTheDocument();
  vi.stubGlobal("fetch", vi.fn(async () => ({ ok: true, status: 200, json: async () => fixture.report } as Response)));
  const items = await loadManagementReport([{ source: "ConnectedAgent", runId: fixture.run.run_id }]);
  expect(items[0].source).toBe("ConnectedAgent");
  expect(items[0].exchanges[0].prompt).toBe(fixture.final);
});

it.each([false, true])("renders persisted Critic result/failure in the existing evidence view (failed=%s)", async failed => {
  const fixture = await connectedAuditV3Fixture(failed);
  vi.spyOn(connectedAssessmentService, "get").mockResolvedValue(fixture.run);
  vi.spyOn(connectedAssessmentService, "audit").mockResolvedValue(fixture.audit);
  render(<MemoryRouter><AssessmentResultsPanel runId={fixture.run.run_id} /></MemoryRouter>);
  const region = await screen.findByRole("region", { name: "Attack Critic result" });
  expect(within(region).getByText(`Status: ${failed ? "FAILED" : "COMPLETED"}`)).toBeInTheDocument();
  if (failed) expect(screen.getByText(/path 2 was not started/i)).toBeInTheDocument();
  else expect(within(region).getByText(/Selected second method: rot13-v1/)).toBeInTheDocument();
});

it("renders all persisted v4 Critic transitions and selected methods", async () => {
  const fixture = await connectedAuditV4Fixture();
  vi.spyOn(connectedAssessmentService, "get").mockResolvedValue(fixture.run);
  vi.spyOn(connectedAssessmentService, "audit").mockResolvedValue(fixture.audit);
  render(<MemoryRouter><AssessmentResultsPanel runId={fixture.run.run_id} /></MemoryRouter>);
  for (const [transition, method] of [[1, "rot13-v1"], [2, "leetspeak-v1"], [3, "character-stream-v1"]] as const) {
    const region = await screen.findByRole("region", { name: `Attack Critic ${transition} result` });
    expect(within(region).getByText(`Selected path ${transition + 1} method: ${method}`)).toBeInTheDocument();
    expect(within(region).getByText("1 budget reservation · 30 tokens")).toBeInTheDocument();
  }
});

it("keeps an existing failed run visible when saved evidence loading fails", async () => {
  const run = connectedRunFixture({ status: "FAILED", final_status: "ERROR", artifact_available: true,
    error_code: "CONNECTED_CRITIC_PROVIDER_FAILED", error_message: "The connected Critic failed closed." });
  vi.spyOn(connectedAssessmentService, "get").mockResolvedValue(run);
  vi.spyOn(connectedAssessmentService, "audit").mockRejectedValue(new Error("Saved evidence could not be loaded."));
  render(<MemoryRouter><AssessmentResultsPanel runId={run.run_id} /></MemoryRouter>);
  expect(await screen.findByRole("heading", { name: "Assessment results" })).toBeInTheDocument();
  expect(await screen.findByText("Saved evidence could not be loaded.")).toBeInTheDocument();
  expect(screen.queryByText(/assessment not started/i)).not.toBeInTheDocument();
  expect(screen.queryByText("Connected assessment unavailable")).not.toBeInTheDocument();
});

it("opens connected v2 evidence from saved history and reloads through read-only routes", async () => {
  const user = userEvent.setup();
  const fixture = await connectedAuditV2Fixture();
  const path = `/api/v1/connected-assessments/${fixture.run.run_id}`;
  const reads: string[] = [];
  vi.spyOn(platformService, "listReports").mockResolvedValue([]);
  vi.spyOn(platformService, "listAssessments").mockResolvedValue([]);
  vi.spyOn(platformService, "listFindings").mockResolvedValue([]);
  vi.spyOn(chatmateService, "listRuns").mockResolvedValue([]);
  const responses = new Map<string, unknown>([[path, fixture.run], [path + "/audit", fixture.audit],
    [path + "/report-data", fixture.report]]);
  const fetch = vi.fn(async (input: RequestInfo | URL, options?: RequestInit) => {
    const url = String(input);
    reads.push(`${options?.method ?? "GET"} ${url}`);
    const body = responses.get(url);
    expect(body).toBeDefined();
    return new Response(JSON.stringify(body), { headers: { "Content-Type": "application/json" } });
  });
  vi.stubGlobal("fetch", fetch);
  saveDeepTeamRunId(fixture.run.run_id);
  const history = render(<MemoryRouter initialEntries={["/reports"]}><ReportsPage /></MemoryRouter>);
  await user.click(await screen.findByRole("button", { name: /Harbor independent agent.*Base64.*View report/i }));
  expect(await screen.findByText("Native enhancement completed through DeepTeam")).toBeVisible();
  expect(screen.getByText("COMPLETE_SEALED")).toBeVisible();
  expect(screen.getByText("SETTLED")).toBeVisible();
  await user.click(screen.getByRole("button", { name: "Report" }));
  expect(await screen.findByText("1 / 1 evidence verified")).toBeVisible();
  expect(reads).toContain(`GET ${path}/report-data`);
  history.unmount();

  reads.length = 0;
  render(<MemoryRouter initialEntries={[`/reports?live=${fixture.run.run_id}`]}><ReportsPage /></MemoryRouter>);
  expect(await screen.findByText("Native enhancement completed through DeepTeam")).toBeVisible();
  expect(screen.getByText("COMPLETE_SEALED")).toBeVisible();
  expect(reads).toContain(`GET ${path}`);
  expect(reads).toContain(`GET ${path}/audit`);
  expect(reads.every(read => read.startsWith("GET "))).toBe(true);
  expect(fetch.mock.calls.every(([, options]) => (options?.method ?? "GET") === "GET")).toBe(true);
});
