import { webcrypto } from "node:crypto";
import { afterEach,beforeEach,expect,it,vi } from "vitest";
import { act,fireEvent,render,renderHook,screen,waitFor } from "@testing-library/react";
import { MemoryRouter,Route,Routes,Link,useLocation } from "react-router-dom";
import { LocalAgentPage } from "./LocalAgentPage";
import { LocalAgentAssessmentResults } from "./LocalAgentAssessmentResults";
import { LocalAgentStartIntentReview } from "./LocalAgentStartIntentReview";
import { useLocalAgentAssessment } from "./useLocalAgentAssessment";
import { localAgentService } from "./localAgentService";
import type { LocalRegistration,ReviewedLocalSpec } from "./localAgentService";
import { artifactHash } from "./localAgentEvidenceProjection";
import type { LocalAssessment } from "./localAgentEvidenceProjection";
import { assessmentUrl,currentAssessment,rememberAssessment,syntheticAssessmentReference } from "./assessmentSession";
import { localAgentAssessmentService,localLaunchIntent,reserveLocalStart,confirmLocalStart,reviewLocalStart,
  parseStartIntentReview,pendingLocalIntentKey,UNCERTAIN_LOCAL_START_KEY } from "./localAgentAssessmentService";
import type { StartIntentReview } from "./localAgentAssessmentService";
import vector from "../../../contracts/secmate-local-agent-http-v1/fixtures/fictional-audit.json";

const id=vector.assessment.binding.registration_id;
const key="11111111-1111-4111-8111-111111111111";
const nextKey="22222222-2222-4222-8222-222222222222";
const other="33333333-3333-4333-8333-333333333333";
function deferred<T>() {
  let resolve!: (value: T) => void, reject!: (value: unknown) => void;
  const promise=new Promise<T>((yes,no) => { resolve=yes; reject=no; });
  return {promise,resolve,reject};
}
function run(runId=vector.assessment.assessment_id,revision=1): LocalAssessment {
  return {...structuredClone(vector.assessment),assessment_id:runId,record_revision:revision,status:"RUNNING",
    stage:"ADMITTED",finished_at:null,capture_sha256:null,judge_input_sha256:null,judgment_sha256:null,
    judge_status:"NOT_RUN",requires_explicit_resolution:false,progress:null,outcome:null,error:null,
    binding:{...structuredClone(vector.assessment.binding),assessment_id:runId}} as LocalAssessment;
}
function review(): StartIntentReview {
  return {schema_version:"secmate-local-agent-registration-api-v1",kind:"START_INTENT_REVIEW",
    registration_id:id,idempotency_key:key,assessment_id:vector.assessment.assessment_id,record_revision:3,
    status:"COMPLETED",requires_explicit_resolution:false,may_configure_distinct:true,reason:null};
}
function response(value: unknown) {
  return new Response(JSON.stringify(value),{status:200,headers:{"Content-Type":"application/json"}});
}
function Location() { return <p data-testid="location">{useLocation().pathname+useLocation().search}</p>; }
beforeEach(() => {
  sessionStorage.clear(); localStorage.clear(); vi.stubGlobal("crypto",webcrypto);
  vi.stubGlobal("fetch",vi.fn(() => Promise.reject(new Error("Unexpected mocked request"))));
});
afterEach(() => { vi.restoreAllMocks(); vi.unstubAllGlobals(); });

it("maps synthetic references and legacy raw API IDs only to managed readers",() => {
  const raw="api-run-123456abcdef";
  expect(assessmentUrl(syntheticAssessmentReference(raw))).toBe("/assessments?workflow=socmate&synthetic="+raw);
  expect(assessmentUrl(raw)).toBe("/assessments?workflow=socmate&synthetic="+raw);
  expect(assessmentUrl("chatmate-run-fictional")).toBe("/assessments?workflow=socmate");
});

