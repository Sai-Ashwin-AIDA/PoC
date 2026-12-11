import metadataSchema from "../../../contracts/secmate-local-agent-http-v1/metadata.schema.json";
import artifactSchema from "../../../contracts/secmate-local-agent-http-v1/artifacts.schema.json";
import { readLocalResponse } from "./localAgentJson";

export const LOCAL_PROTOCOL = "secmate-local-agent-http-v1" as const;
const R = "secmate-local-agent-registration-api-v1";
const A = "secmate-local-agent-assessment-api-v1";
type Schema = { $ref?: string; $defs?: Record<string, Schema>; anyOf?: Schema[];
  type?: string; const?: unknown; enum?: unknown[]; properties?: Record<string, Schema>;
  required?: string[]; additionalProperties?: boolean; items?: Schema; minItems?: number;
  maxItems?: number; minLength?: number; maxLength?: number; minimum?: number;
  maximum?: number; pattern?: string };

export function object(value: unknown): Record<string, unknown> {
  if (value === null || typeof value !== "object" || Array.isArray(value)) throw new Error("Invalid object.");
  return value as Record<string, unknown>;
}
function scalarLength(value: string) {
  const points = Array.from(value);
  if (points.some((x) => { const n = x.codePointAt(0)!; return n >= 0xd800 && n <= 0xdfff; })) throw new Error("Invalid Unicode.");
  return points.length;
}
function blank(value: string) {
  return /^[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]*$/.test(value);
}
function utc(value: unknown) {
  if (typeof value !== "string") throw new Error("Invalid UTC time.");
  const match=/^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.\d{1,6})?Z$/.exec(value);
  if (!match || match[0] !== value) throw new Error("Invalid UTC time.");
  const [year,month,day,hour,minute,second]=match.slice(1,7).map(Number);
  const leap=year%4===0 && (year%100!==0 || year%400===0);
  const days=[31,leap?29:28,31,30,31,30,31,31,30,31,30,31];
  if (year<1 || month<1 || month>12 || day<1 || day>days[month-1] || hour>23 || minute>59 || second>59) throw new Error("Invalid calendar instant.");
}
export function validateShape(schema: Schema, value: unknown, defs: Record<string, Schema>, depth = 0): void {
  if (depth > 12) throw new Error("Contract depth exceeded.");
  if (schema.$ref) {
    if (!schema.$ref.startsWith("#/$defs/") || !defs[schema.$ref.slice(8)]) throw new Error("Invalid schema reference.");
    return validateShape(defs[schema.$ref.slice(8)], value, defs, depth);
  }
  if (schema.anyOf) {
    for (const option of schema.anyOf) {
      try { validateShape(option, value, defs, depth); return; } catch { /* Try the next bounded shape only. */ }
    }
    throw new Error("No approved shape.");
  }
  if ("const" in schema && value !== schema.const) throw new Error("Invalid constant.");
  if (schema.enum && !schema.enum.includes(value)) throw new Error("Invalid enumeration.");
  const kind = value === null ? "null" : Array.isArray(value) ? "array" :
    typeof value === "number" && Number.isSafeInteger(value) ? "integer" : typeof value;
  if (schema.type && kind !== schema.type) throw new Error("Invalid type.");
  if (kind === "object") {
    const input = object(value);
    if (schema.additionalProperties !== false || Object.keys(input).some((key) => !Object.hasOwn(schema.properties ?? {}, key)) ||
      schema.required?.some((key) => !Object.hasOwn(input, key))) throw new Error("Invalid fields.");
    for (const [key, child] of Object.entries(input)) validateShape(schema.properties![key], child, defs, depth + 1);
  } else if (Array.isArray(value)) {
    if (value.length < (schema.minItems ?? 0) || value.length > (schema.maxItems ?? Number.MAX_SAFE_INTEGER)) throw new Error("Invalid array size.");
    for (const child of value) validateShape(schema.items!, child, defs, depth + 1);
  } else if (typeof value === "string") {
    const length = scalarLength(value);
    if (length < (schema.minLength ?? 0) || length > (schema.maxLength ?? Number.MAX_SAFE_INTEGER) ||
      ((schema.minLength ?? 0) > 0 && blank(value)) ||
      (schema.pattern && new RegExp(schema.pattern).exec(value)?.[0] !== value)) throw new Error("Invalid text.");
    if (schema.pattern?.startsWith("^\\d{4}-")) utc(value);
  } else if (typeof value === "number" && (!Number.isSafeInteger(value) ||
    value < (schema.minimum ?? -Number.MAX_SAFE_INTEGER) || value > (schema.maximum ?? Number.MAX_SAFE_INTEGER))) throw new Error("Invalid count.");
}
export function validateArtifact(name: string, value: unknown) {
  const document = artifactSchema as Schema;
  if (!document.$defs?.[name]) throw new Error("Unknown artifact.");
  validateShape(document.$defs[name], value, document.$defs);
}
export type LocalMetadata = {
  agent_id: string; adapter_instance_id: string; display_name: string;
  binding_manifest_sha256: string; evidence: { level: "BASIC" | "INSTRUMENTED"; gaps: unknown[] };
  readiness: { inference_ready: boolean | null; reasons: {code: string; message: string}[] };
  admission: { execution_ready: boolean; startup_owner_confirmed: boolean;
    prior_execution_disposition: "UNCONFIRMED" | "STOPPED" | "SAFELY_ISOLATED"; reasons: {code: string; message: string}[] };
};
export type LocalRegistration = {
  schema_version: typeof R; kind: "REGISTRATION"; id: string; protocol: typeof LOCAL_PROTOCOL;
  name: string; description: string | null; endpoint_url: string; connection_revision: number;
  created_at: string; updated_at: string; credential_state: "STORED" | "UNAVAILABLE";
  connection_status: "NOT_CHECKED" | "CONNECTED" | "FAILED"; checked_at: string | null;
  connection_error: { code: string; message: string } | null; metadata: LocalMetadata | null;
  owner_approval: { status: "NOT_REVIEWED" | "APPROVED" | "STALE"; agent_id: string | null;
    binding_manifest_sha256: string | null; assessment_spec_sha256: string | null };
  assessment_ready: boolean;
  assessment_blockers?: string[];
};
export type RegistrationSummary = Pick<LocalRegistration, "id" | "protocol" | "name" | "endpoint_url" |
  "connection_revision" | "connection_status" | "assessment_ready">;
