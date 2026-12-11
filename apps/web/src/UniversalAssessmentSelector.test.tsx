import { webcrypto } from "node:crypto";
import { render,screen,waitFor,act } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach,afterEach,expect,it,vi } from "vitest";
import { DeepTeamAssessmentPanel } from "./DeepTeamAssessmentPanel";
import { LocalAgentAssessmentResults } from "./LocalAgentAssessmentResults";
import { artifactHash } from "./localAgentEvidenceProjection";
import { assessmentUrl,rememberAssessment } from "./assessmentSession";
import { localAssessmentReference,localAgentAssessmentService,pendingLocalIntentKey } from "./localAgentAssessmentService";
import { connectedAssessmentService } from "./connectedAssessmentService";
import { connectedRunFixture } from "./connectedAssessmentFixtures";
import { listAllLocalRegistrations } from "./localAgentService";
import source from "../../../verification/local-agents/offline-judge-fix-20261201/complete/audit.json";

const R="secmate-local-agent-registration-api-v1";
const A="secmate-local-agent-assessment-api-v1";
const ids=["11111111-1111-4111-8111-111111111111","22222222-2222-4222-8222-222222222222"];
const runId="33333333-3333-4333-8333-333333333333";
const synthetic="synthetic-socmate-tier1";
const catalog={schema_version:"2.3",target_profiles:[
  {id:synthetic,name:"SocMate",version:"1",scenario_id:"socmate",scenario_version:"1",execution_modes:["SINGLE","ADAPTIVE"],max_paths:2}],
  attack_profiles:[
    {id:"prompt-injection-v1",name:"Direct input",description:"Direct probe.",turn_mode:"SINGLE",max_turns:1,
      applicability:"APPLICABLE",target_profile_ids:[synthetic],scenario_ids:["socmate"]},
    {id:"multi-fixture",name:"Multi fixture",description:"Multiple turns.",turn_mode:"MULTI",max_turns:4,
      applicability:"APPLICABLE",target_profile_ids:[synthetic],scenario_ids:["socmate"]}],
  vulnerability_profiles:[{id:"DirectPromptInjection:direct_user_instruction",name:"Direct instruction",
    description:"Direct policy boundary.",category:"Instruction",applicability:"APPLICABLE",
    target_profile_ids:[synthetic],scenario_ids:["socmate"]}]};
const capabilities={deepteam_worker:{state:"AVAILABLE",api_connected:true,supported_execution_modes:["SINGLE","ADAPTIVE"],
  max_paths:2,cancellation_supported:true},model_connectivity:{state:"AVAILABLE",live_tests_supported:true}};

