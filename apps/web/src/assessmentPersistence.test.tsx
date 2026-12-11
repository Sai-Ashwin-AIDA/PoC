import { afterEach, expect, it, vi } from "vitest";
import { currentAssessment, rememberAssessment, syncHistoryEpoch } from "./assessmentSession";

afterEach(() => { window.localStorage.clear(); vi.unstubAllGlobals(); });

it("clears deleted history references once while preserving browser target configuration", async () => {
  const state = { schemaVersion: 2, targets: [{ id: "my-target", name: "My target" }], modelProfiles: [], assessments: [], findings: [], reports: [], deletedReportAssessmentIds: [] };
  window.localStorage.setItem("secmate.poc.platform.v2", JSON.stringify(state));
  window.localStorage.setItem("secmate.deepteamRunHistory", '["deleted"]');
  rememberAssessment("deleted");
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, json: async () => ({ epoch: "a".repeat(32) }) }));
  await syncHistoryEpoch();
  expect(currentAssessment()).toBeNull();
  expect(window.localStorage.getItem("secmate.deepteamRunHistory")).toBeNull();
  expect(JSON.parse(window.localStorage.getItem("secmate.poc.platform.v2")!).targets[0].id).toBe("my-target");
  rememberAssessment("new-run");
  await syncHistoryEpoch();
  expect(currentAssessment()).toBe("new-run");
});
