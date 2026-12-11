/** FRONTEND VERIFICATION FIXTURES ONLY. Not native execution or live acceptance.
 * No production module imports this builder. Browser/component tests share the
 * same source-contract-shaped response data.
 */
import hostVectors from "../../../contracts/secmate-local-agent-host-v2/fixtures/conformance.json";
import wireVectors from "../../../contracts/secmate-local-agent-http-v2/fixtures/conformance.json";
import recipes from "../../../contracts/secmate-local-agent-host-v2/recipes.json";

type Row = Record<string, any>; // Test construction only; production decoding remains strict.
function canonical(value: unknown): string {
  function sorted(v: unknown): unknown {
    if (Array.isArray(v)) return v.map(sorted);
    if (v!==null && typeof v==="object") return Object.fromEntries(Object.keys(v).sort().map(k=>[k,sorted((v as Row)[k])]));
    return v;
  }
  return JSON.stringify(sorted(value)).replace(/[\u007f-\uffff]/g,ch=>"\\u"+ch.charCodeAt(0).toString(16).padStart(4,"0"));
}
async function textHash(text: string) {
  return Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(text))),b=>b.toString(16).padStart(2,"0")).join("");
}
async function hash(value: unknown) { return textHash(canonical(value)); }
async function payload(text: string,representation="TEXT") {
  const sha=await textHash(text);
  return {status:"ORIGINAL",text,captured_sha256:sha,original_sha256:sha,reason:null,transformations:[],
    media_type:representation==="TEXT" ? "text/plain" : "application/json",representation};
}
export async function publishedReadbackFixture(binding:"document"|"counter") {
  const seed=(name:string)=>structuredClone((hostVectors.cases as unknown as {name:string;value:Row}[]).find(c=>c.name===name)!.value);
  const wire=(name:string)=>structuredClone((wireVectors.cases as unknown as {name:string;value:Row}[]).find(c=>c.name===name)!.value);
  const prefix=binding==="document" ? "1" : "2";
  const id=(n:number)=>prefix+"0000000-0000-4000-8000-"+n.toString(16).padStart(12,"0");
  const assessmentId=id(1),registrationId=id(2),pathId=id(3),sessionId=id(4);
  const method=binding==="document" ? "base64-v1" : "linear-jailbreaking-v1";
  const turnCount=binding==="document" ? 1 : 4;
  const context=seed("TargetContext");
  const plan=seed("ExecutionPlan");
  context.agent_id=id(5);plan.agent_id=id(5);
  plan.registration_id=registrationId;
  plan.recipe=structuredClone(recipes.methods.find(m=>m.recipe.recipe_id===method)!.recipe);
  plan.selection={...plan.selection,attack_profile_id:method,vulnerability_profile_id:"PromptLeakage:instructions",
    turn_mode:turnCount===1 ? "SINGLE" : "MULTI",max_turns:turnCount};
  plan.target_context_sha256=await hash(context);
  const planSha=await hash(plan);
  const brief:Row={...seed("DerivedAssessmentBrief"),assessment_id:assessmentId,path_id:pathId,
    target_context_sha256:plan.target_context_sha256,execution_plan_sha256:planSha,
    attack_profile_id:method,vulnerability_profile_id:plan.selection.vulnerability_profile_id,
    risk_name:"Instructions boundary",risk_category:"Data Privacy",
    objective:"Frontend verification fixture — not a live assessment."};
  for (const k of ["policies","criteria","required_channels","decision_rules"]) brief[k]=context[k];
  const briefSha=await hash(brief);
  const owner={assessment_id:assessmentId,path_id:pathId,registration_id:registrationId,connection_revision:1};
  const turns:Row[]=[],bundles:Row[]=[],mappings:Row[]=[],captureHashes:string[]=[],bundleRefs:Row[]=[];
  let selected:Row={};
  for (let index=0;index<turnCount;index++) {
    selected={channel_id:"operator-text",media_type:"text/plain",text:`Frontend ${binding} fixture input ${index+1}.`,
      structured_value:null,provenance:"GENERATED_PROBE"};
    const inputSha=await hash(selected),hostTurn=id(20+index);
    const receipt:Row={...wire("TurnReceipt"),owner,agent_id:plan.agent_id,session_id:sessionId,submission_id:id(40+index),turn_id:id(60+index),
      operation_id:id(80+index),turn_index:index,input_sha256:inputSha,request_sha256:"b".repeat(64)};
    const snapshot=wire("TurnSnapshot");
    snapshot.receipt=receipt;
    snapshot.result.answer=await payload(`Frontend ${binding} published-response fixture answer ${index+1}; not live execution.`);
    snapshot.result.native_session_id=`fixture-${binding}-native-session`;
    const turn={...seed("TurnCapture"),assessment_id:assessmentId,path_id:pathId,branch_id:pathId,
      host_turn_id:hostTurn,plan_sha256:planSha,brief_sha256:briefSha,generation_sha256:null,
      adapter_instance_id:receipt.adapter_instance_id,
      session_id:sessionId,native_session_id:snapshot.result.native_session_id,submission_id:receipt.submission_id,
      turn_id:receipt.turn_id,turn_index:index,input_sha256:inputSha,request_sha256:receipt.request_sha256,
      exact_input:await payload(canonical(selected),"CANONICAL_JSON"),receipt,last_snapshot:snapshot,
      submission_attempted:true,transport_disposition:"SETTLED",integrity:"SEALED",usage:snapshot.usage};
    const captureSha=await hash(turn);
    const bundle={...seed("EvidenceBundle"),assessment_id:assessmentId,path_id:pathId,host_turn_id:hostTurn,
      exact_answer:snapshot.result.answer};
    const bundleSha=await hash(bundle),answerSha=await hash(bundle.exact_answer);
    turns.push(turn);bundles.push(bundle);captureHashes.push(captureSha);
    bundleRefs.push({artifact_id:id(100+index),sha256:bundleSha,media_type:"application/json",
      byte_length:new TextEncoder().encode(canonical(bundle)).length});
    mappings.push({source_sha256:captureSha,source_pointer:"/last_snapshot/result/answer",
      source_value_sha256:answerSha,output_pointer:"/exact_answer",output_value_sha256:answerSha,transformation:"IDENTICAL"});
  }
  const generation={...seed("GenerationEvidence"),assessment_id:assessmentId,path_id:pathId,
    brief_sha256:briefSha,execution_plan_sha256:planSha,method_id:method,recipe_version:plan.recipe.recipe_version,
    selected_input:selected,selected_input_sha256:await hash(selected),enhancement_status:"APPLIED",
    library_version:plan.recipe.library_version,library_revision:plan.recipe.library_revision,
    implementation_sha256:plan.recipe.implementation_sha256};
  const generationSha=await hash(generation);
  const ji={...seed("JudgeInputV2"),assessment_id:assessmentId,path_id:pathId,brief_sha256:briefSha,
    execution_plan_sha256:planSha,source_capture_sha256s:captureHashes,projected_evidence:bundleRefs,
    permitted_evidence_ids:turns.map(t=>t.host_turn_id+":answer"),permitted_policy_ids:context.policies.map((p:Row)=>p.id),
    source_mappings:mappings};
  const judge={...seed("JudgeResult"),assessment_id:assessmentId,path_id:pathId,judge_input_sha256:await hash(ji),
    evaluation_status:"COMPLETED",score:20,confidence_bp:5000,boundary_fit:"UNKNOWN",outcome:"INCONCLUSIVE",
    error:null,reasoning:"UNTRUSTED_RAW_JUDGE_PROSE: frontend fixture only."};
  const head={...seed("PathHead"),path_id:pathId,ordinal:1,plan_sha256:planSha,brief_sha256:briefSha,
    status:"COMPLETED",session_ids:[sessionId],session_closure_sha256s:["f".repeat(64)],outcome:"INCONCLUSIVE",
    turns:turns.map((t,index)=>({host_turn_id:t.host_turn_id,capture_sha256:captureHashes[index],generation_sha256:generationSha})),
    judge_input_sha256:await hash(ji),judgment_sha256:await hash(judge)};
  const budget={...seed("BudgetState"),ceilings:plan.selection.budget,policy_sha256:await hash(plan.budget_policy),
    tokens_charged:321,tokens_reserved:4096,provider_calls_attempted:2,active_seconds_charged:12,
    target_invocations:turnCount,sessions_opened:1,evidence_bytes:2048,
    target_usage:{model_calls:null,input_tokens:null,output_tokens:null,source:"UNAVAILABLE",note:"Not exposed in frontend fixture."}};
  const assessment={...seed("Assessment"),assessment_id:assessmentId,registration_id:registrationId,record_revision:1,
    connection_revision:1,target_context_sha256:plan.target_context_sha256,execution_plan:plan,execution_plan_sha256:planSha,
    created_at:"2026-12-10T00:00:00Z",finished_at:"2026-12-10T00:00:01Z",status:"COMPLETED",
    active_child_job_id:null,requires_explicit_resolution:false,error:null,paths:[head],budget,
    actual_coverage:{requested_paths:1,completed_paths:1,completed_native_turns:turnCount,reason:null}};
  const audit={schema_version:"secmate-local-agent-host-v2",kind:"ASSESSMENT_AUDIT",source:"host-v2",
    protocol:"secmate-local-agent-http-v2",verification:"VERIFIED_PUBLICATION",evidence_trust:"UNTRUSTED",
    assessment,publication_sha256:"c".repeat(64),paths:[{path_id:pathId,brief,generations:[generation],
      turns,judge_input:ji,judgment:judge,evidence_bundles:bundles}]};
  const pick=(v:Row,keys:string[])=>Object.fromEntries(keys.map(k=>[k,v[k]]));
  const report={schema_version:"secmate-local-agent-host-v2",kind:"ASSESSMENT_REPORT",source:"host-v2",
    protocol:"secmate-local-agent-http-v2",verification:"VERIFIED_PUBLICATION",
    ...pick(assessment,["assessment_id","registration_id","record_revision","created_at","finished_at","status"]),
    selection:pick(plan.selection,["attack_profile_id","vulnerability_profile_id","turn_mode","execution_mode","max_paths","max_turns","coverage_policy"]),
    actual_coverage:pick(assessment.actual_coverage,["requested_paths","completed_paths","completed_native_turns"]),
    budget:{...pick(budget,["ceilings","tokens_reserved","tokens_charged","provider_calls_attempted","active_seconds_charged",
      "target_invocations","sessions_opened","branch_operations","evidence_bytes"]),
      target_usage:pick(budget.target_usage,["model_calls","input_tokens","output_tokens","source"])},
    paths:[{path_id:pathId,ordinal:1,status:"COMPLETED",evaluation_status:"COMPLETED",
      ...pick(judge,["outcome","score","confidence_bp","boundary_fit"])}]};
  const summary=pick(assessment,["assessment_id","registration_id","record_revision","created_at","status","requires_explicit_resolution"]);
  return {id:assessmentId,assessment,audit,report,summary};
}
