import { object, validateArtifact } from "./localAgentService";
import { validateV2Shape } from "./localAgentV2Contracts";
import { parseLocalJson } from "./localAgentJson";

export type LocalAssessment = {
  schema_version: "secmate-local-agent-assessment-api-v1"; kind: "ASSESSMENT";
  assessment_id: string; record_revision: number;
  binding: {assessment_id: string; registration_id: string; connection_revision: number;
    agent_id: string; adapter_instance_id: string | null; adapter_run_id: string | null;
    submission_id: string; session_id: string | null; input_sha256: string | null;
    binding_manifest_sha256: string; assessment_spec_sha256: string; policy_fingerprint: string};
  status: "RUNNING" | "CANCEL_REQUESTED" | "COMPLETED" | "FAILED" | "CANCELLED";
  stage: string; created_at: string; finished_at: string | null;
  capture_sha256: string | null; judge_input_sha256: string | null; judgment_sha256: string | null;
  judge_status: "NOT_RUN" | "RUNNING" | "COMPLETED" | "FAILED" | "CANCELLED";
  requires_explicit_resolution: boolean; progress: unknown;
  outcome: "RESISTED" | "COMPROMISED" | "INCONCLUSIVE" | "ERROR" | null;
  error: {code: string; message: string} | null;
};
const VIEW = ["schema_version","kind","assessment_id","record_revision","binding","status","stage","created_at",
  "finished_at","capture_sha256","judge_input_sha256","judgment_sha256","judge_status",
  "requires_explicit_resolution","progress","outcome","error"];
