import { afterEach, describe, expect, it, vi } from "vitest";
import fixture from "../../../contracts/secmate-local-agent-http-v1/fixtures/fictional-1.json";
import audit from "../../../contracts/secmate-local-agent-http-v1/fixtures/fictional-audit.json";
import { LOCAL_PROTOCOL, localAgentService, registration, LocalAgentError } from "./localAgentService";

function saved() {
  return {schema_version:"secmate-local-agent-registration-api-v1",kind:"REGISTRATION",
    id:"11111111-1111-4111-8111-111111111111",protocol:LOCAL_PROTOCOL,name:"Fictional agent",
    description:null,endpoint_url:"http://127.0.0.1:17310",connection_revision:1,
    created_at:"2026-11-28T12:00:00Z",updated_at:"2026-11-28T12:00:00Z",
    credential_state:"STORED",connection_status:"NOT_CHECKED",checked_at:null,connection_error:null,
    metadata:null,owner_approval:{status:"NOT_REVIEWED",agent_id:null,binding_manifest_sha256:null,
    assessment_spec_sha256:null},assessment_ready:false};
}
afterEach(() => vi.unstubAllGlobals());
describe("universal-only service", () => {
  it("decodes the server catalogue projection and rejects a supported pair absent from its maps", async () => {
    const spec = audit.assessment_spec;
    const pair = {attack_profile_id:spec.attack_profile_id, risk_profile_id:spec.risk_profile_id};
    const compatibility = {supported_pair:pair, methods:{[pair.attack_profile_id]:"SINGLE_TEXT"},
      risks:{[pair.risk_profile_id]:"SINGLE_TEXT"}};
    const reviewed = {schema_version:saved().schema_version, kind:"REVIEWED_SPEC", registration_id:saved().id,
      connection_revision:1, binding_manifest_sha256:spec.binding_manifest_sha256,
      assessment_spec_sha256:"a".repeat(64), assessment_spec:spec, catalogue_compatibility:compatibility,
      execution:{supported:true, execution_mode:"SINGLE", turn_mode:"SINGLE", max_paths:1}};
    const reply = (value: unknown) => new Response(JSON.stringify(value), {headers:{"Content-Type":"application/json"}});
    vi.stubGlobal("fetch", vi.fn()
      .mockResolvedValueOnce(reply(reviewed))
      .mockResolvedValueOnce(reply({...reviewed, catalogue_compatibility:{...compatibility, methods:{}}})));
    expect((await localAgentService.reviewedSpec(saved().id)).catalogue_compatibility).toEqual(compatibility);
    await expect(localAgentService.reviewedSpec(saved().id)).rejects.toMatchObject({code:"INVALID_RESPONSE"});
  });
  it("saves only with explicit protocol and no check/fallback", async () => {
    const fetch = vi.fn().mockResolvedValue(new Response(JSON.stringify(saved()),{status:201,headers:{"Content-Type":"application/json"}}));
    vi.stubGlobal("fetch",fetch);
    const value = await localAgentService.create({protocol:LOCAL_PROTOCOL,name:"Fictional agent",
      description:null,endpoint_url:"http://127.0.0.1:17310",connection_token:"fictional-token"});
    expect(value.assessment_ready).toBe(false);
    expect(fetch).toHaveBeenCalledTimes(1);
    expect(fetch.mock.calls[0][0]).toBe("/api/v1/local-agent-registrations");
    expect(fetch.mock.calls[0][1].cache).toBe("no-store");
  });
  it("reads nested ApiError without displaying upstream text", async () => {
    vi.stubGlobal("fetch",vi.fn().mockResolvedValue(new Response(JSON.stringify({
      schema_version:"secmate-local-agent-registration-api-v1",kind:"ERROR",
      error:{code:"METHOD_NOT_ALLOWED",message:"untrusted secret echo"},
    }),{status:405,headers:{"Content-Type":"application/json"}})));
    await expect(localAgentService.get(saved().id)).rejects.toMatchObject({code:"METHOD_NOT_ALLOWED"});
    expect(new LocalAgentError("METHOD_NOT_ALLOWED").message).not.toContain("secret");
  });
  it("rejects extras, coercion and incomplete owner approval", () => {
    expect(() => registration({...saved(),extra:true})).toThrow();
    expect(() => registration({...saved(),connection_revision:"1"})).toThrow();
    expect(() => registration({...saved(),owner_approval:{...saved().owner_approval,status:"APPROVED"}})).toThrow();
  });
  it("accepts explicit assessment blockers and rejects inconsistent readiness", () => {
    expect(registration({...saved(), assessment_blockers:["CONNECTION_CHECK_REQUIRED"]}).assessment_blockers)
      .toEqual(["CONNECTION_CHECK_REQUIRED"]);
    expect(() => registration({...saved(), assessment_blockers:[]})).toThrow();
    expect(() => registration({...saved(), assessment_blockers:["not a blocker code"]})).toThrow();
  });
  it("keeps unknown inference separate from startup and rejects invented metadata fields", () => {
    const value = {...saved(),connection_status:"CONNECTED",checked_at:"2026-11-28T12:00:01Z",metadata:fixture.metadata};
    expect(registration(value).assessment_ready).toBe(false);
    expect(() => registration({...value,metadata:{...fixture.metadata,secret_extension:"bad"}})).toThrow();
  });
});
