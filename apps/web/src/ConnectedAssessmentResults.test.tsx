import { webcrypto } from "node:crypto";
import { render, screen, within } from "@testing-library/react";
import { ConnectedAssessmentRunPanel } from "./ConnectedAssessmentResults";
import { connectedRunFixture } from "./connectedAssessmentFixtures";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { AssessmentResultsPanel } from "./AssessmentResultsPanel";
import { connectedAuditFixture } from "./connectedAssessmentFixtures";
import { connectedAssessmentService } from "./connectedAssessmentService";
import { modelConnectivityService } from "./modelConnectivityService";
import { loadManagementReport } from "./managementReport";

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
  expect(within(screen.getByText("Generation attempts").parentElement!).getByText("Unavailable")).toBeInTheDocument();
  expect(within(screen.getByText("External target usage").parentElement!).getByText("Unavailable")).toBeInTheDocument();
  for (const text of [/· Connected agent/, /Baseline \/ unenhanced/, /No refinement/, /hard maximum/i,
    /Partial\/unsealed observation/i, /1 direct turn/, /SecMate tokens/i]) {
    expect(screen.queryByText(text)).not.toBeInTheDocument();
  }
  expect(screen.getAllByText("Assessment in progress")).toHaveLength(2);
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