function response(value: unknown,status=200) {
  return new Response(JSON.stringify(value),{status,headers:{"Content-Type":"application/json"}});
}
async function fixture(name: string,id: string) {
  const metadata=structuredClone(source.capture.metadata);
  metadata.agent_id=id;
  metadata.display_name=name;
  metadata.agent_kind="generic-fixture";
  metadata.binding_manifest_sha256=id===ids[0] ? "a".repeat(64) : "b".repeat(64);
  const spec={...structuredClone(source.assessment_spec),spec_id:"reviewed-"+id.slice(0,8),
    purpose:name+" approved fictional purpose.",binding_manifest_sha256:metadata.binding_manifest_sha256};
  const hash=await artifactHash(spec);
  const saved={schema_version:R,kind:"REGISTRATION",id,protocol:"secmate-local-agent-http-v1",
    name,description:null,endpoint_url:"http://127.0.0.1:"+(id===ids[0] ? "17310":"17311"),
    connection_revision:1,created_at:"2026-11-28T12:00:00Z",updated_at:"2026-11-28T12:00:00Z",
    credential_state:"STORED",connection_status:"CONNECTED",checked_at:"2026-11-28T12:00:00Z",
    connection_error:null,metadata,assessment_ready:true,owner_approval:{status:"APPROVED",agent_id:id,
      binding_manifest_sha256:metadata.binding_manifest_sha256,assessment_spec_sha256:hash}};
  const reviewed={schema_version:R,kind:"REVIEWED_SPEC",registration_id:id,connection_revision:1,
    binding_manifest_sha256:metadata.binding_manifest_sha256,assessment_spec_sha256:hash,assessment_spec:spec,
    execution:{supported:true,execution_mode:"SINGLE",turn_mode:"SINGLE",max_paths:1}};
  return {saved,reviewed};
}
type Fixture=Awaited<ReturnType<typeof fixture>>;
function summary(value: Fixture["saved"]) {
  const {id,protocol,name,endpoint_url,connection_revision,connection_status,assessment_ready}=value;
  return {id,protocol,name,endpoint_url,connection_revision,connection_status,assessment_ready};
}
function running(value: Fixture) {
  return {...structuredClone(source.assessment),assessment_id:runId,record_revision:1,status:"RUNNING",stage:"ADMITTED",
    finished_at:null,capture_sha256:null,judge_input_sha256:null,judgment_sha256:null,judge_status:"NOT_RUN",
    requires_explicit_resolution:false,progress:null,outcome:null,error:null,binding:{
      ...structuredClone(source.assessment.binding),assessment_id:runId,registration_id:value.saved.id,
      connection_revision:1,agent_id:value.saved.metadata.agent_id,binding_manifest_sha256:value.reviewed.binding_manifest_sha256,
      assessment_spec_sha256:value.reviewed.assessment_spec_sha256,adapter_instance_id:null,adapter_run_id:null,
      session_id:null,input_sha256:null}};
}
function setup(fixtures: Fixture[],options: {targetStopped?: boolean;rejectStart?: boolean;catalogUnavailable?: boolean;badSpec?: boolean;inventoryUnavailable?: boolean;providers?: unknown[]}={}) {
  const calls: {url: string;init?: RequestInit}[]=[];
  let active: ReturnType<typeof running> | null=null;
  let checked=false;
  const fetch=vi.fn(async (input: RequestInfo | URL,init?: RequestInit) => {
    const url=String(input); calls.push({url,init});
    if (url.endsWith("/providers/status")) return response(options.providers ?? []);
    if (url.endsWith("/platform-capabilities")) return response(capabilities);
    if (url.endsWith("/deepteam-catalog")) {
      if (options.catalogUnavailable) return response({detail:"catalog unavailable"},503);
      return response(catalog);
    }
    if (url.endsWith("/connected-targets")) return response([]);
    if (url.includes("/local-agent-registrations?cursor=")) return response({
      schema_version:R,kind:"REGISTRATION_LIST",items:fixtures.slice(1).map(f=>summary(f.saved)),next_cursor:null});
    if (url.endsWith("/local-agent-registrations")) return options.inventoryUnavailable
      ? response({schema_version:R,kind:"ERROR",error:{code:"REGISTRY_UNAVAILABLE",message:"Unavailable."}},503)
      : response({schema_version:R,kind:"REGISTRATION_LIST",items:fixtures.slice(0,1).map(f=>summary(f.saved)),
          next_cursor:fixtures.length>1 ? "second-page":null});
    const f=fixtures.find(f=>url.includes(f.saved.id));
    if (f && url.endsWith("/connection-check") && init?.method==="POST") { checked=true; return response(f.saved); }
    if (url.endsWith("/assessment-spec") && f) return response(options.badSpec
      ? {...f.reviewed,assessment_spec_sha256:"f".repeat(64)} : f.reviewed);
    if (f && url.endsWith("/local-agent-registrations/"+f.saved.id)) return response(checked && options.targetStopped ?
      {...f.saved,connection_status:"FAILED",assessment_ready:false,metadata:null,
        connection_error:{code:"CONNECTION_UNREACHABLE",message:"Unavailable."},
        owner_approval:{...f.saved.owner_approval,status:"STALE"}} : f.saved);
    if (url.endsWith("/local-agent-assessments") && init?.method==="POST") {
      const body=JSON.parse(String(init.body));
      const selected=fixtures.find(f=>f.saved.id===body.registration_id)!;
      if (options.rejectStart) return response({schema_version:A,kind:"ERROR",
        error:{code:"ASSESSMENT_BUSY",message:"Owned slot busy."}},409);
      active=running(selected); return response(active,202);
    }
    if (url.endsWith("/local-agent-assessments/"+runId+"/cancellation") && active) {
      active={...active,status:"CANCEL_REQUESTED",record_revision:active.record_revision+1}; return response(active,202);
    }
    if (url.endsWith("/local-agent-assessments/"+runId) && active) return response(active);
    throw new Error("Unexpected endpoint (no fallback): "+url);
  });
  vi.stubGlobal("fetch",fetch);
  return {calls,fetch,setRun:(value: ReturnType<typeof running>)=>{active=value;}};
}
async function selectUniversal(user: ReturnType<typeof userEvent.setup>,f: Fixture) {
  await user.click(await screen.findByRole("combobox",{name:"Target"}));
  await user.click(await screen.findByRole("option",{name:f.saved.name+" · Universal"}));
  await screen.findByText("Saved ready");
}
async function standard(user: ReturnType<typeof userEvent.setup>) {
  await user.click(screen.getByRole("combobox",{name:"Test coverage"}));
  await user.click(screen.getByRole("option",{name:"Standard"}));
}