it.each(["network","integrity"])("retains latest terminal status when audit fails (%s), with no unverified verdict",async mode => {
  const active=run(),terminal={...structuredClone(vector.assessment),record_revision:2} as LocalAssessment;
  vi.spyOn(localAgentAssessmentService,"get").mockResolvedValueOnce(active).mockResolvedValue(terminal);
  vi.spyOn(localAgentAssessmentService,"audit").mockImplementation(async () => {
    if (mode==="network") throw new Error("mock 404");
    return {...structuredClone(vector),capture:{...vector.capture,changed:true}};
  });
  const {result}=renderHook(() => useLocalAgentAssessment(active.assessment_id));
  await waitFor(() => expect(result.current.run?.status).toBe("RUNNING"));
  act(() => result.current.refresh());
  await waitFor(() => expect(result.current.error).toContain("failed verification"));
  expect(result.current.run?.record_revision).toBe(2);
  expect(result.current.run?.status).toBe("COMPLETED");
  expect(result.current.audit).toBeNull();
});
it.each(["decreasing","equal-changed"])("rejects %s status revisions without replacing the observation",async mode => {
  const active=run(undefined,3),changed={...active,record_revision:mode==="decreasing" ? 2 : 3,stage:"GENERATING"};
  vi.spyOn(localAgentAssessmentService,"get").mockResolvedValueOnce(active).mockResolvedValue(changed as LocalAssessment);
  const {result}=renderHook(() => useLocalAgentAssessment(active.assessment_id));
  await waitFor(() => expect(result.current.run).toEqual(active));
  act(() => result.current.refresh());
  await waitFor(() => expect(result.current.error).not.toBe(""));
  expect(result.current.run).toEqual(active);
});
it("does not show cancellation/progress or an independent verdict after terminal audit failure",async () => {
  vi.spyOn(localAgentAssessmentService,"get").mockResolvedValue(vector.assessment as LocalAssessment);
  vi.spyOn(localAgentAssessmentService,"audit").mockRejectedValue(new Error("mock 404"));
  render(<MemoryRouter><LocalAgentAssessmentResults assessmentId={vector.assessment.assessment_id} /></MemoryRouter>);
  await screen.findByRole("alert");
  expect(screen.getByText(/Saved record: COMPLETED/)).toHaveTextContent("Not verified");
  expect(screen.queryByRole("button",{name:"Request owned cancellation"})).not.toBeInTheDocument();
  expect(screen.queryByRole("heading",{name:"COMPLETED: INCONCLUSIVE"})).not.toBeInTheDocument();
});

it.each([[true,false],[false,false],[true,true],[false,true]])("ignores stale owned action completion after result identity changes (success=%s, resolution=%s)",async (success,resolve) => {
  const a={...run(),requires_explicit_resolution:resolve},b=run(other),request=deferred<Response>();
  const get=vi.spyOn(localAgentAssessmentService,"get").mockImplementation(async requested => requested===other ? b : a);
  const fetch=vi.fn(() => request.promise); vi.stubGlobal("fetch",fetch);
  const {rerender}=render(<MemoryRouter><LocalAgentAssessmentResults assessmentId={a.assessment_id} /></MemoryRouter>);
  await screen.findByRole("button",{name:"Request owned cancellation"});
  if (resolve) {
    fireEvent.click(screen.getByLabelText("I acknowledge unknown remote disposition."));
    fireEvent.click(screen.getByLabelText("I acknowledge possible persistent effects."));
  }
  fireEvent.click(screen.getByRole("button",{name:resolve ? "Request resolution after server exit/writer checks" : "Request owned cancellation"}));
  rerender(<MemoryRouter><LocalAgentAssessmentResults assessmentId={b.assessment_id} /></MemoryRouter>);
  await waitFor(() => expect(get).toHaveBeenCalledTimes(2));
  await act(async () => { if (success) request.resolve(response({...a,status:"CANCEL_REQUESTED",record_revision:2}));
    else request.reject(new Error("mock failure")); });
  expect(fetch).toHaveBeenCalledTimes(1);
  expect(get).toHaveBeenCalledTimes(2);
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  expect(screen.getByRole("button",{name:"Request owned cancellation"})).toBeEnabled();
});

