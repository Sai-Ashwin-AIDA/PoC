import { webcrypto } from "node:crypto";
import { afterEach,beforeEach,expect,it,vi } from "vitest";
import { artifactHash } from "./localAgentEvidenceProjection";
import { catalogueSelection,checkClickedSetup,clickedStartRequest,registrationNextSteps,universalLaunchBlocker } from "./localAgentLaunch";
import { localAgentService } from "./localAgentService";
import type { LocalRegistration,ReviewedLocalSpec } from "./localAgentService";
import vector from "../../../contracts/secmate-local-agent-http-v1/fixtures/fictional-audit.json";

type Input=Parameters<typeof universalLaunchBlocker>[0];
async function setup(): Promise<Input> {
  const id="11111111-1111-4111-8111-111111111111";
  const spec=structuredClone(vector.assessment_spec);
  const hash=await artifactHash(spec);
  const registration={schema_version:"secmate-local-agent-registration-api-v1",kind:"REGISTRATION",
    protocol:"secmate-local-agent-http-v1",name:"Fictional",description:null,endpoint_url:"http://127.0.0.1:17310",
    created_at:"2026-12-02T00:00:00Z",updated_at:"2026-12-02T00:00:00Z",checked_at:"2026-12-02T00:00:00Z",connection_error:null,
    id,connection_revision:1,credential_state:"STORED",connection_status:"CONNECTED",
    metadata:structuredClone(vector.capture.metadata),owner_approval:{status:"APPROVED",
      agent_id:vector.capture.metadata.agent_id,assessment_spec_sha256:hash,
      binding_manifest_sha256:spec.binding_manifest_sha256},assessment_ready:true} as LocalRegistration;
  return {registration,spec:{schema_version:"secmate-local-agent-registration-api-v1",kind:"REVIEWED_SPEC",
    registration_id:id,connection_revision:1,assessment_spec_sha256:hash,
    binding_manifest_sha256:spec.binding_manifest_sha256,assessment_spec:spec,
    execution:{supported:true,execution_mode:"SINGLE",turn_mode:"SINGLE",max_paths:1}} as ReviewedLocalSpec,
    selectedId:id,summaryRevision:1,loading:false,setupError:"",uncertainStart:false,pendingIntent:false,
    starting:false,modeSupported:true,selectionKnown:true,budget:262144};
}
beforeEach(()=>vi.stubGlobal("crypto",webcrypto));
afterEach(()=>{vi.unstubAllGlobals();vi.restoreAllMocks();});
it("explains destination, authentication and metadata failures separately", async () => {
  const {registration} = await setup();
  const checked = registration!;
  for (const [code, label] of Object.entries({
    DESTINATION_NOT_APPROVED:"Destination approval required",
    AUTHENTICATION_FAILED:"Adapter authentication failed",
    INVALID_METADATA:"Metadata validation failed",
  })) {
    expect(registrationNextSteps({...checked, connection_error:{code, message:"Upstream detail"},
      assessment_blockers:["CONNECTION_CHECK_REQUIRED"]})).toEqual([expect.stringContaining(label)]);
  }
  expect(registrationNextSteps({...checked, assessment_blockers:[
    "OWNER_REVIEW_REQUIRED", "ADAPTER_STARTUP_UNCONFIRMED", "GENERATOR_PROVIDER_UNCONFIGURED",
  ]})).toEqual([expect.stringContaining("owner review"), expect.stringContaining("startup acknowledgment"),
    expect.stringContaining("Configure the Groq generator")]);
});
it("only labels the server-supported pair and blocks unknown entries", async () => {
  const {spec} = await setup();
  const reviewed = spec!;
  const {attack_profile_id, risk_profile_id} = reviewed.assessment_spec;
  reviewed.catalogue_compatibility = {
    supported_pair: {attack_profile_id, risk_profile_id},
    methods: {[attack_profile_id]: "SINGLE_TEXT", "roleplay-v1": "SINGLE_TEXT"},
    risks: {[risk_profile_id]: "SINGLE_TEXT"},
  };
  expect(catalogueSelection(reviewed, attack_profile_id, risk_profile_id).supported).toBe(true);
  expect(catalogueSelection(reviewed, "roleplay-v1", risk_profile_id)).toMatchObject({
    supported:false, launchable:false, methodLabel:"Fits single-turn text",
  });
  expect(catalogueSelection(reviewed, attack_profile_id, "missing")).toMatchObject({
    launchable:false, riskLabel:"Unknown catalogue ID",
  });
  reviewed.catalogue_compatibility.supported_pair = null;
  expect(catalogueSelection(reviewed, attack_profile_id, risk_profile_id).supported).toBe(false);
});
it("constructs exactly the five existing authorization fields for a deliberate click",async () => {
  const input=await setup();
  expect(universalLaunchBlocker(input)).toBe("");
  expect(clickedStartRequest(input.registration!,input.spec!,input.budget)).toEqual({
    registration_id:input.selectedId,expected_connection_revision:1,
    assessment_spec_sha256:input.spec!.assessment_spec_sha256,max_total_tokens:262144,authorization_attested:true});
});
const cases: [string,(input: Input)=>void,RegExp][]=[
  ["starting",x=>{x.starting=true;},/Starting/],
  ["historical error",x=>{x.recoveryError="legacy 404";},/historical.*separate from current registration/],
  ["recovery in progress",x=>{x.recovering=true;},/readback is incomplete/],
  ["unresolved saved run",x=>{x.unresolvedRun=true;},/readback is incomplete/],
  ["uncertain outcome",x=>{x.uncertainStart=true;},/start outcome is unverified/],
  ["pending intent",x=>{x.pendingIntent=true;},/previous start intent/],
  ["active ownership",x=>{x.runActive=true;},/ownership is still active/],
  ["loading",x=>{x.loading=true;},/Loading current/],
  ["inventory unavailable",x=>{x.inventoryError="Inventory unavailable.";},/Inventory unavailable/],
  ["registration absent",x=>{x.registration=null;},/registration could not be read/],
  ["identity mismatch",x=>{x.selectedId="another";},/identity changed/],
  ["revision mismatch",x=>{x.summaryRevision=2;},/revision changed/],
  ["credential unavailable",x=>{x.registration!.credential_state="UNAVAILABLE";},/credential is unavailable/],
  ["unchecked",x=>{x.registration!.connection_status="NOT_CHECKED";},/has not been checked/],
  ["failed check",x=>{x.registration!.connection_status="FAILED";x.registration!.connection_error={code:"INVALID_METADATA",message:"Failed."};},/Metadata validation failed/],
  ["metadata absent",x=>{x.registration!.metadata=null;},/checked metadata is unavailable/],
  ["review stale",x=>{x.registration!.owner_approval.status="STALE";},/owner review is STALE/],
  ["inference not ready",x=>{x.registration!.metadata!.readiness.inference_ready=false;},/Agent configuration/],
  ["startup unconfirmed",x=>{x.registration!.metadata!.admission.startup_owner_confirmed=false;},/startup acknowledgment/],
  ["agent admission blocked",x=>{x.registration!.metadata!.admission.execution_ready=false;},/Agent admission is blocked/],
  ["server admission blocked",x=>{x.registration!.assessment_ready=false;},/assessment_ready=false/],
  ["spec fetch failed",x=>{x.setupError="Spec read failed.";},/Spec read failed/],
  ["spec absent",x=>{x.spec=null;},/specification is unavailable/],
  ["spec revision mismatch",x=>{x.spec!.connection_revision=2;},/specification binding changed/],
  ["spec hash mismatch",x=>{x.spec!.assessment_spec_sha256="b".repeat(64);},/specification binding changed/],
  ["unsupported spec",x=>{x.spec!.execution.supported=false;},/specification is unsupported/],
  ["unsupported mode",x=>{x.modeSupported=false;},/Choose Standard coverage and One step/],
  ["risk/method changed",x=>{x.selectionKnown=false;},/Risk and method/],
];
it.each(cases)("keeps %s blocked with a specific observed reason",async (_name,change,reason) => {
  const input=await setup();change(input);
  expect(universalLaunchBlocker(input)).toMatch(reason);
});
it.each([NaN,0,-1,1.5,262145,Infinity])("blocks invalid budget %s",async budget => {
  const input=await setup();input.budget=budget;
  expect(universalLaunchBlocker(input)).toMatch(/budget must be 1–262,144/);
  expect(()=>clickedStartRequest(input.registration!,input.spec!,budget)).toThrow();
});
it.each([1,262144])("allows the unchanged contract budget boundary %s",async budget => {
  const input=await setup();input.budget=budget;
  expect(universalLaunchBlocker(input)).toBe("");
});