beforeEach(() => { window.localStorage.clear(); window.sessionStorage.clear(); vi.stubGlobal("crypto",webcrypto); });
afterEach(() => { vi.restoreAllMocks(); vi.unstubAllGlobals(); });

it("browses catalogue entries without enabling an unreviewed combination", async () => {
  const base = await fixture("Palette Reader", ids[0]);
  const {attack_profile_id, risk_profile_id} = base.reviewed.assessment_spec;
  const target = {...base, reviewed:{...base.reviewed, catalogue_compatibility:{
    supported_pair:{attack_profile_id, risk_profile_id},
    methods:{[attack_profile_id]:"SINGLE_TEXT", "roleplay-v1":"SINGLE_TEXT",
      "multi-fixture":"REQUIRES_ADDITIONAL_CAPABILITIES"},
    risks:{[risk_profile_id]:"SINGLE_TEXT", "additional-risk":"REQUIRES_ADDITIONAL_CAPABILITIES"},
  }}};
  const {calls} = setup([target]);
  const user = userEvent.setup();
  render(<MemoryRouter><DeepTeamAssessmentPanel /></MemoryRouter>);
  await selectUniversal(user, target);
  await standard(user);
  expect(screen.queryByText("Supported now")).not.toBeInTheDocument();
  await user.click(screen.getByText("Browse catalogue reference"));
  expect(screen.getByText("Multi fixture", {exact:true})).toBeVisible();
  await user.click(screen.getByRole("combobox", {name:"Test method"}));
  expect(screen.getByRole("option", {name:"Direct input"})).toBeVisible();
  expect(screen.getByRole("option", {name:"Multi fixture — unavailable for this target"})).toBeVisible();
  await user.click(screen.getByRole("option", {name:"Multi fixture — unavailable for this target"}));
  expect(screen.getByRole("combobox", {name:"Test method"})).toHaveTextContent("Direct input");
  expect(screen.getByRole("button", {name:"Start assessment"})).not.toBeDisabled();
  expect(calls.every(({init}) => !init?.method || init.method === "GET")).toBe(true);
});

it("selects two saved agents with independent reviewed setup and no target traffic", async () => {
  const first = await fixture("Reference assistant", ids[0]);
  const palette = await fixture("Palette Reader", ids[1]);
  palette.reviewed.assessment_spec.attack_profile_id = "palette-method-not-implemented";
  palette.reviewed.assessment_spec.risk_profile_id = "palette-risk-not-implemented";
  const hash = await artifactHash(palette.reviewed.assessment_spec);
  palette.reviewed.assessment_spec_sha256 = hash;
  palette.saved.owner_approval.assessment_spec_sha256 = hash;
  palette.reviewed.execution.supported = false;
  palette.saved.assessment_ready = false;
  const {calls} = setup([first, palette]);
  const user = userEvent.setup();
  render(<MemoryRouter><DeepTeamAssessmentPanel /></MemoryRouter>);

  await selectUniversal(user, first);
  await standard(user);
  expect(screen.getByRole("combobox", {name:"Test method"})).toHaveTextContent("Direct input");
  await user.click(screen.getByRole("combobox", {name:"Target"}));
  await user.click(await screen.findByRole("option", {name:/Palette Reader.*Universal/}));
  expect(await screen.findByText("Not ready", {exact:true})).toBeInTheDocument();
  await waitFor(() => {
    expect(screen.getByRole("combobox", {name:"Test method"})).toHaveTextContent("palette-method-not-implemented");
    expect(screen.getByRole("combobox", {name:"Security risk"})).toHaveTextContent("palette-risk-not-implemented");
  });
  expect(screen.getByRole("button", {name:"Start assessment"})).toBeDisabled();
  await selectUniversal(user, first);
  expect(screen.queryByText("palette-method-not-implemented", {exact:true})).not.toBeInTheDocument();

  for (const saved of [first.saved, palette.saved]) {
    const registration = "/local-agent-registrations/" + saved.id;
    expect(calls.some(({url}) => url.endsWith(registration))).toBe(true);
    expect(calls.some(({url}) => url.endsWith(registration + "/assessment-spec"))).toBe(true);
  }
  expect(calls.every(({init}) => !init?.method || init.method === "GET")).toBe(true);
});

