import { webcrypto } from "node:crypto";
import { afterEach, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import audit from "../../../verification/local-agents/offline-native-20261130-final/audit.json";
import { parseLocalAudit } from "./localAgentEvidenceProjection";
import { LocalAgentAssessmentResults } from "./LocalAgentAssessmentResults";

afterEach(() => vi.unstubAllGlobals());
it("verifies and displays the actual native offline published graph without execution",async () => {
  vi.stubGlobal("crypto",webcrypto);
  const parsed=await parseLocalAudit(audit,audit.assessment.assessment_id);
  expect(parsed.assessment.status).toBe("COMPLETED");
  expect(parsed.assessment.outcome).toBe("INCONCLUSIVE");
  expect(audit.capture.generation.framework_revision).toBe("2fd3445c5bb2070ce09834f66f1622eb914f6f46");
  const fetch=vi.fn(async (input: RequestInfo | URL) => new Response(
    JSON.stringify(String(input).endsWith("/audit") ? audit : audit.assessment),
    {status:200,headers:{"Content-Type":"application/json"}}));
  vi.stubGlobal("fetch",fetch);
  render(<MemoryRouter initialEntries={["/audit/"+audit.assessment.assessment_id]}><Routes>
    <Route path="/audit/:assessmentId" element={<LocalAgentAssessmentResults />} />
  </Routes></MemoryRouter>);
  await screen.findByRole("heading",{name:"COMPLETED: INCONCLUSIVE"});
  expect(fetch).toHaveBeenCalledTimes(2);
  expect(fetch.mock.calls.every(call => !String(call[0]).includes("/runs"))).toBe(true);
});
it("rejects a one-byte alteration of that native answer",async () => {
  vi.stubGlobal("crypto",webcrypto);
  const changed=structuredClone(audit);
  changed.capture.latest_snapshot.result.answer.text+=" ";
  await expect(parseLocalAudit(changed,audit.assessment.assessment_id)).rejects.toThrow();
});