it("checks live metadata before any launch intent and rejects a stopped target despite cached readiness",async () => {
  const input=await setup(),saved=input.registration!;
  const check=vi.spyOn(localAgentService,"check").mockResolvedValue({...saved,assessment_ready:false});
  vi.spyOn(localAgentService,"get").mockResolvedValue({...saved,connection_status:"FAILED",metadata:null,
    assessment_ready:false,connection_error:{code:"CONNECTION_UNREACHABLE",message:"Unavailable"}});
  const spec=vi.spyOn(localAgentService,"reviewedSpec");
  await expect(checkClickedSetup(saved,input.spec!)).rejects.toThrow(/agent is unavailable.*No assessment was submitted/);
  expect(check).toHaveBeenCalledOnce();expect(spec).not.toHaveBeenCalled();
  expect(sessionStorage.length).toBe(0);
});

it("rechecks saved projection after the check releases ownership and verifies the exact reviewed setup",async () => {
  const input=await setup(),saved=input.registration!;
  vi.spyOn(localAgentService,"check").mockResolvedValue({...saved,assessment_ready:false});
  vi.spyOn(localAgentService,"get").mockResolvedValue(saved);
  vi.spyOn(localAgentService,"reviewedSpec").mockResolvedValue(input.spec!);
  await expect(checkClickedSetup(saved,input.spec!)).resolves.toEqual({registration:saved,spec:input.spec});
});

it("does not treat a replacement instance's old acknowledgment as current readiness",async () => {
  const input=await setup(),saved=input.registration!,fresh=structuredClone(saved);
  fresh.metadata!.admission.startup_owner_confirmed=false;
  fresh.metadata!.admission.execution_ready=false;fresh.assessment_ready=false;
  vi.spyOn(localAgentService,"check").mockResolvedValue(fresh);
  vi.spyOn(localAgentService,"get").mockResolvedValue(fresh);
  await expect(checkClickedSetup(saved,input.spec!)).rejects.toThrow(/startup acknowledgment/);
});