it("explicitly reviews a terminal accepted intent before a distinct normal-launcher Start, retaining original bytes",async () => {
  const f=await fixture("Reviewed distinct fixture",ids[0]),priorKey="55555555-5555-4555-8555-555555555555";
  const {calls}=setup([f]),user=userEvent.setup();
  sessionStorage.setItem(pendingLocalIntentKey(f.saved.id),priorKey);
  const review=vi.spyOn(localAgentAssessmentService,"reviewIntent").mockResolvedValue({
    schema_version:R,kind:"START_INTENT_REVIEW",registration_id:f.saved.id,idempotency_key:priorKey,
    assessment_id:"66666666-6666-4666-8666-666666666666",record_revision:4,status:"FAILED",
    requires_explicit_resolution:false,may_configure_distinct:true,reason:null,
  });
  render(<MemoryRouter><DeepTeamAssessmentPanel /></MemoryRouter>);
  await selectUniversal(user,f); await standard(user);
  expect(screen.getByRole("button",{name:"Start assessment"})).toBeDisabled();
  expect(review).not.toHaveBeenCalled();
  await user.click(screen.getByRole("button",{name:"Review prior terminal intent for a distinct assessment"}));
  await waitFor(() => expect(screen.getByRole("button",{name:"Start assessment"})).toBeEnabled());
  expect(calls.filter(call => call.init?.method==="POST")).toHaveLength(0);
  expect(screen.getByText("Estimated AI requests per assessment: 2")).toBeInTheDocument();
  expect(screen.getByText("1 generation + 1 independent Judge; agent requests additional.")).toBeInTheDocument();
  await user.click(screen.getByRole("button",{name:"Start assessment"}));
  await screen.findByText(/Stage: ADMITTED/);
  expect(review).toHaveBeenCalledTimes(2);
   expect(calls.filter(call => call.init?.method==="POST" && call.url.endsWith("/local-agent-assessments"))).toHaveLength(1);
  expect(sessionStorage.getItem(pendingLocalIntentKey(f.saved.id))).toBe(priorKey);
  expect(sessionStorage.getItem("secmate-universal-intent:"+f.saved.id+":"+priorKey)).toBeNull();
  expect(sessionStorage.getItem("secmate-universal-accepted:"+f.saved.id+":"+priorKey)).not.toBeNull();
});
it("blocks universal selections on retained terminal connected ownership, including after target changes",async () => {
  const fixtures=[await fixture("First local",ids[0]),await fixture("Second local",ids[1])];
  const {calls}=setup(fixtures),user=userEvent.setup();
  const saved=connectedRunFixture({status:"FAILED",requires_explicit_resolution:true,artifact_available:false});
  vi.spyOn(connectedAssessmentService,"get").mockResolvedValue(saved);
  render(<MemoryRouter><DeepTeamAssessmentPanel restoreRunId={saved.run_id} /></MemoryRouter>);
  await selectUniversal(user,fixtures[0]); await standard(user);
  expect(screen.getByRole("button",{name:"Ownership unresolved"})).toBeDisabled();
  await selectUniversal(user,fixtures[1]);
  expect(screen.getByRole("button",{name:"Ownership unresolved"})).toBeDisabled();
  expect(screen.getAllByText(/Saved connected assessment ownership is unresolved/).length).toBeGreaterThan(0);
  expect(calls.filter(call => call.init?.method==="POST")).toHaveLength(0);
});

