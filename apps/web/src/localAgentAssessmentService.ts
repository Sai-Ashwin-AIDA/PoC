import { localAgentRequest, LocalAgentError, object, validateArtifact,validateShape } from "./localAgentService";
import { assessment,canonicalArtifact } from "./localAgentEvidenceProjection";
import type { LocalAssessment } from "./localAgentEvidenceProjection";
import { LOCAL_DEMO } from "./localDemo";
import { readLocalResponse } from "./localAgentJson";
import { v2Assessment,v2List } from "./localAgentEvidenceProjection";

export const LOCAL_ASSESSMENT_PREFIX="local-agent-assessment:";
export const V2_ASSESSMENT_PREFIX="host-v2-assessment:";
export function v2AssessmentReference(id: string) { return V2_ASSESSMENT_PREFIX+localAssessmentId(id); }
export class V2ReadbackError extends Error {
  constructor(public code: string,public status=0) {
    super(code==="STALE_ASSESSMENT_CURSOR" ? "History changed. Restart pagination without the old cursor." :
      code==="CONFIGURATION_NOT_ASSESSMENT" ? "A recorded configuration is not Assessment evidence. Live launching remains unimplemented." :
      "Saved v2 evidence is unavailable or failed verification. No execution or automatic retry was performed.");
  }
}
async function v2Get(path: string,signal?: AbortSignal): Promise<unknown> {
  const response=await fetch(`${import.meta.env.VITE_API_BASE_URL ?? "/api/v1"}${path}`,{
    method:"GET",cache:"no-store",signal,headers:{"Accept":"application/json"}});
  const value=await readLocalResponse(response,{depth:32,arrayItems:1024});
  if (!response.ok) {
    const error=object(object(value).error);
    throw new V2ReadbackError(typeof error.code==="string" ? error.code : "UNAVAILABLE",response.status);
  }
  if (String(object(value).kind).startsWith("ADMISSION_")) throw new V2ReadbackError("CONFIGURATION_NOT_ASSESSMENT");
  return value;
}
export const localAgentV2ReadbackService={
  async list(cursor: string | null=null,signal?: AbortSignal) {
    const query=new URLSearchParams({source:"host-v2",limit:"32"});
    if (cursor!==null) query.set("cursor",cursor);
    return v2List(await v2Get("/local-agent-assessments?"+query,signal));
  },
  async status(id: string,signal?: AbortSignal) {
    return v2Assessment(await v2Get("/local-agent-assessments/"+localAssessmentId(id)+"?source=host-v2",signal),id);
  },
  audit(id: string,signal?: AbortSignal) {
    return v2Get("/local-agent-assessments/"+localAssessmentId(id)+"/audit?source=host-v2",signal);
  },
  report(id: string,signal?: AbortSignal) {
    return v2Get("/local-agent-assessments/"+localAssessmentId(id)+"/report-data?source=host-v2",signal);
  },
};
export type PurgedLocalAssessment = {
  schema_version: "secmate-local-agent-assessment-api-v1"; kind: "PURGED_ASSESSMENT";
  assessment_id: string; registration_id: string; record_revision: number; status: "FAILED";
  purged_at: string; requires_explicit_resolution: false;
};
export function parsePurgedLocalAssessment(raw: unknown,id: string): PurgedLocalAssessment {
  const value=object(raw),fields=["schema_version","kind","assessment_id","registration_id","record_revision",
    "status","purged_at","requires_explicit_resolution"];
  if (Object.keys(value).length!==fields.length || fields.some(field => !Object.hasOwn(value,field)) ||
      value.schema_version!=="secmate-local-agent-assessment-api-v1" || value.kind!=="PURGED_ASSESSMENT" ||
      value.assessment_id!==localAssessmentId(id) || typeof value.registration_id!=="string" ||
      !Number.isSafeInteger(value.record_revision) || Number(value.record_revision)<1 ||
      value.status!=="FAILED" || value.requires_explicit_resolution!==false) throw new LocalAgentError("INVALID_RESPONSE");
  localAssessmentId(value.registration_id);
  validateShape({type:"string",pattern:"^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}(?:\\.\\d{1,6})?Z$"},value.purged_at,{});
  return value as PurgedLocalAssessment;
}
export function localAssessmentId(value: string): string {
  if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(value)) throw new LocalAgentError("INVALID_ID");
  return value;
}
export function localAssessmentReference(id: string) {
  return LOCAL_ASSESSMENT_PREFIX+localAssessmentId(id);
}
export function pendingLocalIntentKey(id: string) {
  return "secmate-universal-pending:"+id;
}
export const UNCERTAIN_LOCAL_START_KEY="secmate-universal-start-outcome";
const intentIndex=(id: string) => "secmate-universal-active-intent:"+id;
const intentMarker=(id: string,key: string) => "secmate-universal-intent:"+id+":"+key;
const acceptedMarker=(id: string,key: string) => "secmate-universal-accepted:"+id+":"+key;
const reviewIndex=(id: string,key: string) => "secmate-universal-review-index:"+id+":"+key;
const reviewMarker=(id: string,key: string,revision: number) => "secmate-universal-reviewed:"+id+":"+key+":"+revision;
export type StartIntentReview = {
  schema_version: "secmate-local-agent-registration-api-v1"; kind: "START_INTENT_REVIEW";
  registration_id: string; idempotency_key: string; assessment_id: string; record_revision: number;
  status: "RUNNING" | "CANCEL_REQUESTED" | "COMPLETED" | "FAILED" | "CANCELLED";
  requires_explicit_resolution: boolean; may_configure_distinct: boolean;
  reason: {code: string;message: string} | null;
};
export function parseStartIntentReview(raw: unknown,id: string,key: string): StartIntentReview {
  const value=object(raw);
  const fields=["schema_version","kind","registration_id","idempotency_key","assessment_id","record_revision",
    "status","requires_explicit_resolution","may_configure_distinct","reason"];
  if (Object.keys(value).length!==fields.length || fields.some(field => !Object.hasOwn(value,field)) ||
      value.schema_version!=="secmate-local-agent-registration-api-v1" || value.kind!=="START_INTENT_REVIEW" ||
      value.registration_id!==localAssessmentId(id) || value.idempotency_key!==localAssessmentId(key) ||
      typeof value.assessment_id!=="string" || !Number.isSafeInteger(value.record_revision) || Number(value.record_revision)<1 ||
      typeof value.status!=="string" || !["RUNNING","CANCEL_REQUESTED","COMPLETED","FAILED","CANCELLED"].includes(value.status) ||
      typeof value.requires_explicit_resolution!=="boolean" || typeof value.may_configure_distinct!=="boolean") {
    throw new LocalAgentError("INVALID_RESPONSE");
  }
  localAssessmentId(value.assessment_id);
  if (value.reason!==null) validateArtifact("Error",value.reason);
  if (value.may_configure_distinct ?
      value.reason!==null || value.requires_explicit_resolution || ["RUNNING","CANCEL_REQUESTED"].includes(String(value.status)) :
      value.reason===null) throw new LocalAgentError("INVALID_RESPONSE");
  return value as StartIntentReview;
}
function appendMarker(key: string,value: unknown) {
  const bytes=canonicalArtifact(value),old=sessionStorage.getItem(key);
  if (old!==null && old!==bytes) throw new LocalAgentError("START_OUTCOME_REVIEW_REQUIRED");
  if (old===null) sessionStorage.setItem(key,bytes);
  if (sessionStorage.getItem(key)!==bytes) throw new LocalAgentError("LAUNCH_INTENT_STORAGE_UNAVAILABLE");
}
function activeIntent(id: string) {
  const base=sessionStorage.getItem(pendingLocalIntentKey(id));
  const active=sessionStorage.getItem(intentIndex(id));
  if (base===null && active!==null) throw new LocalAgentError("START_OUTCOME_REVIEW_REQUIRED");
  if (base===null) return null;
  localAssessmentId(base);
  const key=active ?? base;
  localAssessmentId(key);
  if (active) {
    const raw=sessionStorage.getItem(intentMarker(id,key));
    if (!raw) throw new LocalAgentError("START_OUTCOME_REVIEW_REQUIRED");
    const marker=object(JSON.parse(raw));
    if (Object.keys(marker).length!==3 || marker.registration_id!==id || marker.idempotency_key!==key ||
        !Object.hasOwn(marker,"previous_review")) throw new LocalAgentError("START_OUTCOME_REVIEW_REQUIRED");
    if (key===base) {
      if (marker.previous_review!==null) throw new LocalAgentError("START_OUTCOME_REVIEW_REQUIRED");
    } else {
      const prior=object(marker.previous_review);
      const review=parseStartIntentReview(prior,id,String(prior.idempotency_key));
      const retained=sessionStorage.getItem(reviewMarker(id,review.idempotency_key,review.record_revision));
      const accepted=acceptedReceipt(id,review.idempotency_key);
      if (!review.may_configure_distinct || review.idempotency_key===key || !retained ||
          canonicalArtifact(JSON.parse(retained))!==canonicalArtifact(review) ||
          !accepted || accepted.assessment_id!==review.assessment_id ||
          Number(accepted.record_revision)>review.record_revision) throw new LocalAgentError("START_OUTCOME_REVIEW_REQUIRED");
    }
  }
  return key;
}
function acceptedReceipt(id: string,key: string) {
  const raw=sessionStorage.getItem(acceptedMarker(id,key));
  if (!raw) return null;
  const value=object(JSON.parse(raw));
  if (Object.keys(value).length!==4 || value.registration_id!==id || value.idempotency_key!==key ||
      typeof value.assessment_id!=="string" || !Number.isSafeInteger(value.record_revision) || Number(value.record_revision)<1) {
    throw new LocalAgentError("START_OUTCOME_REVIEW_REQUIRED");
  }
  localAssessmentId(value.assessment_id);
  return value;
}
function reviewedIntent(id: string,key: string) {
  const revision=sessionStorage.getItem(reviewIndex(id,key));
  if (!revision || !/^[1-9][0-9]*$/.test(revision)) return null;
  const raw=sessionStorage.getItem(reviewMarker(id,key,Number(revision)));
  if (!raw) return null;
  const review=parseStartIntentReview(JSON.parse(raw),id,key),accepted=acceptedReceipt(id,key);
  if (!review.may_configure_distinct || review.record_revision!==Number(revision) || !accepted ||
      review.assessment_id!==accepted.assessment_id || review.record_revision<Number(accepted.record_revision)) return null;
  return review;
}
export function localLaunchIntent(id?: string): {unavailable: boolean; uncertain: boolean; pending: boolean; key: string | null} {
  try {
    const key=id ? activeIntent(id) : null;
    return {unavailable:false,uncertain:sessionStorage.getItem(UNCERTAIN_LOCAL_START_KEY)!==null,
      pending:Boolean(id && key && !reviewedIntent(id,key) &&
        !(LOCAL_DEMO && acceptedReceipt(id,key))),key};
  } catch { return {unavailable:true,uncertain:true,pending:true,key:null}; }
}
export function hasUncertainLocalStart() {
  return localLaunchIntent().uncertain;
}
export async function reserveLocalStart(id: string,key: string) {
  localAssessmentId(id); localAssessmentId(key);
  const intent=localLaunchIntent(id);
  if (intent.unavailable) throw new LocalAgentError("LAUNCH_INTENT_STORAGE_UNAVAILABLE");
  if (intent.uncertain || intent.pending) throw new LocalAgentError("START_OUTCOME_REVIEW_REQUIRED");
  // In the management demo, the deliberate Start click also requests review
  // of a known accepted prior run. Backend terminal/settled/readiness proof is
  // still required; uncertain or unaccepted markers never enter this branch.
  if (LOCAL_DEMO && intent.key && !reviewedIntent(id,intent.key)) {
    await reviewLocalStart(id);
  }
  let previous: StartIntentReview | null=null;
  if (intent.key) {
    const reviewed=reviewedIntent(id,intent.key);
    previous=await localAgentAssessmentService.reviewIntent(id,intent.key);
    if (!reviewed || canonicalArtifact(previous)!==canonicalArtifact(reviewed) || !previous.may_configure_distinct) {
      throw new LocalAgentError("START_OUTCOME_REVIEW_REQUIRED");
    }
  }
  // Recheck after the GET: another click/page must not replace the observed owner.
  const current=localLaunchIntent(id);
  if (current.unavailable || current.uncertain || current.pending || current.key!==intent.key ||
      sessionStorage.getItem(intentMarker(id,key))!==null) throw new LocalAgentError("START_OUTCOME_REVIEW_REQUIRED");
  try {
    sessionStorage.setItem(UNCERTAIN_LOCAL_START_KEY,JSON.stringify({registration_id:id,key}));
    appendMarker(intentMarker(id,key),{registration_id:id,idempotency_key:key,previous_review:previous});
    if (sessionStorage.getItem(pendingLocalIntentKey(id))===null) sessionStorage.setItem(pendingLocalIntentKey(id),key);
    sessionStorage.setItem(intentIndex(id),key);
    if (sessionStorage.getItem(intentIndex(id))!==key ||
        sessionStorage.getItem(UNCERTAIN_LOCAL_START_KEY)!==JSON.stringify({registration_id:id,key})) throw new Error();
  } catch { throw new LocalAgentError("LAUNCH_INTENT_STORAGE_UNAVAILABLE"); }
}
export function confirmLocalStart(id: string,key: string,accepted: LocalAssessment) {
  try {
    const saved=sessionStorage.getItem(UNCERTAIN_LOCAL_START_KEY);
    if (saved && JSON.parse(saved).registration_id===id && JSON.parse(saved).key===key) {
      if (accepted.binding.registration_id!==id || activeIntent(id)!==key) return false;
      appendMarker(acceptedMarker(id,key),{registration_id:id,idempotency_key:key,
        assessment_id:accepted.assessment_id,record_revision:accepted.record_revision});
      sessionStorage.removeItem(UNCERTAIN_LOCAL_START_KEY);
      return sessionStorage.getItem(UNCERTAIN_LOCAL_START_KEY)===null;
    }
  } catch { /* Keep the unverified outcome marker, never remove another intent. */ }
  return false;
}
// Only the explicit review button invokes this. A GET never authorizes Start.
export async function reviewLocalStart(id: string,signal?: AbortSignal) {
  const intent=localLaunchIntent(id);
  if (intent.unavailable || intent.uncertain || !intent.key) throw new LocalAgentError("START_OUTCOME_REVIEW_REQUIRED");
  const review=await localAgentAssessmentService.reviewIntent(id,intent.key,signal);
  if (signal?.aborted) throw new LocalAgentError("START_OUTCOME_REVIEW_REQUIRED");
  const current=localLaunchIntent(id);
  if (current.unavailable || current.uncertain || current.key!==intent.key || !review.may_configure_distinct) {
    throw new LocalAgentError(review.reason?.code ?? "START_OUTCOME_REVIEW_REQUIRED");
  }
  const accepted=acceptedReceipt(id,intent.key);
  if (accepted && (accepted.assessment_id!==review.assessment_id || Number(accepted.record_revision)>review.record_revision)) {
    throw new LocalAgentError("START_OUTCOME_REVIEW_REQUIRED");
  }
  // For historical markers the server review proves the accepted cached receipt;
  // no marker or server cache is synthesized from a UUID alone.
  if (!accepted) appendMarker(acceptedMarker(id,intent.key),{registration_id:id,idempotency_key:intent.key,
    assessment_id:review.assessment_id,record_revision:review.record_revision});
  appendMarker(reviewMarker(id,intent.key,review.record_revision),review);
  sessionStorage.setItem(reviewIndex(id,intent.key),String(review.record_revision));
  if (localLaunchIntent(id).pending) throw new LocalAgentError("LAUNCH_INTENT_STORAGE_UNAVAILABLE");
  return review;
}
export const localAgentAssessmentService={
  async reviewIntent(id: string,key: string,signal?: AbortSignal) {
    return parseStartIntentReview(await localAgentRequest("/local-agent-registrations/"+localAssessmentId(id)+
      "/start-intents/"+localAssessmentId(key),signal),id,key);
  },
  async get(id: string,signal?: AbortSignal) {
    const raw=await localAgentRequest("/local-agent-assessments/"+localAssessmentId(id),signal);
    if (object(raw).kind==="PURGED_ASSESSMENT") return parsePurgedLocalAssessment(raw,id);
    const value=assessment(raw);
    if (value.assessment_id!==id) throw new LocalAgentError("INVALID_RESPONSE");
    return value;
  },
  async audit(id: string,signal?: AbortSignal) {
    return localAgentRequest("/local-agent-assessments/"+localAssessmentId(id)+"/audit",signal);
  },
  async start(input: {registration_id: string;expected_connection_revision: number;assessment_spec_sha256: string;
    max_total_tokens: number;authorization_attested: true},key: string,signal?: AbortSignal): Promise<LocalAssessment> {
    localAssessmentId(input.registration_id); localAssessmentId(key);
    if (!Number.isSafeInteger(input.max_total_tokens) || input.max_total_tokens<1 || input.max_total_tokens>262144) throw new LocalAgentError("INVALID_BUDGET");
    const value=assessment(await localAgentRequest("/local-agent-assessments",signal,input,true,key));
    if (value.binding.registration_id!==input.registration_id ||
        value.binding.connection_revision!==input.expected_connection_revision ||
        value.binding.assessment_spec_sha256!==input.assessment_spec_sha256) throw new LocalAgentError("INVALID_RESPONSE");
    const marker=sessionStorage.getItem(intentMarker(input.registration_id,key));
    if (marker) {
      const prior=object(JSON.parse(marker)).previous_review;
      if (prior && object(prior).assessment_id===value.assessment_id) throw new LocalAgentError("INVALID_RESPONSE");
    }
    return value;
  },
  async cancel(id: string,signal?: AbortSignal) {
    const value=assessment(await localAgentRequest("/local-agent-assessments/"+localAssessmentId(id)+"/cancellation",signal,undefined,true));
    if (value.assessment_id!==id) throw new LocalAgentError("INVALID_RESPONSE");
    return value;
  },
};
