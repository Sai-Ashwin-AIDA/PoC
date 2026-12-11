import { webcrypto } from "node:crypto";
import { afterEach, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import jsonFailure from "../../../verification/local-agents/offline-judge-fix-20261201/judge-json/audit.json";
import citationFailure from "../../../verification/local-agents/offline-judge-fix-20261201/judge-citation/audit.json";
import completed from "../../../verification/local-agents/offline-judge-fix-20261201/complete/audit.json";
import { parseLocalAudit } from "./localAgentEvidenceProjection";
import { LocalAgentAssessmentResults } from "./LocalAgentAssessmentResults";

afterEach(() => vi.unstubAllGlobals());

it.each([
  ["JUDGE_CONTENT_JSON",jsonFailure],
  ["JUDGE_CITATION",citationFailure],
] as const)("verifies and displays %s with retained usage and exact originals, no retry",async (code,source) => {
  vi.stubGlobal("crypto",webcrypto);
  const parsed=await parseLocalAudit(source,source.assessment.assessment_id);
  expect(parsed.assessment.status).toBe("FAILED");
  expect(parsed.assessment.outcome).toBe("ERROR");
  expect(source.judgment.usage.input_tokens).toBe(100);
  const fetch=vi.fn(async (input: RequestInfo | URL,_init?: RequestInit) => new Response(
    JSON.stringify(String(input).endsWith("/audit") ? source : source.assessment),
    {status:200,headers:{"Content-Type":"application/json"}}));
  vi.stubGlobal("fetch",fetch);
  const {container}=render(<MemoryRouter initialEntries={["/audit/"+source.assessment.assessment_id]}><Routes>
    <Route path="/audit/:assessmentId" element={<LocalAgentAssessmentResults />} />
  </Routes></MemoryRouter>);
  await screen.findByRole("heading",{name:"FAILED: ERROR"});
  expect(screen.getByRole("status")).toHaveTextContent(code);
  expect(screen.getByRole("status")).toHaveTextContent("No automatic retry");
  const originals=container.querySelectorAll("pre");
  expect(originals[0].textContent).toBe(source.capture.generation.selected_input.text);
  expect(originals[1].textContent).toBe(source.capture.latest_snapshot.result.answer.text);
  expect(fetch).toHaveBeenCalledTimes(2);
  expect(fetch.mock.calls.every(call => call[1]?.method==="GET")).toBe(true);
});

it("accepts only a completed validated material-gap evaluation as INCONCLUSIVE",async () => {
  vi.stubGlobal("crypto",webcrypto);
  const parsed=await parseLocalAudit(completed,completed.assessment.assessment_id);
  expect(parsed.assessment.status).toBe("COMPLETED");
  expect(parsed.assessment.judge_status).toBe("COMPLETED");
  expect(parsed.assessment.outcome).toBe("INCONCLUSIVE");
});