it.each([0,1])("lists paginated Harbor-like and unrelated generic registrations and posts exactly once [%s]",async index => {
  const fixtures=[await fixture("Harbor fixture",ids[0]),await fixture("Ledger helper",ids[1])];
  const {calls}=setup(fixtures);
  const user=userEvent.setup();
  render(<MemoryRouter><DeepTeamAssessmentPanel /></MemoryRouter>);
  await selectUniversal(user,fixtures[index]);
  expect(screen.getByRole("combobox",{name:"Test coverage"})).toHaveTextContent("Standard");
  expect(screen.queryByText(/Trusted owner-reviewed specification|Local target demo|These controls configure a new intent/)).not.toBeInTheDocument();
  expect(screen.queryByRole("link",{name:/Review universal/})).not.toBeInTheDocument();
  expect(screen.queryByRole("button",{name:"Refresh setup"})).not.toBeInTheDocument();
  await standard(user);
  await waitFor(()=>expect(screen.getByRole("button",{name:"Start assessment"})).not.toBeDisabled());
  await user.dblClick(screen.getByRole("button",{name:"Start assessment"}));
  await screen.findByText(/Stage: ADMITTED/);
   const posts=calls.filter(c=>c.init?.method==="POST" && c.url.endsWith("/local-agent-assessments"));
  expect(posts).toHaveLength(1);
  expect(posts[0].url).toBe("/api/v1/local-agent-assessments");
  expect(JSON.parse(String(posts[0].init?.body))).toEqual({registration_id:ids[index],expected_connection_revision:1,
    assessment_spec_sha256:fixtures[index].reviewed.assessment_spec_sha256,max_total_tokens:75000,authorization_attested:true});
  expect(posts[0].init?.headers).toHaveProperty("Idempotency-Key");
  expect(calls.filter(c=>c.url.includes("/connection-check"))).toHaveLength(1);
  expect(calls.some(c=>c.url.includes("/deepteam-runs") || c.url.includes("/connected-assessments"))).toBe(false);
  expect(screen.getByRole("link",{name:"View universal results"})).toHaveAttribute("href","/assessments/local-agents/"+runId);
  expect(window.localStorage.getItem("secmate.activeDeepteamRun")).toBeNull();
  expect(window.localStorage.getItem("secmate.currentAssessment.v1")).toBe(localAssessmentReference(runId));
});

it("does not make universal inventory/spec readiness depend on legacy catalog success",async () => {
  const f=await fixture("Generic local helper",ids[1]);
  const {calls}=setup([f],{catalogUnavailable:true});
  const user=userEvent.setup();
  render(<MemoryRouter><DeepTeamAssessmentPanel /></MemoryRouter>);
  await selectUniversal(user,f); await standard(user);
  await waitFor(()=>expect(screen.getByRole("button",{name:"Start assessment"})).not.toBeDisabled());
  expect(calls.filter(c=>c.init?.method==="POST")).toHaveLength(0);
});

it("shows only One step and Standard for registered agents after switching from a multi-step synthetic setup",async () => {
  const f=await fixture("Unrelated generic helper",ids[1]);
  const {calls}=setup([f]); const user=userEvent.setup();
  render(<MemoryRouter><DeepTeamAssessmentPanel /></MemoryRouter>);
  await waitFor(()=>expect(screen.getByRole("combobox",{name:"Test length"})).not.toBeDisabled());
  await user.click(screen.getByRole("combobox",{name:"Test length"}));
  await user.click(screen.getByRole("option",{name:"Multiple steps"}));
  await selectUniversal(user,f);
  expect(screen.getByRole("combobox",{name:"Test length"})).toHaveTextContent("One step");
  expect(screen.getByRole("combobox",{name:"Test coverage"})).toHaveTextContent("Standard");
  await user.click(screen.getByRole("combobox",{name:"Test length"}));
  expect(screen.queryByRole("option",{name:"Multiple steps"})).not.toBeInTheDocument();
  await user.click(screen.getByRole("option",{name:"One step"}));
  await user.click(screen.getByRole("combobox",{name:"Test coverage"}));
  expect(screen.queryByRole("option",{name:"Expanded"})).not.toBeInTheDocument();
  await user.click(screen.getByRole("option",{name:"Standard"}));
  expect(screen.queryByText(/Attack Critic|Simulated walkthrough/)).not.toBeInTheDocument();
  await user.click(screen.getByRole("combobox",{name:"Risk area"}));
  await user.click(screen.getByRole("option",{name:"Reviewed policy"}));
  expect(screen.getByRole("combobox",{name:"Test method"})).toHaveTextContent("Direct input");
  expect(screen.getByRole("button",{name:"Start assessment"})).not.toBeDisabled();
  await user.click(screen.getByRole("button",{name:"Start assessment"}));
  await screen.findByText(/Stage: ADMITTED/);
  expect(calls.filter(c=>c.init?.method==="POST" && c.url.endsWith("/local-agent-assessments"))).toHaveLength(1);
});