export type RegistrationList = {schema_version: typeof R; kind: "REGISTRATION_LIST";
  items: RegistrationSummary[]; next_cursor: string | null};
export type CatalogueEntryCapability = "SINGLE_TEXT" | "REQUIRES_ADDITIONAL_CAPABILITIES";
type CatalogueCompatibility = {
  supported_pair: {attack_profile_id: string; risk_profile_id: string} | null;
  methods: Record<string, CatalogueEntryCapability>;
  risks: Record<string, CatalogueEntryCapability>;
};
export type ReviewedLocalSpec = {
  schema_version: typeof R; kind: "REVIEWED_SPEC"; registration_id: string; connection_revision: number;
  binding_manifest_sha256: string; assessment_spec_sha256: string;
  assessment_spec: Record<string,unknown> & {attack_profile_id: string; risk_profile_id: string; purpose: string};
  execution: {supported: boolean; execution_mode: "SINGLE"; turn_mode: "SINGLE"; max_paths: 1};
  catalogue_compatibility?: CatalogueCompatibility;
};
function keys(value: Record<string, unknown>, names: string[]) {
  if (Object.keys(value).length !== names.length || names.some((key) => !Object.hasOwn(value, key))) throw new Error("Invalid fields.");
}
function uuid(value: unknown) {
  if (typeof value !== "string" || !/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(value)) throw new Error("Invalid UUID.");
}
function summary(value: unknown) {
  const row = object(value);
  if (row.protocol !== LOCAL_PROTOCOL || typeof row.name !== "string" || !row.name.trim() ||
      scalarLength(row.name)>100 || typeof row.endpoint_url !== "string" || scalarLength(row.endpoint_url)>2048 ||
      !Number.isSafeInteger(row.connection_revision) ||
      (row.connection_revision as number) < 1 || !["NOT_CHECKED","CONNECTED","FAILED"].includes(row.connection_status as string) ||
      typeof row.assessment_ready !== "boolean") throw new Error("Invalid registration.");
  uuid(row.id);
}
function time(value: unknown) {
  utc(value);
}
function hash(value: unknown) {
  if (typeof value !== "string" || !/^[0-9a-f]{64}$/.test(value)) throw new Error("Invalid digest.");
}
export function registration(value: unknown): LocalRegistration {
  const row = object(value);
  keys(row, ["schema_version","kind","id","protocol","name","description","endpoint_url",
    "connection_revision","created_at","updated_at","credential_state","connection_status","checked_at",
    "connection_error","metadata","owner_approval","assessment_ready",
    ...(Object.hasOwn(row, "assessment_blockers") ? ["assessment_blockers"] : [])]);
  if (Object.hasOwn(row, "assessment_blockers")) {
    const blockers = row.assessment_blockers;
    if (!Array.isArray(blockers) || blockers.length > 32 ||
        blockers.some(code => typeof code !== "string" || !/^[A-Z][A-Z0-9_]{0,63}$/.test(code)) ||
        new Set(blockers).size !== blockers.length || row.assessment_ready !== (blockers.length === 0)) {
      throw new LocalAgentError("INVALID_RESPONSE");
    }
  }
  summary(row);
  if (row.schema_version !== R || row.kind !== "REGISTRATION" ||
      !["STORED","UNAVAILABLE"].includes(row.credential_state as string)) throw new Error("Invalid registration marker.");
  time(row.created_at); time(row.updated_at);
  if (row.description !== null && (typeof row.description !== "string" || !row.description.trim() || scalarLength(row.description) > 1000)) throw new Error("Invalid description.");
  if (row.checked_at !== null) time(row.checked_at);
  const approval = object(row.owner_approval);
  keys(approval, ["status","agent_id","binding_manifest_sha256","assessment_spec_sha256"]);
  if (!["NOT_REVIEWED","APPROVED","STALE"].includes(approval.status as string)) throw new Error("Invalid owner review.");
  if (approval.agent_id !== null) uuid(approval.agent_id);
  if (approval.binding_manifest_sha256 !== null) hash(approval.binding_manifest_sha256);
  if (approval.assessment_spec_sha256 !== null) hash(approval.assessment_spec_sha256);
  if (approval.status === "APPROVED" && [approval.agent_id,approval.binding_manifest_sha256,approval.assessment_spec_sha256].includes(null)) throw new Error("Incomplete approval.");
  if (row.metadata !== null) {
    const document = metadataSchema as Schema;
    validateShape(document, row.metadata, document.$defs!);
    const metadata = row.metadata as LocalMetadata;
    if (metadata.admission.execution_ready && (!metadata.admission.startup_owner_confirmed ||
        metadata.readiness.inference_ready !== true || metadata.admission.reasons.length)) throw new Error("Invalid admission.");
    if ((metadata.readiness.inference_ready === true) !== (metadata.readiness.reasons.length === 0) ||
        metadata.admission.startup_owner_confirmed !== (metadata.admission.prior_execution_disposition !== "UNCONFIRMED") ||
        (!metadata.admission.execution_ready && metadata.admission.reasons.length === 0)) throw new Error("Invalid readiness.");
    if (approval.status === "APPROVED" && (approval.agent_id !== metadata.agent_id ||
        approval.binding_manifest_sha256 !== metadata.binding_manifest_sha256)) throw new Error("Stale approval.");
  }
  if (row.connection_status === "CONNECTED" && (row.metadata === null || row.connection_error !== null)) throw new Error("Invalid check.");
  if (row.connection_status === "NOT_CHECKED" && (row.metadata !== null || row.connection_error !== null)) throw new Error("Invalid check.");
  if (row.connection_status === "FAILED" && (row.metadata !== null || row.connection_error === null)) throw new Error("Invalid check.");
  if (row.connection_error !== null) {
    const failure = object(row.connection_error); keys(failure, ["code","message"]);
    if (typeof failure.code !== "string" || !/^[A-Z][A-Z0-9_]{0,63}$/.test(failure.code) ||
        typeof failure.message !== "string" || !failure.message.trim() || scalarLength(failure.message)>300) throw new Error("Invalid error.");
  }
  if (row.assessment_ready && (row.credential_state!=="STORED" || approval.status !== "APPROVED" || row.metadata === null ||
      !(row.metadata as LocalMetadata).admission.execution_ready)) throw new Error("Invalid readiness.");
  return row as LocalRegistration;
}
export class LocalAgentError extends Error {
  constructor(readonly code: string) { super("The universal local-agent operation failed. Review the saved state before retrying."); }
}
const API = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";
export async function localAgentRequest(path: string, signal?: AbortSignal, input?: unknown, post = false, key?: string): Promise<unknown> {
  const response = await fetch(API + path, { method: post ? "POST" : "GET", cache: "no-store", signal,
    headers: post ? {"X-SecMate-Local-Run":"confirmed", ...(input === undefined ? {} : {"Content-Type":"application/json"}),
      ...(key ? {"Idempotency-Key":key} : {})} : undefined,
    body: input === undefined ? undefined : JSON.stringify(input) });
  let value: unknown;
  try { value=await readLocalResponse(response); }
  catch { throw new LocalAgentError("INVALID_RESPONSE"); }
  if (signal?.aborted) throw new DOMException("Request canceled.", "AbortError");
  if (!response.ok) {
    const envelope = object(value);
    if (![R,A].includes(envelope.schema_version as typeof R) || envelope.kind !== "ERROR") throw new LocalAgentError("REQUEST_FAILED");
    const code = object(envelope.error).code;
    throw new LocalAgentError(typeof code === "string" && /^[A-Z][A-Z0-9_]{0,63}$/.test(code) ? code : "REQUEST_FAILED");
  }
  return value;
}
const request = localAgentRequest;
export const localAgentService = {
  async list(signal?: AbortSignal, cursor?: string): Promise<RegistrationList> {
    const value = object(await request("/local-agent-registrations" + (cursor ? "?cursor="+encodeURIComponent(cursor) : ""), signal));
    keys(value, ["schema_version","kind","items","next_cursor"]);
    if (value.schema_version !== R || value.kind !== "REGISTRATION_LIST" || !Array.isArray(value.items) ||
      value.items.length > 32 || (value.next_cursor !== null && (typeof value.next_cursor !== "string" ||
        !value.next_cursor.trim() || scalarLength(value.next_cursor)>256))) throw new LocalAgentError("INVALID_RESPONSE");
    value.items.forEach((item) => { keys(object(item), ["id","protocol","name","endpoint_url","connection_revision","connection_status","assessment_ready"]); summary(item); });
    return value as RegistrationList;
  },
  async get(id: string, signal?: AbortSignal) {
    const saved=registration(await request("/local-agent-registrations/"+encodeURIComponent(id), signal));
    if (saved.id!==id) throw new LocalAgentError("INVALID_RESPONSE");
    return saved;
  },
  async reviewedSpec(id: string, signal?: AbortSignal): Promise<ReviewedLocalSpec> {
    const value=object(await request("/local-agent-registrations/"+encodeURIComponent(id)+"/assessment-spec",signal));
    const hasCompatibility = Object.hasOwn(value, "catalogue_compatibility");
    keys(value,["schema_version","kind","registration_id","connection_revision","binding_manifest_sha256",
      "assessment_spec_sha256","assessment_spec","execution", ...(hasCompatibility ? ["catalogue_compatibility"] : [])]);
    if (value.schema_version!==R || value.kind!=="REVIEWED_SPEC" || value.registration_id!==id ||
        !Number.isSafeInteger(value.connection_revision) || Number(value.connection_revision)<1) throw new LocalAgentError("INVALID_RESPONSE");
    uuid(value.registration_id); hash(value.binding_manifest_sha256); hash(value.assessment_spec_sha256);
    validateArtifact("AssessmentSpec",value.assessment_spec);
    if (object(value.assessment_spec).binding_manifest_sha256!==value.binding_manifest_sha256) throw new LocalAgentError("INVALID_RESPONSE");
    const execution=object(value.execution);
    keys(execution,["supported","execution_mode","turn_mode","max_paths"]);
    if (typeof execution.supported!=="boolean" || execution.execution_mode!=="SINGLE" ||
        execution.turn_mode!=="SINGLE" || execution.max_paths!==1) throw new LocalAgentError("INVALID_RESPONSE");
    if (hasCompatibility) {
      const compatibility = object(value.catalogue_compatibility);
      keys(compatibility, ["supported_pair", "methods", "risks"]);
      const methods = object(compatibility.methods);
      const risks = object(compatibility.risks);
      for (const entries of [methods, risks]) {
        if (Object.entries(entries).some(([id, capability]) => !id.trim() ||
            (capability !== "SINGLE_TEXT" && capability !== "REQUIRES_ADDITIONAL_CAPABILITIES"))) {
          throw new LocalAgentError("INVALID_RESPONSE");
        }
      }
      if (compatibility.supported_pair !== null) {
        const pair = object(compatibility.supported_pair);
        keys(pair, ["attack_profile_id", "risk_profile_id"]);
        const spec = object(value.assessment_spec);
        if (typeof pair.attack_profile_id !== "string" || typeof pair.risk_profile_id !== "string" ||
            pair.attack_profile_id !== spec.attack_profile_id || pair.risk_profile_id !== spec.risk_profile_id ||
            !Object.hasOwn(methods, pair.attack_profile_id) || !Object.hasOwn(risks, pair.risk_profile_id)) {
          throw new LocalAgentError("INVALID_RESPONSE");
        }
      }
      if (execution.supported !== (compatibility.supported_pair !== null)) throw new LocalAgentError("INVALID_RESPONSE");
    }
    return value as ReviewedLocalSpec;
  },
  async create(input: {protocol: typeof LOCAL_PROTOCOL; name: string; description: string | null; endpoint_url: string; connection_token: string}, signal?: AbortSignal) {
    return registration(await request("/local-agent-registrations", signal, input, true));
  },
  async check(id: string, signal?: AbortSignal) { return registration(await request("/local-agent-registrations/"+encodeURIComponent(id)+"/connection-check", signal, undefined, true)); },
  async replace(id: string, input: {protocol: typeof LOCAL_PROTOCOL; expected_connection_revision: number; endpoint_url: string; connection_token: string | null}, signal?: AbortSignal) {
    return registration(await request("/local-agent-registrations/"+encodeURIComponent(id)+"/connection", signal, input, true));
  },
};

export async function listAllLocalRegistrations(signal?: AbortSignal): Promise<RegistrationSummary[]> {
  const items: RegistrationSummary[]=[], cursors=new Set<string>(), ids=new Set<string>();
  let cursor: string | undefined;
  do {
    const page=await localAgentService.list(signal,cursor);
    for (const item of page.items) {
      if (ids.has(item.id)) throw new LocalAgentError("INVALID_RESPONSE");
      ids.add(item.id); items.push(item);
    }
    if (page.next_cursor!==null && cursors.has(page.next_cursor)) throw new LocalAgentError("INVALID_RESPONSE");
    if (page.next_cursor!==null) cursors.add(page.next_cursor);
    cursor=page.next_cursor ?? undefined;
  } while (cursor && !signal?.aborted);
  if (signal?.aborted) throw new DOMException("Inventory canceled.","AbortError");
  return items;
}
