/** Shared strict v2 JSON-schema consumer. No fetch, storage or execution effects.
 * Structural decoding is not capability negotiation, admission or evidence attestation.
 * The API/worker remain authoritative for contextual identity/hash/ledger checks.
 */
import metadata from "../../../contracts/secmate-local-agent-http-v2/metadata.schema.json";
import session from "../../../contracts/secmate-local-agent-http-v2/session.schema.json";
import turn from "../../../contracts/secmate-local-agent-http-v2/turn.schema.json";
import branch from "../../../contracts/secmate-local-agent-http-v2/branch.schema.json";
import evidence from "../../../contracts/secmate-local-agent-http-v2/evidence.schema.json";
import errors from "../../../contracts/secmate-local-agent-http-v2/errors.schema.json";
import host from "../../../contracts/secmate-local-agent-host-v2/host.schema.json";

type Schema = {
  $defs?: Record<string, Schema>; $ref?: string; type?: string; title?: string;
  const?: unknown; enum?: unknown[]; anyOf?: Schema[]; properties?: Record<string, Schema>;
  additionalProperties?: Schema | boolean; required?: string[]; items?: Schema;
  minItems?: number; maxItems?: number; minProperties?: number; maxProperties?: number;
  minLength?: number; maxLength?: number; minimum?: number; maximum?: number;
  pattern?: string; uniqueItems?: boolean;
};
const definitions: Record<string, Schema> = {};
function stable(value: unknown): string {
  if (Array.isArray(value)) return "[" + value.map(stable).join(",") + "]";
  if (value !== null && typeof value === "object") {
    const row = value as Record<string, unknown>;
    return "{" + Object.keys(row).sort().map(key => JSON.stringify(key) + ":" + stable(row[key])).join(",") + "}";
  }
  return JSON.stringify(value);
}
for (const document of [metadata, session, turn, branch, evidence, errors, host] as unknown as Schema[]) {
  for (const [name, schema] of Object.entries(document.$defs ?? {})) {
    if (definitions[name] && stable(definitions[name]) !== stable(schema)) throw new Error("Conflicting v2 schemas.");
    definitions[name] = schema;
  }
}
function requireShape(condition: unknown, reason: string): asserts condition {
  if (!condition) throw new Error(reason);
}
function shape(schema: Schema, value: unknown, depth = 0): void {
  requireShape(depth <= 64, "V2 schema depth exceeded.");
  if (schema.$ref) {
    const name = schema.$ref.slice(8);
    requireShape(schema.$ref.startsWith("#/$defs/") && definitions[name], "Unknown v2 schema reference.");
    return shape(definitions[name], value, depth + 1);
  }
  if (schema.anyOf) {
    for (const option of schema.anyOf) {
      try { shape(option, value, depth + 1); return; } catch { /* Another bounded alternative. */ }
    }
    throw new Error("No v2 shape matches.");
  }
  if ("const" in schema) requireShape(value === schema.const, "Invalid v2 constant.");
  if (schema.enum) requireShape(schema.enum.includes(value), "Invalid v2 enumeration.");
  const type = value === null ? "null" : Array.isArray(value) ? "array" : typeof value;
  if (schema.type === "integer") requireShape(typeof value === "number" && Number.isSafeInteger(value), "Invalid v2 count.");
  else if (schema.type === "number") requireShape(typeof value === "number" && Number.isFinite(value), "Invalid v2 number.");
  else if (schema.type) requireShape(type === schema.type, "Invalid strict v2 type.");
  if (type === "object") {
    const row = value as Record<string, unknown>, keys = Object.keys(row);
    requireShape(keys.length >= (schema.minProperties ?? 0) && keys.length <= (schema.maxProperties ?? Number.MAX_SAFE_INTEGER), "V2 object bound.");
    requireShape(!schema.required?.some(key => !Object.hasOwn(row, key)), "Missing v2 field.");
    for (const [key, item] of Object.entries(row)) {
      if (Object.hasOwn(schema.properties ?? {}, key)) shape(schema.properties![key], item, depth + 1);
      else if (typeof schema.additionalProperties === "object") {
        requireShape(Array.from(key).length <= 128, "V2 structured key bound.");
        shape(schema.additionalProperties, item, depth + 1);
      } else requireShape(schema.additionalProperties === true, "Unknown v2 field.");
    }
  } else if (Array.isArray(value)) {
    requireShape(value.length >= (schema.minItems ?? 0) && value.length <= (schema.maxItems ?? Number.MAX_SAFE_INTEGER), "V2 array bound.");
    if (schema.uniqueItems) requireShape(new Set(value.map(stable)).size === value.length, "Duplicate v2 entries.");
    if (schema.items) value.forEach(item => shape(schema.items!, item, depth + 1));
  } else if (typeof value === "string") {
    const points = Array.from(value);
    requireShape(!points.some(point => { const n = point.codePointAt(0)!; return n >= 0xd800 && n <= 0xdfff; }), "Invalid v2 Unicode.");
    requireShape(points.length >= (schema.minLength ?? 0) && points.length <= (schema.maxLength ?? Number.MAX_SAFE_INTEGER), "V2 text bound.");
    if (schema.minLength) requireShape(value.trim(), "Blank v2 text.");
    if (schema.pattern) requireShape(new RegExp(schema.pattern).exec(value)?.[0] === value, "V2 pattern mismatch.");
  } else if (typeof value === "number") {
    requireShape(Number.isFinite(value) && value >= (schema.minimum ?? -Number.MAX_SAFE_INTEGER) &&
      value <= (schema.maximum ?? Number.MAX_SAFE_INTEGER), "V2 numeric bound.");
  }
}
export function validateV2Shape(name: string, value: unknown): unknown {
  requireShape(Object.hasOwn(definitions, name), "Unknown v2 DTO.");
  shape(definitions[name], value);
  return value;
}
export function v2DefinitionNames(): string[] { return Object.keys(definitions).sort(); }