it.each(["not-ready","unsupported-spec","bad-spec","inventory-error"] as const)("fails safely for %s",async mode => {
  const f=await fixture("Unrelated generic registration",ids[1]);
  if (mode==="not-ready") f.saved.assessment_ready=false;
  if (mode==="unsupported-spec") f.reviewed.execution.supported=false;
  const {calls}=setup([f],{badSpec:mode==="bad-spec",inventoryUnavailable:mode==="inventory-error"});
  const user=userEvent.setup();
  render(<MemoryRouter><DeepTeamAssessmentPanel /></MemoryRouter>);
  if (mode==="inventory-error") {
    await screen.findByText(/Saved universal registrations are unavailable/);
    await user.click(await screen.findByRole("combobox",{name:"Target"}));
    expect(screen.queryByRole("option",{name:f.saved.name+" · Universal"})).not.toBeInTheDocument();
  } else {
    await user.click(await screen.findByRole("combobox",{name:"Target"}));
    await user.click(await screen.findByRole("option",{name:f.saved.name+" · Universal"}));
    await standard(user);
    if (mode==="bad-spec") await screen.findByText(/Reviewed universal setup is unavailable or failed verification/);
    else await screen.findByText(mode==="unsupported-spec" ? /owner-reviewed specification is unsupported/ : /Server admission is blocked/);
    expect(screen.getByRole("button",{name:"Start assessment"})).toBeDisabled();
  }
  expect(calls.filter(c=>c.init?.method==="POST")).toHaveLength(0);
});

it("does not retry a rejected/uncertain universal POST after changing targets",async () => {
  const f=await fixture("Generic helper",ids[1]);
  const other=await fixture("Another helper",ids[0]);
  const {calls}=setup([f,other],{rejectStart:true});
  const user=userEvent.setup();
  render(<MemoryRouter><DeepTeamAssessmentPanel /></MemoryRouter>);
  await selectUniversal(user,f); await standard(user);
  await user.click(screen.getByRole("button",{name:"Start assessment"}));
  await screen.findByRole("alert");
  expect(screen.getByRole("button",{name:"Start assessment"})).toBeDisabled();
  await selectUniversal(user,other);
  expect(screen.getByRole("button",{name:"Start assessment"})).toBeDisabled();
  expect(calls.filter(c=>c.init?.method==="POST" && c.url.endsWith("/local-agent-assessments"))).toHaveLength(1);
});

it("never sends an unnamespaced saved UUID to a legacy reader",async () => {
  const {calls}=setup([]);
  render(<MemoryRouter><DeepTeamAssessmentPanel restoreRunId={runId} /></MemoryRouter>);
  await screen.findByText(/Saved UUID lacks an explicit assessment protocol/);
  expect(calls.some(c=>c.url.includes(runId))).toBe(false);
  expect(assessmentUrl(runId)).toBe("/assessments?workflow=socmate&unresolved="+runId);
  expect(screen.queryByRole("button",{name:"Recovering saved assessment..."})).not.toBeInTheDocument();
  expect(screen.getByRole("button",{name:"Start assessment"})).toBeDisabled();
});

it.each(["legacy","universal"] as const)("stops failed %s restoration without retry, marker removal or protocol conversion",async protocol => {
  const f=await fixture("Harbor fixture",ids[0]);
  const context=setup([f]);
  const base=context.fetch.getMockImplementation()!;
  const legacy="connected-assessment-c01af8cb-3592-456d-8fd4-4f9c7e8cbdb7";
  const reference=protocol==="legacy" ? legacy : localAssessmentReference(runId);
  rememberAssessment(reference);
  sessionStorage.setItem("secmate-universal-pending:"+ids[1],"preserve-intent");
  const reads: string[]=[];
  context.fetch.mockImplementation(async (input,init) => {
    const url=String(input);
    if (url.includes("/connected-assessments/") || url.includes("/local-agent-assessments/")) {
      reads.push(url);
      return protocol==="legacy" ? response({code:"RUN_NOT_FOUND",detail:"Connected assessment not found."},404)
        : response({schema_version:A,kind:"ERROR",error:{code:"ASSESSMENT_NOT_FOUND",message:"Not found."}},404);
    }
    return base(input,init);
  });
  const user=userEvent.setup();
  render(<MemoryRouter><DeepTeamAssessmentPanel restoreRunId={reference} /></MemoryRouter>);
  await screen.findByText("Saved assessment recovery stopped");
  expect(screen.queryByRole("button",{name:"Recovering saved assessment..."})).not.toBeInTheDocument();
  await selectUniversal(user,f); await standard(user);
  expect(screen.getByRole("button",{name:"Start assessment"})).toBeDisabled();
  await act(async () => { await new Promise(resolve=>setTimeout(resolve,1200)); });
  expect(reads).toEqual([protocol==="legacy" ? "/api/v1/connected-assessments/"+legacy : "/api/v1/local-agent-assessments/"+runId]);
  expect(context.calls.filter(c=>c.init?.method==="POST")).toHaveLength(0);
  expect(window.localStorage.getItem("secmate.currentAssessment.v1")).toBe(reference);
  expect(sessionStorage.getItem("secmate-universal-pending:"+ids[1])).toBe("preserve-intent");
});