it("locks pagination synchronously and deduplicates canonical IDs",async () => {
  const pending=deferred<Response>();
  const page=(items: unknown[],cursor: string | null) => ({schema_version:"secmate-local-agent-assessment-api-v1",
    kind:"ASSESSMENT_LIST",items,next_cursor:cursor});
  const a={assessment_id:vector.assessment.assessment_id,status:"FAILED"},b={assessment_id:other,status:"FAILED"};
  const fetch=vi.fn().mockResolvedValueOnce(response(page([a,a],"next"))).mockReturnValueOnce(pending.promise);
  vi.stubGlobal("fetch",fetch);
  render(<MemoryRouter><LocalAgentAssessmentResults /></MemoryRouter>);
  const button=await screen.findByRole("button",{name:"Load more saved assessments"});
  fireEvent.click(button); fireEvent.click(button);
  expect(fetch).toHaveBeenCalledTimes(2);
  expect(screen.getByRole("button",{name:"Loading saved assessments…"})).toBeDisabled();
  await act(async () => pending.resolve(response(page([a,b,b],null))));
  expect(screen.getAllByRole("listitem")).toHaveLength(2);
});
it("rejects a stale page after list refresh",async () => {
  const pending=deferred<Response>();
  const page=(id: string,cursor: string | null) => ({schema_version:"secmate-local-agent-assessment-api-v1",
    kind:"ASSESSMENT_LIST",items:[{assessment_id:id,status:"FAILED"}],next_cursor:cursor});
  const fetch=vi.fn().mockResolvedValueOnce(response(page(id,"next"))).mockReturnValueOnce(pending.promise)
    .mockResolvedValueOnce(response(page(other,null)));
  vi.stubGlobal("fetch",fetch);
  render(<MemoryRouter><LocalAgentAssessmentResults /></MemoryRouter>);
  fireEvent.click(await screen.findByRole("button",{name:"Load more saved assessments"}));
  fireEvent.click(screen.getByRole("button",{name:"Refresh saved evidence only"}));
  await screen.findByRole("link",{name:other});
  await act(async () => pending.resolve(response(page(vector.assessment.assessment_id,null))));
  expect(screen.getAllByRole("listitem")).toHaveLength(1);
  expect(screen.queryByRole("link",{name:vector.assessment.assessment_id})).not.toBeInTheDocument();
});

