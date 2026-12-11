import { webcrypto } from "node:crypto";
import { afterEach, expect, it, vi } from "vitest";
import vector from "../../../contracts/secmate-local-agent-http-v1/fixtures/fictional-audit.json";
import hashes from "../../../contracts/secmate-local-agent-http-v1/fixtures/exact-text-hashes.json";
import { parseLocalAudit, canonicalArtifact } from "./localAgentEvidenceProjection";
import { parseLocalJson } from "./localAgentJson";

afterEach(() => vi.unstubAllGlobals());
it("verifies the new original/derivative/Judge graph independently", async () => {
  vi.stubGlobal("crypto",webcrypto);
  const audit=await parseLocalAudit(vector,vector.assessment.assessment_id);
  expect(audit.assessment.outcome).toBe("INCONCLUSIVE");
  expect(audit.capture?.artifact_kind).toBe("CAPTURE");
  expect(audit.judge_input?.artifact_kind).toBe("JUDGE_INPUT");
  expect(() => parseLocalJson('{"a":1,"\\u0061":2}')).toThrow();
});
it("rejects changed originals rather than baselining them", async () => {
  vi.stubGlobal("crypto",webcrypto);
  const changed=structuredClone(vector);
  changed.capture.latest_snapshot.result.answer.text+=" changed";
  await expect(parseLocalAudit(changed,vector.assessment.assessment_id)).rejects.toThrow();
});
it("matches exact UTF-8 vectors without CRLF/Unicode normalization", async () => {
  vi.stubGlobal("crypto",webcrypto);
  for (const value of hashes) {
    const raw=await crypto.subtle.digest("SHA-256",new TextEncoder().encode(value.text));
    const sha=Array.from(new Uint8Array(raw),(x) => x.toString(16).padStart(2,"0")).join("");
    expect(sha).toBe(value.sha256);
  }
  expect(canonicalArtifact("\x7f")).toBe('"\\u007f"');
});
it.each(['{"a":1.0}','{"a":NaN}','\ufeff{}','{"a":"\\ud800"}','{"a":1} trailing'])(
  "rejects non-strict DTO JSON: %s",(raw) => expect(() => parseLocalJson(raw)).toThrow());