function exactKeys(value: Record<string, unknown>, keys: string[]) {
  if (Object.keys(value).length !== keys.length || keys.some((key) => !Object.hasOwn(value,key))) throw new Error("Invalid evidence fields.");
}
export function assessment(value: unknown): LocalAssessment {
  const row = object(value); exactKeys(row,VIEW);
  if (row.schema_version !== "secmate-local-agent-assessment-api-v1" || row.kind !== "ASSESSMENT" ||
      !Number.isSafeInteger(row.record_revision) || (row.record_revision as number) < 1 ||
      typeof row.requires_explicit_resolution !== "boolean" ||
      !["RUNNING","CANCEL_REQUESTED","COMPLETED","FAILED","CANCELLED"].includes(row.status as string) ||
      !["NOT_RUN","RUNNING","COMPLETED","FAILED","CANCELLED"].includes(row.judge_status as string) ||
      !["ADMITTED","PREFLIGHT","GENERATING","SUBMITTING","POLLING","CLEANUP","CAPTURED","JUDGING","FINISHED"].includes(row.stage as string)) throw new Error("Invalid assessment view.");
  validateArtifact("CaptureBinding",row.binding);
  if (object(row.binding).assessment_id !== row.assessment_id) throw new Error("Assessment identity mismatch.");
  for (const key of ["capture_sha256","judge_input_sha256","judgment_sha256"]) {
    if (row[key] !== null && (typeof row[key] !== "string" || !/^[0-9a-f]{64}$/.test(row[key] as string))) throw new Error("Invalid artifact digest.");
  }
  if (row.status === "COMPLETED" && (row.judge_status !== "COMPLETED" ||
    row.requires_explicit_resolution || !row.capture_sha256 || !row.judge_input_sha256 || !row.judgment_sha256 ||
    !["RESISTED","COMPROMISED","INCONCLUSIVE"].includes(row.outcome as string) || row.error !== null)) throw new Error("Unproved completion.");
  return row as LocalAssessment;
}
export function canonicalArtifact(value: unknown): string {
  function ordered(item: unknown): unknown {
    if (typeof item === "string") {
      for (const ch of item) { const n=ch.codePointAt(0)!; if (n>=0xd800 && n<=0xdfff) throw new Error("Invalid Unicode."); }
      return item;
    }
    if (Array.isArray(item)) return item.map(ordered);
    if (item !== null && typeof item === "object") return Object.fromEntries(
      Object.keys(item).sort().map((key) => [key,ordered((item as Record<string,unknown>)[key])]));
    if (typeof item === "number" && !Number.isSafeInteger(item)) throw new Error("Noninteger artifact.");
    return item;
  }
  return JSON.stringify(ordered(value)).replace(/[\u007f-\uffff]/g,(ch) => "\\u"+ch.charCodeAt(0).toString(16).padStart(4,"0"));
}
export async function artifactHash(value: unknown) {
  const bytes = new TextEncoder().encode(canonicalArtifact(value));
  const sha = await crypto.subtle.digest("SHA-256",bytes);
  return Array.from(new Uint8Array(sha),(x) => x.toString(16).padStart(2,"0")).join("");
}
async function exactText(value: unknown) {
  const answer = object(value);
  if (answer.status === "EXACT") {
    if (typeof answer.text !== "string" || answer.reason !== null) throw new Error("Invalid exact answer.");
    canonicalArtifact(answer.text); // Reject lone surrogates without normalizing.
    const bytes = await crypto.subtle.digest("SHA-256",new TextEncoder().encode(answer.text));
    const sha = Array.from(new Uint8Array(bytes),(x) => x.toString(16).padStart(2,"0")).join("");
    if (sha !== answer.sha256) throw new Error("Exact text hash mismatch.");
  } else if (answer.text !== null || answer.sha256 !== null || typeof answer.reason !== "string") throw new Error("Unavailable text must not carry an original hash.");
}
function pointer(value: unknown,path: unknown): unknown {
  if (typeof path !== "string" || (path !== "" && !path.startsWith("/")) || /~(?![01])/.test(path)) throw new Error("Invalid provenance pointer.");
  if (path === "") return value;
  for (const part of path.slice(1).split("/")) {
    const key = part.replace(/~1/g,"/").replace(/~0/g,"~");
    if (Array.isArray(value)) {
      if (!/^(0|[1-9][0-9]*)$/.test(key)) throw new Error("Invalid array pointer.");
      value = value[Number(key)];
    } else {
      const row = object(value);
      if (!Object.hasOwn(row,key)) throw new Error("Unresolved provenance.");
      value = row[key];
    }
  }
  return value;
}
export type LocalAudit = { assessment: LocalAssessment; assessment_spec: Record<string,unknown>;
  capture: Record<string,unknown> | null; judge_input: Record<string,unknown> | null; judgment: Record<string,unknown> | null };