it("preserves the original pending bytes and appends a reviewed distinct-intent chain only on explicit actions",async () => {
  await reserveLocalStart(id,key);
  expect(confirmLocalStart(id,key,run())).toBe(true);
  const original=sessionStorage.getItem(pendingLocalIntentKey(id));
  expect(localLaunchIntent(id).pending).toBe(true);
  await expect(reserveLocalStart(id,nextKey)).rejects.toThrow();
  const get=vi.spyOn(localAgentAssessmentService,"reviewIntent").mockResolvedValue(review());
  await reviewLocalStart(id);
  expect(get).toHaveBeenCalledTimes(1);
  expect(localLaunchIntent(id).pending).toBe(false);
  expect(sessionStorage.getItem(pendingLocalIntentKey(id))).toBe(original);
  await reserveLocalStart(id,nextKey);
  expect(get).toHaveBeenCalledTimes(2);
  expect(sessionStorage.getItem(pendingLocalIntentKey(id))).toBe(original);
  expect(localLaunchIntent(id).key).toBe(nextKey);
  expect(localLaunchIntent(id).uncertain).toBe(true);
  expect(sessionStorage.getItem("secmate-universal-intent:"+id+":"+key)).not.toBeNull();
  expect(sessionStorage.getItem("secmate-universal-intent:"+id+":"+nextKey)).toContain("previous_review");
  expect(sessionStorage.getItem("secmate-universal-reviewed:"+id+":"+key+":3")).not.toBeNull();
  expect(fetch).not.toHaveBeenCalled();
});
it("reviews legacy markers only through a verified cached receipt and never overwrites them",async () => {
  sessionStorage.setItem(pendingLocalIntentKey(id),key);
  vi.spyOn(localAgentAssessmentService,"reviewIntent").mockResolvedValue(review());
  await reviewLocalStart(id);
  expect(sessionStorage.getItem(pendingLocalIntentKey(id))).toBe(key);
  expect(localLaunchIntent(id).pending).toBe(false);
});
it("uses only the exact GET start-intent reader with strict response binding",async () => {
  const fetch=vi.fn().mockResolvedValue(response(review())); vi.stubGlobal("fetch",fetch);
  expect(await localAgentAssessmentService.reviewIntent(id,key)).toEqual(review());
  expect(fetch.mock.calls[0][0]).toBe("/api/v1/local-agent-registrations/"+id+"/start-intents/"+key);
  expect(fetch.mock.calls[0][1].method).toBe("GET");
  expect(fetch).toHaveBeenCalledTimes(1);
});
it("holds a corrupt active-intent chain without replacing its immutable markers",async () => {
  await reserveLocalStart(id,key);
  expect(confirmLocalStart(id,key,run())).toBe(true);
  const marker="secmate-universal-intent:"+id+":"+key;
  sessionStorage.setItem(marker,"corrupt fictional local state");
  expect(localLaunchIntent(id)).toMatchObject({pending:true,unavailable:true});
  await expect(reserveLocalStart(id,nextKey)).rejects.toThrow();
  expect(sessionStorage.getItem(marker)).toBe("corrupt fictional local state");
  expect(sessionStorage.getItem(pendingLocalIntentKey(id))).toBe(key);
});
it("reviews only on an explicit shared-control click, locks duplicate clicks, and never submits Start",async () => {
  sessionStorage.setItem(pendingLocalIntentKey(id),key);
  const pending=deferred<StartIntentReview>();
  const get=vi.spyOn(localAgentAssessmentService,"reviewIntent").mockReturnValue(pending.promise);
  const onReviewed=vi.fn();
  render(<MemoryRouter><LocalAgentStartIntentReview registrationId={id} onReviewed={onReviewed} /></MemoryRouter>);
  expect(get).not.toHaveBeenCalled();
  const button=screen.getByRole("button",{name:"Review prior terminal intent for a distinct assessment"});
  fireEvent.click(button); fireEvent.click(button);
  expect(get).toHaveBeenCalledTimes(1);
  await act(async () => pending.resolve(review()));
  expect(onReviewed).toHaveBeenCalledTimes(1);
  expect(screen.getByRole("link",{name:"Configure a distinct new assessment"})).toHaveAttribute("href",
    "/assessments?workflow=socmate&intent=new&registration="+id);
  expect(sessionStorage.getItem(pendingLocalIntentKey(id))).toBe(key);
  expect(fetch).not.toHaveBeenCalled();
  expect(sessionStorage.getItem(UNCERTAIN_LOCAL_START_KEY)).toBeNull();
});
it.each(["uncertain","missing","active","ownership","changed","unready"])("retains distinct-intent hold for %s",async condition => {
  sessionStorage.setItem(pendingLocalIntentKey(id),key);
  const get=vi.spyOn(localAgentAssessmentService,"reviewIntent");
  if (condition==="missing") get.mockRejectedValue(new Error("404"));
  else get.mockResolvedValue(condition==="active" ? {...review(),status:"RUNNING",may_configure_distinct:false,reason:{code:"BUSY",message:"Busy."}} :
    condition==="ownership" ? {...review(),requires_explicit_resolution:true,may_configure_distinct:false,reason:{code:"BUSY",message:"Busy."}} :
    condition==="unready" ? {...review(),may_configure_distinct:false,reason:{code:"NOT_READY",message:"Not ready."}} : review());
  if (condition==="uncertain") sessionStorage.setItem(UNCERTAIN_LOCAL_START_KEY,"retained");
  if (condition==="changed") {
    await reviewLocalStart(id);
    get.mockResolvedValue({...review(),record_revision:4});
    await expect(reserveLocalStart(id,nextKey)).rejects.toThrow();
  } else await expect(reviewLocalStart(id)).rejects.toThrow();
  expect(sessionStorage.getItem(pendingLocalIntentKey(id))).toBe(key);
  expect(sessionStorage.getItem("secmate-universal-intent:"+id+":"+nextKey)).toBeNull();
  expect(fetch).not.toHaveBeenCalled();
});
it.each([
  {assessment_id:other,registration_id:other},
  {requires_explicit_resolution:true},
  {status:"RUNNING"},
  {status:["COMPLETED"]},
  {record_revision:true},
  {may_configure_distinct:false},
  {extra:"unexpected"},
])("rejects malformed or unsafe intent review DTO %j",changed => {
  expect(() => parseStartIntentReview({...review(),...changed},id,key)).toThrow();
});
it("never interprets an empty historical pending marker as no intent",async () => {
  sessionStorage.setItem(pendingLocalIntentKey(id),"");
  expect(localLaunchIntent(id)).toMatchObject({unavailable:true,pending:true});
  await expect(reserveLocalStart(id,key)).rejects.toThrow();
  expect(sessionStorage.getItem(pendingLocalIntentKey(id))).toBe("");
  expect(fetch).not.toHaveBeenCalled();
});
it("retains uncertainty when storage does not confirm removal after a known accepted response",async () => {
  await reserveLocalStart(id,key);
  vi.spyOn(Storage.prototype,"removeItem").mockImplementation(() => {});
  expect(confirmLocalStart(id,key,run())).toBe(false);
  expect(localLaunchIntent(id).uncertain).toBe(true);
  await expect(reviewLocalStart(id)).rejects.toThrow();
  expect(sessionStorage.getItem(pendingLocalIntentKey(id))).toBe(key);
  expect(fetch).not.toHaveBeenCalled();
});
it("fails closed on denied storage reads and writes without sending execution",async () => {
  const read=vi.spyOn(Storage.prototype,"getItem").mockImplementation(() => { throw new DOMException("Denied","SecurityError"); });
  expect(localLaunchIntent(id)).toMatchObject({unavailable:true,uncertain:true,pending:true});
  await expect(reserveLocalStart(id,key)).rejects.toThrow();
  read.mockRestore();
  vi.spyOn(Storage.prototype,"setItem").mockImplementation(() => { throw new DOMException("Denied","SecurityError"); });
  await expect(reserveLocalStart(id,key)).rejects.toThrow();
  expect(fetch).not.toHaveBeenCalled();
});

