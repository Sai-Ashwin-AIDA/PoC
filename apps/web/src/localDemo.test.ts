import { webcrypto } from "node:crypto";
import { afterEach,beforeEach,expect,it,vi } from "vitest";
import source from "../../../contracts/secmate-local-agent-http-v1/fixtures/fictional-audit.json";

beforeEach(() => {
  vi.resetModules();vi.stubEnv("MODE","local-demo");vi.stubGlobal("crypto",webcrypto);
  sessionStorage.clear();
});
afterEach(() => {vi.restoreAllMocks();vi.unstubAllEnvs();vi.unstubAllGlobals();sessionStorage.clear();});

it("lets the demo Start click review a known terminal intent without a separate approval click",async () => {
  const service=await import("./localAgentAssessmentService");
  const {assessment}=await import("./localAgentEvidenceProjection");
  const record=assessment(structuredClone(source.assessment)),id=record.binding.registration_id;
  const first=crypto.randomUUID(),second=crypto.randomUUID();
  await service.reserveLocalStart(id,first);
  expect(service.confirmLocalStart(id,first,record)).toBe(true);
  const original=sessionStorage.getItem("secmate-universal-intent:"+id+":"+first);
  expect(service.localLaunchIntent(id).pending).toBe(false);
  vi.spyOn(service.localAgentAssessmentService,"reviewIntent").mockResolvedValue({
    schema_version:"secmate-local-agent-registration-api-v1",kind:"START_INTENT_REVIEW",
    registration_id:id,idempotency_key:first,assessment_id:record.assessment_id,
    record_revision:record.record_revision,status:"COMPLETED",requires_explicit_resolution:false,
    may_configure_distinct:true,reason:null,
  });
  await service.reserveLocalStart(id,second);
  expect(sessionStorage.getItem("secmate-universal-intent:"+id+":"+first)).toBe(original);
  expect(service.localLaunchIntent(id).uncertain).toBe(true); // New POST not yet confirmed.
  expect(service.localLaunchIntent(id).key).toBe(second);
});

it("does not turn an uncertain submission into another demo assessment",async () => {
  const service=await import("./localAgentAssessmentService");
  const id=source.assessment.binding.registration_id;
  await service.reserveLocalStart(id,crypto.randomUUID());
  await expect(service.reserveLocalStart(id,crypto.randomUUID())).rejects.toThrow();
  expect(service.localLaunchIntent(id).uncertain).toBe(true);
});

it("keeps prior accepted intent when backend review denies a distinct demo start",async () => {
  const service=await import("./localAgentAssessmentService");
  const {assessment}=await import("./localAgentEvidenceProjection");
  const record=assessment(structuredClone(source.assessment)),id=record.binding.registration_id,first=crypto.randomUUID();
  await service.reserveLocalStart(id,first);service.confirmLocalStart(id,first,record);
  vi.spyOn(service.localAgentAssessmentService,"reviewIntent").mockResolvedValue({
    schema_version:"secmate-local-agent-registration-api-v1",kind:"START_INTENT_REVIEW",
    registration_id:id,idempotency_key:first,assessment_id:record.assessment_id,
    record_revision:record.record_revision,status:"COMPLETED",requires_explicit_resolution:false,
    may_configure_distinct:false,reason:{code:"NOT_READY",message:"Not ready"},
  });
  await expect(service.reserveLocalStart(id,crypto.randomUUID())).rejects.toThrow();
  expect(service.localLaunchIntent(id).key).toBe(first);
  expect(service.localLaunchIntent(id).uncertain).toBe(false);
});
