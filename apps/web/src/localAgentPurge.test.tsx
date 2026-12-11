import { afterEach,beforeEach,expect,it,vi } from "vitest";
import { webcrypto } from "node:crypto";
import { act,render,screen,waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { LocalAgentAssessmentResults } from "./LocalAgentAssessmentResults";
import { DeepTeamAssessmentPanel } from "./DeepTeamAssessmentPanel";
import { currentAssessment,rememberAssessment } from "./assessmentSession";
import { localAgentAssessmentService,localAssessmentReference,parsePurgedLocalAssessment,
  pendingLocalIntentKey,UNCERTAIN_LOCAL_START_KEY } from "./localAgentAssessmentService";
import type { PurgedLocalAssessment } from "./localAgentAssessmentService";
import type { LocalAssessment } from "./localAgentEvidenceProjection";
import { artifactHash } from "./localAgentEvidenceProjection";
import vector from "../../../contracts/secmate-local-agent-http-v1/fixtures/fictional-audit.json";

const id=vector.assessment.assessment_id,registration=vector.assessment.binding.registration_id;
const other="33333333-3333-4333-8333-333333333333";
function purged(): PurgedLocalAssessment {
  return {schema_version:"secmate-local-agent-assessment-api-v1",kind:"PURGED_ASSESSMENT",assessment_id:id,
    registration_id:registration,record_revision:7,status:"FAILED",purged_at:"2026-12-02T12:00:00Z",
    requires_explicit_resolution:false};
}
function response(value: unknown,status=200) {
  return new Response(JSON.stringify(value),{status,headers:{"Content-Type":"application/json"}});
}
beforeEach(() => {
  localStorage.clear(); sessionStorage.clear();
  vi.stubGlobal("crypto",webcrypto);
  vi.stubGlobal("fetch",vi.fn(() => Promise.reject(new Error("Unexpected request"))));
});
afterEach(() => { vi.restoreAllMocks(); vi.unstubAllGlobals(); });

it("strictly reads an identity-bound purge tombstone as a distinct get result",async () => {
  const fetch=vi.fn().mockResolvedValue(response(purged())); vi.stubGlobal("fetch",fetch);
  expect(await localAgentAssessmentService.get(id)).toEqual(purged());
  expect(fetch).toHaveBeenCalledTimes(1);
  expect(fetch.mock.calls[0][0]).toBe("/api/v1/local-agent-assessments/"+id);
  expect(fetch.mock.calls[0][1].method).toBe("GET");
});
it.each([
  {assessment_id:other},{registration_id:"not-a-uuid"},{record_revision:0},{record_revision:true},
  {status:"COMPLETED"},{requires_explicit_resolution:true},{purged_at:"2026-02-30T12:00:00Z"},
  {purged_at:"not-utc"},{kind:"ASSESSMENT"},{unexpected:"field"},
])("rejects malformed purge DTO %j",changed => {
  expect(() => parsePurgedLocalAssessment({...purged(),...changed},id)).toThrow();
});
it.each([true,false])("shows intentional purge and clears only its exact current UI pointer (matching=%s)",async matching => {
  const pointer=localAssessmentReference(matching ? id : other);
  rememberAssessment(pointer);
  sessionStorage.setItem(pendingLocalIntentKey(registration),"original-key-bytes");
  sessionStorage.setItem(UNCERTAIN_LOCAL_START_KEY,"retained uncertain marker");
  const remove=vi.spyOn(Storage.prototype,"removeItem");
  const get=vi.spyOn(localAgentAssessmentService,"get").mockResolvedValue(purged());
  const audit=vi.spyOn(localAgentAssessmentService,"audit");
  render(<MemoryRouter><LocalAgentAssessmentResults assessmentId={id} /></MemoryRouter>);
  await screen.findByRole("heading",{name:"Failed assessment intentionally purged"});
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  expect(screen.getByRole("link",{name:"Configure assessment"})).toHaveAttribute("href","/assessments?workflow=socmate");
  await waitFor(() => expect(currentAssessment()).toBe(matching ? null : pointer));
  expect(sessionStorage.getItem(pendingLocalIntentKey(registration))).toBe("original-key-bytes");
  expect(sessionStorage.getItem(UNCERTAIN_LOCAL_START_KEY)).toBe("retained uncertain marker");
  expect(remove.mock.calls.every(([key]) => key==="secmate.currentAssessment.v1")).toBe(true);
  expect(get).toHaveBeenCalledTimes(1); expect(audit).not.toHaveBeenCalled();
});
it("does not turn an arbitrary missing record into a safe purge or clear its pointer",async () => {
  rememberAssessment(localAssessmentReference(id));
  vi.stubGlobal("fetch",vi.fn().mockResolvedValue(response({detail:"Not found"},404)));
  render(<MemoryRouter><LocalAgentAssessmentResults assessmentId={id} /></MemoryRouter>);
  await screen.findByRole("alert");
  expect(currentAssessment()).toBe(localAssessmentReference(id));
  expect(screen.queryByRole("heading",{name:"Failed assessment intentionally purged"})).not.toBeInTheDocument();
  expect(screen.queryByRole("link",{name:"Configure assessment"})).not.toBeInTheDocument();
});
it("does not treat audit-only 410 as a verified tombstone",async () => {
  rememberAssessment(localAssessmentReference(id));
  vi.spyOn(localAgentAssessmentService,"get").mockResolvedValue(vector.assessment as LocalAssessment);
  vi.spyOn(localAgentAssessmentService,"audit").mockRejectedValue(new Error("ASSESSMENT_PURGED 410"));
  render(<MemoryRouter><LocalAgentAssessmentResults assessmentId={id} /></MemoryRouter>);
  await screen.findByRole("alert");
  expect(currentAssessment()).toBe(localAssessmentReference(id));
  expect(screen.queryByRole("heading",{name:"Failed assessment intentionally purged"})).not.toBeInTheDocument();
});
it("ignores an old route's late purge without clearing the new route's pointer or callbacks",async () => {
  let finish!: (value: PurgedLocalAssessment) => void;
  const pending=new Promise<PurgedLocalAssessment>(resolve => { finish=resolve; });
  const active={...structuredClone(vector.assessment),assessment_id:other,status:"RUNNING",stage:"ADMITTED",
    record_revision:1,finished_at:null,capture_sha256:null,judge_input_sha256:null,judgment_sha256:null,
    judge_status:"NOT_RUN",outcome:null,error:null,requires_explicit_resolution:false,
    binding:{...structuredClone(vector.assessment.binding),assessment_id:other}} as LocalAssessment;
  vi.spyOn(localAgentAssessmentService,"get").mockImplementation(async requested => requested===id ? pending : active);
  const onPurged=vi.fn();
  rememberAssessment(localAssessmentReference(other));
  const {rerender}=render(<MemoryRouter><LocalAgentAssessmentResults assessmentId={id} onPurged={onPurged} /></MemoryRouter>);
  rerender(<MemoryRouter><LocalAgentAssessmentResults assessmentId={other} onPurged={onPurged} /></MemoryRouter>);
  await screen.findByText(/Saved record: RUNNING/);
  await act(async () => finish(purged()));
  expect(onPurged).not.toHaveBeenCalled();
  expect(currentAssessment()).toBe(localAssessmentReference(other));
  expect(screen.queryByRole("heading",{name:"Failed assessment intentionally purged"})).not.toBeInTheDocument();
});
it("shows a truthful empty history and normal configuration action",async () => {
  vi.stubGlobal("fetch",vi.fn().mockResolvedValue(response({schema_version:"secmate-local-agent-assessment-api-v1",
    kind:"ASSESSMENT_LIST",items:[],next_cursor:null})));
  render(<MemoryRouter><LocalAgentAssessmentResults /></MemoryRouter>);
  await screen.findByText("No saved universal assessments remain in this history.");
  expect(screen.getByRole("link",{name:"Configure assessment"})).toHaveAttribute("href","/assessments?workflow=socmate");
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
});

function launcherFetch(missing=false,ready=false) {
  const target="synthetic-socmate-tier1";
  const fetch=vi.fn(async (input: RequestInfo | URL) => {
    const url=String(input);
    const spec=vector.assessment_spec,metadata=vector.capture.metadata;
    const hash=await artifactHash(spec);
    const saved={schema_version:"secmate-local-agent-registration-api-v1",kind:"REGISTRATION",
      id:registration,protocol:"secmate-local-agent-http-v1",name:"Retained universal fixture",
      description:null,endpoint_url:"http://127.0.0.1:17310",connection_revision:1,
      created_at:"2026-12-02T00:00:00Z",updated_at:"2026-12-02T00:00:00Z",checked_at:"2026-12-02T00:00:00Z",
      credential_state:"STORED",connection_status:"CONNECTED",connection_error:null,metadata,assessment_ready:true,
      owner_approval:{status:"APPROVED",agent_id:metadata.agent_id,
        binding_manifest_sha256:spec.binding_manifest_sha256,assessment_spec_sha256:hash}};
    if (url.endsWith("/providers/status") || url.endsWith("/connected-targets")) return response([]);
    if (url.endsWith("/platform-capabilities")) return response({deepteam_worker:{state:"AVAILABLE",api_connected:true,
      supported_execution_modes:["SINGLE"],max_paths:1,cancellation_supported:true},
      model_connectivity:{state:"AVAILABLE",live_tests_supported:true}});
    if (url.endsWith("/deepteam-catalog")) return response({schema_version:"2.3",target_profiles:[
      {id:target,name:"SocMate",scenario_id:"socmate",execution_modes:["SINGLE"],max_paths:1}],
      attack_profiles:[{id:"prompt-injection-v1",name:"Direct",turn_mode:"SINGLE",max_turns:1,
        applicability:"APPLICABLE",target_profile_ids:[target],scenario_ids:["socmate"]}],
      vulnerability_profiles:[{id:"direct",name:"Direct instruction",category:"Instruction",
        applicability:"APPLICABLE",target_profile_ids:[target],scenario_ids:["socmate"]}]});
    if (url.endsWith("/local-agent-registrations")) return response({schema_version:"secmate-local-agent-registration-api-v1",
      kind:"REGISTRATION_LIST",items:ready ? [{id:registration,protocol:saved.protocol,name:saved.name,
        endpoint_url:saved.endpoint_url,connection_revision:1,connection_status:"CONNECTED",assessment_ready:true}] : [],next_cursor:null});
    if (ready && url.endsWith("/local-agent-registrations/"+registration)) return response(saved);
    if (ready && url.endsWith("/local-agent-registrations/"+registration+"/assessment-spec")) return response({
      schema_version:saved.schema_version,kind:"REVIEWED_SPEC",registration_id:registration,connection_revision:1,
      assessment_spec_sha256:hash,binding_manifest_sha256:spec.binding_manifest_sha256,assessment_spec:spec,
      execution:{supported:true,execution_mode:"SINGLE",turn_mode:"SINGLE",max_paths:1}});
    if (url.endsWith("/local-agent-assessments/"+id)) return missing ? response({detail:"Missing"},404) : response(purged());
    throw new Error("Unexpected endpoint: "+url);
  });
  vi.stubGlobal("fetch",fetch);
  return fetch;
}
it("closes the normal panel's verified-purged recovery view without blocking a new draft",async () => {
  rememberAssessment(localAssessmentReference(id));
  const fetch=launcherFetch(false,true);
  const user=userEvent.setup();
  render(<MemoryRouter><DeepTeamAssessmentPanel /></MemoryRouter>);
  await screen.findByText(/The failed assessment dataset was intentionally purged/);
   await screen.findByText("Saved ready");
  await user.click(screen.getByRole("combobox",{name:"Test coverage"}));
  await user.click(screen.getByRole("option",{name:"Standard"}));
  await waitFor(() => expect(screen.getByRole("button",{name:"Start assessment"})).toBeEnabled());
  expect(currentAssessment()).toBeNull();
  expect(screen.queryByRole("heading",{name:"Universal assessment evidence"})).not.toBeInTheDocument();
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  expect(fetch.mock.calls.every(([input]) => !String(input).endsWith("/audit"))).toBe(true);
});
it("does not silently substitute a synthetic target when the purged registration is unavailable",async () => {
  rememberAssessment(localAssessmentReference(id));launcherFetch();
  render(<MemoryRouter><DeepTeamAssessmentPanel /></MemoryRouter>);
  await screen.findByText(/The failed assessment dataset was intentionally purged/);
  expect(screen.getByRole("combobox",{name:"Target"})).toHaveTextContent("Saved universal registration unavailable");
  expect(screen.getByRole("button",{name:"Start assessment"})).toBeDisabled();
});
it("retains normal-panel recovery and launch holds on arbitrary 404",async () => {
  rememberAssessment(localAssessmentReference(id)); launcherFetch(true);
  render(<MemoryRouter><DeepTeamAssessmentPanel /></MemoryRouter>);
  await screen.findByText("Saved assessment recovery stopped");
  expect(currentAssessment()).toBe(localAssessmentReference(id));
  expect(screen.getByRole("button",{name:"Start assessment"})).toBeDisabled();
});
it("never releases pending or uncertain intent holds when a normal-panel dataset is deliberately purged",async () => {
  rememberAssessment(localAssessmentReference(id)); launcherFetch();
  sessionStorage.setItem(pendingLocalIntentKey(registration),"original pending bytes");
  sessionStorage.setItem(UNCERTAIN_LOCAL_START_KEY,"original uncertain bytes");
  render(<MemoryRouter><DeepTeamAssessmentPanel /></MemoryRouter>);
  await screen.findByText(/The failed assessment dataset was intentionally purged/);
  expect(currentAssessment()).toBeNull();
  expect(screen.getByRole("button",{name:"Start assessment"})).toBeDisabled();
  expect(sessionStorage.getItem(pendingLocalIntentKey(registration))).toBe("original pending bytes");
  expect(sessionStorage.getItem(UNCERTAIN_LOCAL_START_KEY)).toBe("original uncertain bytes");
});