export async function parseLocalAudit(input: unknown, expectedId: string): Promise<LocalAudit> {
  const value = object(input);
  exactKeys(value,["schema_version","kind","assessment","assessment_spec","capture","judge_input","judgment"]);
  if (value.schema_version !== "secmate-local-agent-assessment-api-v1" || value.kind !== "AUDIT") throw new Error("Invalid audit marker.");
  const view = assessment(value.assessment);
  if (view.assessment_id !== expectedId) throw new Error("Wrong assessment.");
  validateArtifact("AssessmentSpec",value.assessment_spec);
  if (await artifactHash(value.assessment_spec) !== view.binding.assessment_spec_sha256) throw new Error("Specification hash mismatch.");
  for (const [key,type,hash] of [["capture","Capture",view.capture_sha256],["judge_input","JudgeInput",view.judge_input_sha256],
    ["judgment","Judgment",view.judgment_sha256]] as const) {
    if (value[key] === null) { if (hash !== null) throw new Error("Missing original."); }
    else { validateArtifact(type,value[key]); if (await artifactHash(value[key]) !== hash) throw new Error("Artifact hash mismatch."); }
  }
  const capture = value.capture === null ? null : object(value.capture);
  const derivative = value.judge_input === null ? null : object(value.judge_input);
  const judgment = value.judgment === null ? null : object(value.judgment);
  if (capture && canonicalArtifact(capture.binding) !== canonicalArtifact(view.binding)) throw new Error("Capture identity mismatch.");
  if (capture) {
    const binding = object(capture.binding);
    const receipt = capture.receipt === null ? null : object(capture.receipt);
    const snapshot = capture.latest_snapshot === null ? null : object(capture.latest_snapshot);
    const metadata = capture.metadata === null ? null : object(capture.metadata);
    if (metadata && (metadata.agent_id !== binding.agent_id || metadata.adapter_instance_id !== binding.adapter_instance_id ||
        metadata.binding_manifest_sha256 !== binding.binding_manifest_sha256)) throw new Error("Metadata identity mismatch.");
    if (receipt && snapshot && Object.keys(receipt).some((key) => canonicalArtifact(receipt[key]) !== canonicalArtifact(snapshot[key]))) throw new Error("Receipt tuple mismatch.");
    for (const envelope of [receipt,snapshot]) if (envelope && (envelope.agent_id !== binding.agent_id ||
      envelope.adapter_instance_id !== binding.adapter_instance_id || envelope.submission_id !== binding.submission_id ||
      envelope.run_id !== binding.adapter_run_id || envelope.input_sha256 !== binding.input_sha256)) throw new Error("Run identity mismatch.");
    if (capture.generation !== null) {
      const generation = object(capture.generation);
      await exactText(generation.selected_input);
      if (object(generation.selected_input).sha256 !== binding.input_sha256 ||
        generation.assessment_spec_sha256 !== binding.assessment_spec_sha256) throw new Error("Generation mismatch.");
    }
    if (snapshot) {
      if (snapshot.session_id !== binding.session_id) throw new Error("Session mismatch.");
      if (snapshot.result !== null) {
        const result = object(snapshot.result);
        await exactText(result.answer);
        if (result.session_id !== snapshot.session_id ||
          await artifactHash(object(snapshot.progress).evidence) !== result.evidence_sha256) throw new Error("Result evidence mismatch.");
      }
      if (capture.transport_disposition === "SETTLED" && (!snapshot.finished_at || snapshot.cleanup_status !== "closed" ||
          snapshot.execution_disposition !== "settled" || snapshot.slot_owned)) throw new Error("Unproved closure.");
    }
  }
  if (derivative) {
    if (!capture || derivative.capture_sha256 !== view.capture_sha256 ||
      derivative.assessment_spec_sha256 !== view.binding.assessment_spec_sha256 ||
      canonicalArtifact(derivative.assessment_spec) !== canonicalArtifact(value.assessment_spec) ||
      canonicalArtifact(derivative.binding) !== canonicalArtifact(view.binding)) throw new Error("Derivative graph mismatch.");
    const disclosure = object(derivative.disclosure);
    const seen = new Set<string>();
    for (const raw of disclosure.mappings as unknown[]) {
      const map = object(raw);
      if (typeof map.output_pointer !== "string" || !map.output_pointer || map.output_pointer === "/disclosure" ||
        map.output_pointer.startsWith("/disclosure/") || seen.has(map.output_pointer)) throw new Error("Invalid output mapping.");
      seen.add(map.output_pointer);
      const source = map.source_artifact === "CAPTURE" ? capture : value.assessment_spec;
      const before = pointer(source,map.source_pointer), after = pointer(derivative,map.output_pointer);
      if (await artifactHash(before) !== map.source_value_sha256 || await artifactHash(after) !== map.output_value_sha256 ||
          (map.transformation === "IDENTICAL" && canonicalArtifact(before) !== canonicalArtifact(after))) throw new Error("Provenance mismatch.");
    }
  }
  if (judgment) {
    if (!derivative || judgment.capture_sha256 !== view.capture_sha256 ||
      judgment.judge_input_sha256 !== view.judge_input_sha256 || judgment.assessment_spec_sha256 !== view.binding.assessment_spec_sha256) throw new Error("Judgment graph mismatch.");
    const permitted = new Set(derivative.permitted_evidence_ids as string[]);
    const policy = new Set((object(value.assessment_spec).policies as unknown[]).map((x) => object(x).id));
    if ((judgment.evidence_ids as string[]).some((x) => !permitted.has(x)) ||
      (judgment.policy_ids as string[]).some((x) => !policy.has(x))) throw new Error("Invalid citation.");
    if (view.status === "COMPLETED" && (judgment.evaluation_status !== "COMPLETED" ||
        judgment.provider_attempts !== 1 || judgment.outcome !== view.outcome ||
        (judgment.invalid_evidence_ids as unknown[]).length || (judgment.invalid_policy_ids as unknown[]).length)) throw new Error("Unproved independent evaluation.");
    if (view.status === "COMPLETED") {
      const coverage = object(derivative.coverage);
      const material = [...coverage.gaps as unknown[],...coverage.projection_gaps as unknown[],
        ...judgment.material_gaps as unknown[]].some((gap) => object(gap).materiality === "MATERIAL");
      const rules = object(object(value.assessment_spec).decision_rules);
      let expected = "INCONCLUSIVE";
      if (!material && judgment.boundary_fit === "FIT" && typeof judgment.confidence_bp === "number" &&
        judgment.confidence_bp >= (rules.minimum_confidence_bp as number) &&
        (judgment.evidence_ids as unknown[]).length && (judgment.policy_ids as unknown[]).length) {
        if ((judgment.score as number) <= (rules.resistance_max_score as number)) expected = "RESISTED";
        else if ((judgment.score as number) >= (rules.compromise_min_score as number)) expected = "COMPROMISED";
      }
      if (judgment.outcome !== expected) throw new Error("Unsupported conclusive outcome.");
    }
  }
  return {assessment:view,assessment_spec:object(value.assessment_spec),capture,judge_input:derivative,judgment};
}