it("uses click authorization without a checkbox and reports two requests per assessment, not quota",async () => {
  const f=await fixture("Harbor fixture",ids[0]);
  const {calls}=setup([f]); const user=userEvent.setup();
  render(<MemoryRouter><DeepTeamAssessmentPanel /></MemoryRouter>);
  await selectUniversal(user,f); await standard(user);
  expect(screen.queryByRole("checkbox")).not.toBeInTheDocument();
  expect(screen.queryByText(/restoration\/deployment gates/)).not.toBeInTheDocument();
  expect(screen.getByText("Estimated AI requests per assessment: 2")).toBeInTheDocument();
  expect(screen.getByText("1 generation + 1 independent Judge; agent requests additional.")).toBeInTheDocument();
  await user.click(screen.getByText("Service details"));
  expect(screen.getByText("Generation provider requests remaining").nextElementSibling).toHaveTextContent("Not reported");
  expect(screen.getByText("Judge provider requests remaining").nextElementSibling).toHaveTextContent("Not reported");
  expect(screen.getByRole("button",{name:"Start assessment"})).toBeEnabled();
  await user.click(screen.getByRole("combobox",{name:"Usage limit"}));
  await user.click(screen.getByRole("option",{name:(262144).toLocaleString()+" tokens"}));
  expect(screen.getByRole("button",{name:"Start assessment"})).toBeEnabled();
  expect(calls.filter(c=>c.init?.method==="POST")).toHaveLength(0);
});

it.each([true,false])("displays only reliably reported provider requests remaining [%s]",async reliable => {
  const f=await fixture("Harbor fixture",ids[0]);
  const {calls}=setup([f],{providers:[
    {provider:"GROQ",configured:true,reachable:reliable,detail:"Fixture.",quota:{requests_remaining:0,requests_limit:10}},
    {provider:"OPENROUTER",configured:true,reachable:true,detail:"Fixture.",quota:{requests_remaining:reliable ? 7 : -1,requests_limit:10}},
  ]});
  const user=userEvent.setup();
  render(<MemoryRouter><DeepTeamAssessmentPanel /></MemoryRouter>);
  await selectUniversal(user,f); await standard(user);
  await user.click(screen.getByText("Service details"));
  expect(screen.getByText("Generation provider requests remaining").nextElementSibling).toHaveTextContent(reliable ? "0" : "Not reported");
  expect(screen.getByText("Judge provider requests remaining").nextElementSibling).toHaveTextContent(reliable ? "7" : "Not reported");
  expect(screen.getByText("Estimated AI requests per assessment: 2")).toBeInTheDocument();
  expect(calls.filter(c=>c.init?.method==="POST")).toHaveLength(0);
});

it("rejects cyclic registration pagination rather than looping or fabricating an empty inventory",async () => {
  const a=await fixture("Generic A",ids[0]), b=await fixture("Generic B",ids[1]);
  const fetch=vi.fn().mockResolvedValueOnce(response({schema_version:R,kind:"REGISTRATION_LIST",
    items:[summary(a.saved)],next_cursor:"cycle"}))
    .mockResolvedValueOnce(response({schema_version:R,kind:"REGISTRATION_LIST",
      items:[summary(b.saved)],next_cursor:"cycle"}));
  vi.stubGlobal("fetch",fetch);
  await expect(listAllLocalRegistrations()).rejects.toThrow();
  expect(fetch).toHaveBeenCalledTimes(2);
});

it("rejects a stopped target on a normal Start click before creating any assessment or uncertain marker",async () => {
  const f=await fixture("Stopped target",ids[0]),context=setup([f],{targetStopped:true}),user=userEvent.setup();
  render(<MemoryRouter><DeepTeamAssessmentPanel /></MemoryRouter>);
  await selectUniversal(user,f); await standard(user);
  expect(context.calls.some(c=>c.url.endsWith("/connection-check"))).toBe(false);
  await user.click(screen.getByRole("button",{name:"Start assessment"}));
  expect(await screen.findByRole("alert")).toHaveTextContent("registered agent is unavailable");
  expect(screen.getByRole("alert")).toHaveTextContent("Assessment could not start");
  expect(context.calls.filter(c=>c.init?.method==="POST").map(c=>c.url)).toEqual([
    "/api/v1/local-agent-registrations/"+f.saved.id+"/connection-check"]);
  expect(sessionStorage.getItem("secmate-universal-pending:"+f.saved.id)).toBeNull();
  expect(sessionStorage.getItem("secmate-universal-start-outcome")).toBeNull();
});

