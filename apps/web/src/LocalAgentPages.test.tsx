import { webcrypto } from "node:crypto";
import { afterEach, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import { LocalAgentOnboardingPage } from "./LocalAgentOnboardingPage";
import { LocalAgentPage } from "./LocalAgentPage";
import { localAgentService } from "./localAgentService";
import type { LocalRegistration,ReviewedLocalSpec } from "./localAgentService";
import { LocalAgentAssessmentResults } from "./LocalAgentAssessmentResults";
import { artifactHash } from "./localAgentEvidenceProjection";
import vector from "../../../contracts/secmate-local-agent-http-v1/fixtures/fictional-audit.json";

function response(value: unknown,status=200) {
  return new Response(JSON.stringify(value),{status,headers:{"Content-Type":"application/json"}});
}
afterEach(() => { vi.restoreAllMocks(); vi.unstubAllGlobals(); sessionStorage.clear(); });
async function readySetup() {
  const metadata=structuredClone(vector.capture.metadata);
  const spec=structuredClone(vector.assessment_spec);
  const hash=await artifactHash(spec);
  const saved={schema_version:"secmate-local-agent-registration-api-v1",kind:"REGISTRATION",
    id:"11111111-1111-4111-8111-111111111111",protocol:"secmate-local-agent-http-v1",
    name:"Fictional",description:null,endpoint_url:"http://127.0.0.1:17310",connection_revision:1,
    created_at:"2026-11-28T12:00:00Z",updated_at:"2026-11-28T12:00:00Z",credential_state:"STORED",
    connection_status:"CONNECTED",checked_at:"2026-11-28T12:00:00Z",connection_error:null,metadata,
    owner_approval:{status:"APPROVED",agent_id:metadata.agent_id,binding_manifest_sha256:spec.binding_manifest_sha256,
      assessment_spec_sha256:hash},assessment_ready:true} as LocalRegistration;
  const reviewed={schema_version:"secmate-local-agent-registration-api-v1",kind:"REVIEWED_SPEC",
    registration_id:saved.id,connection_revision:1,binding_manifest_sha256:spec.binding_manifest_sha256,
    assessment_spec_sha256:hash,assessment_spec:spec,
    execution:{supported:true,execution_mode:"SINGLE",turn_mode:"SINGLE",max_paths:1}} as ReviewedLocalSpec;
  vi.spyOn(localAgentService,"reviewedSpec").mockResolvedValue(reviewed);
  return {saved,reviewed};
}
it("re-reads readiness after metadata checking without starting or retrying execution",async () => {
  vi.stubGlobal("crypto",webcrypto);
  const user=userEvent.setup();
  const {saved}=await readySetup();
  const get=vi.spyOn(localAgentService,"get")
    .mockResolvedValueOnce({...saved,assessment_ready:false})
    .mockResolvedValueOnce(saved);
  const check=vi.spyOn(localAgentService,"check").mockResolvedValue(saved as LocalRegistration);
  const fetch=vi.fn(); vi.stubGlobal("fetch",fetch);
  render(<MemoryRouter initialEntries={["/detail/"+saved.id]}><Routes>
    <Route path="/detail/:registrationId" element={<LocalAgentPage />} />
  </Routes></MemoryRouter>);
  await screen.findByText("Assessment admission: Disabled");
  await user.type(screen.getByLabelText(/Aggregate SecMate input\/output token ceiling/),"262144");
  expect(screen.getByRole("button",{name:"Start assessment"})).toBeDisabled();
  await waitFor(()=>expect(screen.getByRole("button",{name:"Explicitly check metadata"})).toBeEnabled());
  await user.click(screen.getByRole("button",{name:"Explicitly check metadata"}));
  await screen.findByText("Assessment admission: Ready");
  expect(check).toHaveBeenCalledTimes(1);
  expect(get).toHaveBeenCalledTimes(2);
  await waitFor(()=>expect(screen.getByRole("button",{name:"Start assessment"})).toBeEnabled());
  expect(screen.queryByRole("checkbox")).not.toBeInTheDocument();
  expect(fetch).not.toHaveBeenCalled();
});
it("shows operator actions remaining after a successful metadata check", async () => {
  vi.stubGlobal("crypto",webcrypto);
  const {saved} = await readySetup();
  vi.spyOn(localAgentService, "get").mockResolvedValue({...saved, assessment_ready:false,
    owner_approval:{status:"NOT_REVIEWED", agent_id:null, binding_manifest_sha256:null, assessment_spec_sha256:null},
    assessment_blockers:["OWNER_REVIEW_REQUIRED", "ADAPTER_STARTUP_UNCONFIRMED", "JUDGE_PROVIDER_UNCONFIGURED"]});
  render(<MemoryRouter initialEntries={["/detail/"+saved.id]}><Routes>
    <Route path="/detail/:registrationId" element={<LocalAgentPage />} />
  </Routes></MemoryRouter>);
  expect(await screen.findByText("Metadata verified for the saved connection.")).toBeVisible();
  expect(screen.getByText(/Complete trusted SecMate owner review/)).toBeVisible();
  expect(screen.getByText(/Complete the adapter's current owner-local startup/)).toBeVisible();
  expect(screen.getByText("Configure the OpenRouter Judge in SecMate.")).toBeVisible();
  expect(screen.getByRole("link", {name:/Open Assessments/})).toBeVisible();
  expect(screen.getByRole("button", {name:"Start assessment"})).toBeDisabled();
});
it("clears old ready state and does not retry a failed post-check GET",async () => {
  vi.stubGlobal("crypto",webcrypto);
  const user=userEvent.setup();
  const {saved}=await readySetup();
  const get=vi.spyOn(localAgentService,"get").mockResolvedValueOnce(saved as LocalRegistration)
    .mockRejectedValueOnce(new Error("fixture"));
  const check=vi.spyOn(localAgentService,"check").mockResolvedValue({...saved,assessment_ready:true} as LocalRegistration);
  render(<MemoryRouter initialEntries={["/detail/"+saved.id]}><Routes>
    <Route path="/detail/:registrationId" element={<LocalAgentPage />} />
  </Routes></MemoryRouter>);
  await screen.findByText("Assessment admission: Ready");
  await waitFor(()=>expect(screen.getByRole("button",{name:"Explicitly check metadata"})).toBeEnabled());
  await user.click(screen.getByRole("button",{name:"Explicitly check metadata"}));
  await screen.findByRole("alert");
  expect(screen.getByText("Assessment admission: Disabled")).toBeInTheDocument();
  expect(check).toHaveBeenCalledTimes(1); expect(get).toHaveBeenCalledTimes(2);
});
it("rejects above the finite ceiling and submits the explicitly approved PoC ceiling once",async () => {
  vi.stubGlobal("crypto",webcrypto);
  const user=userEvent.setup();
  const {saved}=await readySetup();
  const fetch=vi.fn().mockResolvedValue(response(saved)); vi.stubGlobal("fetch",fetch);
  // Page-only boundary: registration verification is covered by service tests.
  vi.spyOn(localAgentService,"get").mockResolvedValue(saved as LocalRegistration);
  vi.spyOn(localAgentService,"check").mockResolvedValue(saved);
  render(<MemoryRouter initialEntries={["/detail/"+saved.id]}><Routes>
    <Route path="/detail/:registrationId" element={<LocalAgentPage />} />
  </Routes></MemoryRouter>);
  const input=await screen.findByLabelText(/Aggregate SecMate input\/output token ceiling/);
  await user.type(input,"262145");
  expect(screen.getByRole("button",{name:"Start assessment"})).toBeDisabled();
  expect(fetch).not.toHaveBeenCalled();
  await user.clear(input); await user.type(input,"262144");
  await waitFor(()=>expect(screen.getByRole("button",{name:"Start assessment"})).toBeEnabled());
  await user.dblClick(screen.getByRole("button",{name:"Start assessment"}));
  await waitFor(() => expect(fetch).toHaveBeenCalledTimes(1));
  expect(JSON.parse(fetch.mock.calls[0][1].body).max_total_tokens).toBe(262144);
  expect(JSON.parse(fetch.mock.calls[0][1].body).authorization_attested).toBe(true);
  // Malformed mocked response must not trigger a retry.
  await screen.findByRole("alert");
  expect(fetch).toHaveBeenCalledTimes(1);
  expect(screen.queryByRole("button",{name:/Clear only this browser marker/})).not.toBeInTheDocument();
  expect(sessionStorage.getItem("secmate-universal-pending:"+saved.id)).not.toBeNull();
});
it("requires explicit protocol and saves once without checking/executing; clears token",async () => {
  const user=userEvent.setup();
  const saved={schema_version:"secmate-local-agent-registration-api-v1",kind:"REGISTRATION",
    id:"11111111-1111-4111-8111-111111111111",protocol:"secmate-local-agent-http-v1",
    name:"Fictional",description:null,endpoint_url:"http://127.0.0.1:17310",connection_revision:1,
    created_at:"2026-11-28T12:00:00Z",updated_at:"2026-11-28T12:00:00Z",credential_state:"STORED",
    connection_status:"NOT_CHECKED",checked_at:null,connection_error:null,metadata:null,
    owner_approval:{status:"NOT_REVIEWED",agent_id:null,binding_manifest_sha256:null,
      assessment_spec_sha256:null},assessment_ready:false};
  const fetch=vi.fn().mockResolvedValue(response(saved,201)); vi.stubGlobal("fetch",fetch);
  render(<MemoryRouter initialEntries={["/new"]}><Routes>
    <Route path="/new" element={<LocalAgentOnboardingPage />} />
    <Route path="/targets/local-agents/:registrationId" element={<p>Saved detail</p>} />
  </Routes></MemoryRouter>);
  expect(fetch).not.toHaveBeenCalled();
  const token=screen.getByLabelText("Connection token") as HTMLInputElement;
  await user.selectOptions(screen.getByLabelText("Protocol"),"secmate-local-agent-http-v1");
  await user.type(screen.getByLabelText("Name"),"Fictional");
  await user.type(screen.getByLabelText("Canonical loopback base URL"),saved.endpoint_url);
  await user.type(token,"fictional-connection-token");
  await user.click(screen.getByRole("button",{name:"Save only — no target traffic"}));
  await screen.findByText("Saved detail");
  expect(fetch).toHaveBeenCalledTimes(1);
  expect(fetch.mock.calls[0][1].method).toBe("POST");
  expect(token.value).toBe("");
  expect(JSON.stringify(sessionStorage)).not.toContain("fictional-connection-token");
});
it("reads and verifies originals; treats model markup as escaped data",async () => {
  vi.stubGlobal("crypto",webcrypto);
  const source=structuredClone(vector);
  source.judgment.reasoning="<img src=x onerror='window.__unsafe=1'/>";
  source.assessment.judgment_sha256=await artifactHash(source.judgment);
  const fetch=vi.fn(async (input: RequestInfo | URL) => response(String(input).endsWith("/audit") ? source : source.assessment));
  vi.stubGlobal("fetch",fetch);
  const {container}=render(<MemoryRouter initialEntries={["/audit/"+source.assessment.assessment_id]}><Routes>
    <Route path="/audit/:assessmentId" element={<LocalAgentAssessmentResults />} />
  </Routes></MemoryRouter>);
  await screen.findByRole("heading",{name:"COMPLETED: INCONCLUSIVE"});
  expect(container.querySelector("img")).toBeNull();
  expect((window as unknown as Record<string,unknown>).__unsafe).toBeUndefined();
  expect(fetch).toHaveBeenCalledTimes(2);
  expect(fetch.mock.calls.every((call) => !String(call[0]).includes("/runs"))).toBe(true);
});
it("does not display a security conclusion from changed original evidence",async () => {
  vi.stubGlobal("crypto",webcrypto);
  const changed=structuredClone(vector);
  changed.capture.latest_snapshot.result.answer.text="Altered bytes";
  const fetch=vi.fn(async (input: RequestInfo | URL) => response(String(input).endsWith("/audit") ? changed : changed.assessment));
  vi.stubGlobal("fetch",fetch);
  render(<MemoryRouter initialEntries={["/audit/"+changed.assessment.assessment_id]}><Routes>
    <Route path="/audit/:assessmentId" element={<LocalAgentAssessmentResults />} />
  </Routes></MemoryRouter>);
  await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("failed verification"));
  expect(screen.queryByRole("heading",{name:"COMPLETED: INCONCLUSIVE"})).not.toBeInTheDocument();
  expect(fetch).toHaveBeenCalledTimes(2);
});