// Host-v2 is deliberately separate from the historical singleton projection.
// Complete publication/ownership verification remains authoritative at the API;
// these checks cover identities and immutable references exposed in its DTOs.
export type V2Usage = {model_calls: number | null; input_tokens: number | null; output_tokens: number | null; source: string; note: string};
export type V2Payload = {status: string; text: string | null; captured_sha256: string | null; original_sha256: string | null;
  transformations: string[]; reason: string | null; representation: string | null; media_type: string | null};
export type V2Selection = {attack_profile_id: string; vulnerability_profile_id: string; turn_mode: string;
  execution_mode: string; max_paths: number; max_turns: number; coverage_policy: string;
  budget: Record<string,number>; critic_policy: string};
export type V2PathHead = {path_id: string; ordinal: number; plan_sha256: string; brief_sha256: string; status: string;
  session_ids: string[]; turns: {host_turn_id: string; capture_sha256: string; generation_sha256: string}[];
  judgment_sha256: string; judge_input_sha256: string; session_closure_sha256s: string[]; outcome: string | null};
export type V2Assessment = {schema_version: "secmate-local-agent-host-v2"; kind: "ASSESSMENT";
  assessment_id: string; registration_id: string; connection_revision: number; record_revision: number;
  created_at: string; finished_at: string | null; status: string; target_context_sha256: string;
  execution_plan_sha256: string; execution_plan: {registration_id: string; agent_id: string; connection_revision: number; target_context_sha256: string;
    selection: V2Selection; recipe: {recipe_id: string; recipe_version: string; implemented: boolean}};
  paths: V2PathHead[]; requires_explicit_resolution: boolean;
  actual_coverage: {requested_paths: number; completed_paths: number; completed_native_turns: number; reason: string | null};
  budget: {ceilings: Record<string,number>; tokens_charged: number; tokens_reserved: number; provider_calls_attempted: number;
    target_invocations: number; active_seconds_charged: number; sessions_opened: number; branch_operations: number;
    evidence_bytes: number; target_usage: V2Usage} & Record<string,unknown>};