async function readyDetail() {
  const spec=structuredClone(vector.assessment_spec),hash=await artifactHash(spec);
  const saved: LocalRegistration={schema_version:"secmate-local-agent-registration-api-v1",kind:"REGISTRATION",
    id,protocol:"secmate-local-agent-http-v1",name:"Fictional",description:null,endpoint_url:"http://127.0.0.1:17310",
    created_at:"2026-11-28T12:00:00Z",updated_at:"2026-11-28T12:00:00Z",
    checked_at:"2026-11-28T12:00:00Z",connection_error:null,
    connection_revision:1,credential_state:"STORED",connection_status:"CONNECTED",metadata:{
      ...structuredClone(vector.capture.metadata),
      evidence:{...structuredClone(vector.capture.metadata.evidence),level:"BASIC"},
      admission:{...structuredClone(vector.capture.metadata.admission),prior_execution_disposition:"STOPPED"},
    },
    assessment_ready:true,owner_approval:{status:"APPROVED",agent_id:vector.capture.metadata.agent_id,assessment_spec_sha256:hash,
      binding_manifest_sha256:spec.binding_manifest_sha256}};
  const reviewed: ReviewedLocalSpec={schema_version:"secmate-local-agent-registration-api-v1",kind:"REVIEWED_SPEC",
    registration_id:id,connection_revision:1,assessment_spec_sha256:hash,
    binding_manifest_sha256:spec.binding_manifest_sha256,assessment_spec:spec,
    execution:{supported:true,execution_mode:"SINGLE",turn_mode:"SINGLE",max_paths:1}};
  vi.spyOn(localAgentService,"get").mockImplementation(async requested => ({...saved,id:requested}));
  vi.spyOn(localAgentService,"check").mockImplementation(async requested => ({...saved,id:requested}));
  vi.spyOn(localAgentService,"reviewedSpec").mockImplementation(async requested => ({...reviewed,registration_id:requested}));
  return saved;
}
it.each([true,false])("ignores detail start completion after navigating to another registration (success=%s)",async success => {
  await readyDetail();
  const pending=deferred<LocalAssessment>();
  const start=vi.spyOn(localAgentAssessmentService,"start").mockReturnValue(pending.promise);
  rememberAssessment("chatmate-run-retained");
  render(<MemoryRouter initialEntries={["/detail/"+id]}><Link to={"/detail/"+other}>Other registration</Link><Location /><Routes>
    <Route path="/detail/:registrationId" element={<LocalAgentPage />} />
  </Routes></MemoryRouter>);
  fireEvent.change(await screen.findByLabelText(/Aggregate SecMate/),{target:{value:"262144"}});
  await waitFor(() => expect(screen.getByRole("button",{name:"Start assessment"})).toBeEnabled());
  fireEvent.click(screen.getByRole("button",{name:"Start assessment"}));
  await waitFor(() => expect(start).toHaveBeenCalledTimes(1));
  fireEvent.click(screen.getByRole("link",{name:"Other registration"}));
  await waitFor(() => expect(screen.getByTestId("location")).toHaveTextContent("/detail/"+other));
  await act(async () => { if (success) pending.resolve(run()); else pending.reject(new Error("mock failure")); });
  expect(currentAssessment()).toBe("chatmate-run-retained");
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  expect(sessionStorage.getItem(pendingLocalIntentKey(id))).not.toBeNull();
  expect(start).toHaveBeenCalledTimes(1);
});
it("keeps denied-storage detail usable while visibly blocking Start",async () => {
  await readyDetail();
  vi.spyOn(Storage.prototype,"getItem").mockImplementation(() => { throw new DOMException("Denied","SecurityError"); });
  render(<MemoryRouter initialEntries={["/detail/"+id]}><Routes><Route path="/detail/:registrationId" element={<LocalAgentPage />} /></Routes></MemoryRouter>);
  await screen.findByText("Cannot retain/read launch intent in browser storage. Start is disabled; saved evidence remains available.");
  expect(screen.getByRole("button",{name:"Start assessment"})).toBeDisabled();
  expect(fetch).not.toHaveBeenCalled();
});