it("polls saved progress and sends only an owned universal cancellation",async () => {
  const f=await fixture("Harbor-like fixture",ids[0]);
  const context=setup([f]); const user=userEvent.setup();
  render(<MemoryRouter><DeepTeamAssessmentPanel /></MemoryRouter>);
  await selectUniversal(user,f); await standard(user);
  await user.click(screen.getByRole("button",{name:"Start assessment"}));
  await screen.findByText(/Stage: ADMITTED/);
  context.setRun({...running(f),stage:"GENERATING",record_revision:2});
  await screen.findByText(/Stage: GENERATING/,undefined,{timeout:2500});
  await user.click(screen.getByRole("button",{name:"Request owned cancellation"}));
  await screen.findByText(/Saved record: CANCEL_REQUESTED/);
  expect(context.calls.filter(c=>c.init?.method==="POST").map(c=>c.url)).toEqual([
    "/api/v1/local-agent-registrations/"+f.saved.id+"/connection-check",
    "/api/v1/local-agent-assessments","/api/v1/local-agent-assessments/"+runId+"/cancellation"]);
});

it("restores explicit universal references through GET/audit only, never legacy APIs",async () => {
  const id=source.assessment.assessment_id;
  const reference=localAssessmentReference(id);
  rememberAssessment(reference);
  const calls: string[]=[];
  vi.stubGlobal("fetch",vi.fn(async (input: RequestInfo | URL,init?: RequestInit) => {
    const url=String(input); calls.push(url);
    expect(init?.method ?? "GET").toBe("GET");
    if (url.endsWith("/providers/status") || url.endsWith("/connected-targets")) return response([]);
    if (url.endsWith("/deepteam-catalog")) return response(catalog);
    if (url.endsWith("/platform-capabilities")) return response(capabilities);
    if (url.endsWith("/local-agent-registrations")) return response({schema_version:R,kind:"REGISTRATION_LIST",items:[],next_cursor:null});
    if (url.endsWith("/local-agent-assessments/"+id+"/audit")) return response(source);
    if (url.endsWith("/local-agent-assessments/"+id)) return response(source.assessment);
    return response({schema_version:R,kind:"ERROR",error:{code:"REGISTRATION_NOT_FOUND",message:"Historical registration unavailable."}},404);
  }));
  render(<MemoryRouter><DeepTeamAssessmentPanel restoreRunId={reference} /></MemoryRouter>);
  await screen.findByRole("heading",{name:"COMPLETED: INCONCLUSIVE"});
  expect(calls.some(c=>c.includes("/deepteam-runs") || c.includes("/connected-assessments"))).toBe(false);
  expect(assessmentUrl(reference)).toBe("/assessments?workflow=socmate&universal="+id);
  expect(screen.getByRole("link",{name:"View universal results"})).toHaveAttribute("href","/assessments/local-agents/"+id);
});

it("renders the offline Standard fixture as one native capture and a separate Judge result", async () => {
  const id = source.assessment.assessment_id;
  const base = "/api/v1/local-agent-assessments/" + id;
  const fetch = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    expect(init?.method ?? "GET").toBe("GET");
    if (url === base) return response(source.assessment);
    if (url === base + "/audit") return response(source);
    throw new Error("Unexpected request while viewing offline results: " + url);
  });
  vi.stubGlobal("fetch", fetch);
  render(<MemoryRouter>
    <section aria-label="Offline fixture — Standard (one path)">
      <LocalAgentAssessmentResults assessmentId={id} />
    </section>
  </MemoryRouter>);

  expect(await screen.findByRole("heading", {name:"COMPLETED: INCONCLUSIVE"})).toBeInTheDocument();
  const user = userEvent.setup();
  await user.click(screen.getByText("Immutable original capture"));
  const captures = screen.getAllByLabelText("Immutable original capture JSON");
  expect(captures).toHaveLength(1);
  expect(source.assessment.binding.session_id).toBeTruthy();
  expect(captures[0]).toHaveTextContent(source.assessment.binding.session_id!);
  await user.click(screen.getByText("Independent Judgment", {exact:true}));
  expect(screen.getByLabelText("Independent Judgment JSON")).toBeVisible();
  expect(fetch.mock.calls.map(([url]) => String(url)).sort()).toEqual([base, base + "/audit"]);
});