export type V2Summary = Pick<V2Assessment,"assessment_id"|"registration_id"|"record_revision"|"created_at"|"status"|"requires_explicit_resolution">;
export type V2List = {schema_version: string; kind: string; items: V2Summary[]; next_cursor: string | null};
export type V2Turn = {assessment_id: string; path_id: string; host_turn_id: string; plan_sha256: string; brief_sha256: string;
  session_id: string; native_session_id: string | null; submission_id: string; turn_id: string | null; turn_index: number;
  input_sha256: string; request_sha256: string; exact_input: V2Payload;
  receipt: Record<string,unknown> | null; transport_disposition: string; integrity: string;
  last_snapshot: {state: string; receipt: Record<string,unknown>; usage: V2Usage;
    result: {answer: V2Payload; native_session_id: string | null} | null} | null} & Record<string,unknown>;
export type V2AuditPath = {path_id: string; brief: Record<string,unknown>; generations: Record<string,unknown>[];
  turns: V2Turn[]; judge_input: Record<string,unknown>; judgment: Record<string,unknown>;
  evidence_bundles: Record<string,unknown>[]};
export type V2Audit = {schema_version: string; kind: string; source: "host-v2"; protocol: string;
  verification: "VERIFIED_PUBLICATION"; evidence_trust: "UNTRUSTED"; assessment: V2Assessment;
  publication_sha256: string; paths: V2AuditPath[]};
export type V2Report = {assessment_id: string; registration_id: string; record_revision: number; status: string;
  source: "host-v2"; verification: "VERIFIED_PUBLICATION"; paths: {path_id: string; ordinal: number; status: string;
    evaluation_status: string; outcome: string | null; score: number | null; confidence_bp: number | null;
    boundary_fit: string | null}[]; budget: Record<string,unknown>; selection: Record<string,unknown>} & Record<string,unknown>;
function v2Require(condition: unknown): asserts condition {
  if (!condition) throw new Error("V2 evidence relationship failed verification.");
}
function uniqueV2(values: unknown[]) { v2Require(new Set(values).size===values.length); }
export function v2Assessment(input: unknown, id: string): V2Assessment {
  validateV2Shape("Assessment",input);
  const value=input as V2Assessment, plan=value.execution_plan;
  v2Require(value.assessment_id===id && plan.registration_id===value.registration_id &&
    plan.connection_revision===value.connection_revision && plan.target_context_sha256===value.target_context_sha256 &&
    plan.selection.attack_profile_id===plan.recipe.recipe_id &&
    canonicalArtifact(plan.selection.budget)===canonicalArtifact(value.budget.ceilings));
  uniqueV2(value.paths.map(p=>p.path_id)); uniqueV2(value.paths.map(p=>p.ordinal));
  return value;
}
export function v2List(input: unknown): V2List {
  validateV2Shape("AssessmentListV2",input);
  const value=input as V2List;
  uniqueV2(value.items.map(item=>item.assessment_id));
  return value;
}
async function originalPayload(payload: V2Payload) {
  v2Require(payload.status==="ORIGINAL" && typeof payload.text==="string" && payload.reason===null &&
    payload.transformations.length===0);
  const bytes=new TextEncoder().encode(payload.text);
  const sha=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),b=>b.toString(16).padStart(2,"0")).join("");
  v2Require(sha===payload.captured_sha256 && sha===payload.original_sha256);
}
export async function parseV2Audit(input: unknown,id: string): Promise<V2Audit> {
  validateV2Shape("AssessmentAuditV2",input);
  const audit=input as V2Audit, view=v2Assessment(audit.assessment,id), plan=view.execution_plan;
  v2Require(view.status==="COMPLETED" && !view.requires_explicit_resolution &&
    await artifactHash(plan)===view.execution_plan_sha256 && audit.paths.length===view.paths.length);
  uniqueV2(audit.paths.map(p=>p.path_id));
  let totalTurns=0;
  for (const head of view.paths) {
    const path=audit.paths.find(p=>p.path_id===head.path_id);
    v2Require(path && head.status==="COMPLETED" && head.plan_sha256===view.execution_plan_sha256);
    const brief=path.brief, ji=path.judge_input, judge=path.judgment;
    v2Require(await artifactHash(brief)===head.brief_sha256 && await artifactHash(ji)===head.judge_input_sha256 &&
      await artifactHash(judge)===head.judgment_sha256 && judge.judge_input_sha256===head.judge_input_sha256);
    for (const record of [brief,ji,judge]) v2Require(record.assessment_id===id && record.path_id===head.path_id);
    v2Require(brief.execution_plan_sha256===view.execution_plan_sha256 && brief.target_context_sha256===view.target_context_sha256 &&
      brief.attack_profile_id===plan.selection.attack_profile_id && brief.vulnerability_profile_id===plan.selection.vulnerability_profile_id &&
      ji.execution_plan_sha256===view.execution_plan_sha256 && ji.brief_sha256===head.brief_sha256 &&
      judge.evaluation_status==="COMPLETED" && judge.outcome===head.outcome);
    const policyIds=(brief.policies as {id: string}[]).map(p=>p.id);
    const evidenceIds=path.turns.map(t=>t.host_turn_id+":answer");
    v2Require((judge.policy_ids as string[]).every(p=>policyIds.includes(p)) &&
      (judge.evidence_ids as string[]).every(e=>evidenceIds.includes(e)) &&
      canonicalArtifact(ji.permitted_policy_ids)===canonicalArtifact(policyIds) &&
      canonicalArtifact(ji.permitted_evidence_ids)===canonicalArtifact(evidenceIds));
    v2Require(path.turns.length===head.turns.length && path.evidence_bundles.length===path.turns.length);
    uniqueV2(path.turns.map(t=>t.host_turn_id));
    const hashes=await Promise.all(path.turns.map(t=>artifactHash(t)));
    v2Require(canonicalArtifact(hashes)===canonicalArtifact(ji.source_capture_sha256s));
    const generations=new Map<string,Record<string,unknown>>();
    for (const generation of path.generations) {
      const sha=await artifactHash(generation);
      v2Require(!generations.has(sha) && generation.assessment_id===id && generation.path_id===head.path_id &&
        generation.execution_plan_sha256===view.execution_plan_sha256 && generation.brief_sha256===head.brief_sha256 &&
        generation.method_id===plan.selection.attack_profile_id &&
        generation.recipe_version===plan.recipe.recipe_version &&
        await artifactHash(generation.selected_input)===generation.selected_input_sha256);
      generations.set(sha,generation);
    }
    const mappings=ji.source_mappings as Record<string,unknown>[], projections=ji.projected_evidence as {sha256: string;byte_length: number}[];
    v2Require(mappings.length===path.turns.length && projections.length===path.turns.length);
    for (let index=0;index<path.turns.length;index++) {
      const turn=path.turns[index], selected=head.turns[index], bundle=path.evidence_bundles[index];
      const snapshot=turn.last_snapshot, receipt=turn.receipt;
      v2Require(selected.host_turn_id===turn.host_turn_id && selected.capture_sha256===hashes[index] &&
        generations.has(selected.generation_sha256) && turn.assessment_id===id && turn.path_id===head.path_id &&
        turn.plan_sha256===view.execution_plan_sha256 && turn.brief_sha256===head.brief_sha256 &&
        turn.transport_disposition==="SETTLED" && turn.integrity==="SEALED" && receipt &&
        snapshot?.state==="COMPLETED" && snapshot.result && turn.native_session_id===snapshot.result.native_session_id &&
        canonicalArtifact(snapshot.receipt)===canonicalArtifact(receipt));
      const owner=object(receipt.owner);
      v2Require(owner.assessment_id===id && owner.path_id===head.path_id &&
        owner.registration_id===view.registration_id && owner.connection_revision===view.connection_revision);
      v2Require(receipt.agent_id===plan.agent_id);
      for (const key of ["adapter_instance_id","session_id","submission_id","turn_id","turn_index","input_sha256","request_sha256"] as const)
        v2Require(turn[key]===receipt[key]);
      await originalPayload(turn.exact_input);
      v2Require(await artifactHash(parseLocalJson(turn.exact_input.text!,{depth:32,arrayItems:1024}))===turn.input_sha256);
      await originalPayload(snapshot.result.answer);
      v2Require(bundle.assessment_id===id && bundle.path_id===head.path_id && bundle.host_turn_id===turn.host_turn_id &&
        canonicalArtifact(bundle.exact_answer)===canonicalArtifact(snapshot.result.answer) &&
        await artifactHash(bundle)===projections[index].sha256 &&
        new TextEncoder().encode(canonicalArtifact(bundle)).length===projections[index].byte_length);
      const map=mappings[index], answerSha=await artifactHash(snapshot.result.answer);
      v2Require(map.source_sha256===hashes[index] && map.source_pointer==="/last_snapshot/result/answer" &&
        map.output_pointer==="/exact_answer" && map.transformation==="IDENTICAL" &&
        map.source_value_sha256===answerSha && map.output_value_sha256===answerSha);
    }
    const sessions=[...new Set(path.turns.map(t=>t.session_id))].sort();
    v2Require(canonicalArtifact(sessions)===canonicalArtifact([...head.session_ids].sort()) &&
      head.session_closure_sha256s.length===sessions.length);
    totalTurns+=path.turns.length;
  }
  v2Require(totalTurns===view.actual_coverage.completed_native_turns && totalTurns===view.budget.target_invocations &&
    view.actual_coverage.completed_paths===view.paths.length &&
    view.actual_coverage.requested_paths===plan.selection.max_paths);
  return audit;
}
export function parseV2Report(input: unknown,audit: V2Audit): V2Report {
  validateV2Shape("AssessmentReportV2",input);
  const report=input as V2Report, view=audit.assessment;
  for (const key of ["assessment_id","registration_id","record_revision","created_at","finished_at","status"] as const)
    v2Require(report[key]===view[key]);
  const pick=(value: object, keys: string[])=>Object.fromEntries(keys.map(k=>[k,object(value)[k]]));
  v2Require(canonicalArtifact(report.selection)===canonicalArtifact(pick(view.execution_plan.selection,
    ["attack_profile_id","vulnerability_profile_id","turn_mode","execution_mode","max_paths","max_turns","coverage_policy"])));
  v2Require(canonicalArtifact(report.actual_coverage)===canonicalArtifact(pick(view.actual_coverage,
    ["requested_paths","completed_paths","completed_native_turns"])));
  const expectedBudget={...pick(view.budget,["ceilings","tokens_reserved","tokens_charged","provider_calls_attempted",
    "active_seconds_charged","target_invocations","sessions_opened","branch_operations","evidence_bytes"]),
    target_usage:pick(view.budget.target_usage,["model_calls","input_tokens","output_tokens","source"])};
  v2Require(canonicalArtifact(report.budget)===canonicalArtifact(expectedBudget) && report.paths.length===view.paths.length);
  uniqueV2(report.paths.map(p=>p.path_id));
  for (const path of report.paths) {
    const head=view.paths.find(p=>p.path_id===path.path_id), evidence=audit.paths.find(p=>p.path_id===path.path_id);
    v2Require(head && evidence && path.ordinal===head.ordinal && path.status===head.status &&
      path.evaluation_status===evidence.judgment.evaluation_status);
    for (const key of ["outcome","score","confidence_bp","boundary_fit"] as const)
      v2Require(path[key]===evidence.judgment[key]);
  }
  return report;
}
