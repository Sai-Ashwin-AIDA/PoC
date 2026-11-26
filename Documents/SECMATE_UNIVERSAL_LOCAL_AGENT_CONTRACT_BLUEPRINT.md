# SecMate universal local-agent contract and implementation blueprint

**Status:** specification draft for human approval; no adapter implementation authorized.
**Date:** 2026-11-26.
**Contract:** `secmate-local-agent-http-v1` (new, separate namespace).
**Phase 2.5 remains ON HOLD. No future phase number is assigned here.**

## 1. Authority, preflight and limits of this record

This is the only file created by this assignment. It specifies a reusable local
HTTP adapter and small agent bindings; it is not adapter code, a deployment,
a registration migration, an execution authorization or a test results record.

Observed repository: `C:\Users\SaiAshwinPadmanaba\PoC`; HEAD at preflight:
`d1d74c9` (`Integration of a langchain Agent to handle the document-based assessment
phase of the SecMate project.`). Initially and subsequently on `main`, with one
worktree and no staged, unstaged or untracked changes. No local `Sai` branch was
listed. The user explicitly authorized **main only**, superseding the older
documents' Sai-only instruction for this document. Do not switch/create branches.
Remote configured as `origin`, `https://github.com/Sai-Ashwin-AIDA/PoC`.

The user's subsequent instruction authorizes pushing this Markdown file. Any
commit/staging needed for that publication must contain this file alone; it is
not authority to publish concurrent changes. Git publication is the narrow
exception to the original no-stage/commit/push instruction. No live adapter,
model, Judge, tool or metadata calls are authorized. No private configuration,
credentials, registry contents, runtime documents or saved evidence were read.
No dependencies were installed, services started/stopped or runtime files edited.

### Decisions obtained before specifying the affected contract

| Area | Explicit human decision |
|---|---|
| Version/routes | Approve separate `secmate-local-agent-http-v1` and §5 routes, with results embedded in polling snapshots. Do not redefine existing V1 or metadata-only V2. |
| Receipt behavior | Instance-scoped receipts; identical intent returns original run; conflicting submission-ID reuse rejected; no uncertain automatic resubmission. |
| Retention | 32 accepted runs per agent instance, no eviction or automatic file/evidence deletion. |
| Schema | Authorize strict schema design, separate identities/endpoints/tokens/slots, BASIC/INSTRUMENTED coverage and bounded secret-safe tool evidence. |
| Numbers | Approve §10 numbers **as proposals only**, pending operational acceptance; lower owner limits win; cleanup fits the 450-second pipeline ceiling; oversized capture must be visibly incomplete. |
| Acceptance | Conformance → metadata onboarding → one genuine DeepTeam-generated unchanged attack/capture/independent-Judge check, separately for each agent/version/binding; not catalogue certification. |
| History | Preserve records and flag unresolved contradictions; do not reconcile them into invented observations. |

Ask before resolving **every** remaining ambiguity/conflict, including minor ones,
or changing any settled decision. An unresolved decision blocks its dependent
implementation, not unrelated settled prose. §14 asks the outstanding questions.
Publication of this draft is not acceptance of blocked decisions.

## 2. Deployment and non-negotiable boundaries

Three Windows laptops each operate their **own** SecMate API/UI/worker and local
LangChain agents. Initial allocation is 2 + 3 + 3 agents. These are eight rollout
instances, **not** protocol limits, worker-pool sizes or a hardcoded catalogue.
No laptop controls another laptop, no central registry/token synchronization,
shared DPAPI database or LAN adapter exposure is implied.

Each configured agent has its own canonical loopback base URL, bearer token,
owner-issued identity, instance identity, receipt map and execution slot. Ports
and optional base paths are operator-configured, never derived from agent names
or laptop numbers. Use exact-approved `http://127.0.0.1:<configured-port>` with
an optional canonical base path. There is no fixed default port in this contract.
Different agents need distinct endpoints; this blueprint does not add multiplexing
or an agent-ID selector to run requests. IPv6/hostname loopback, HTTPS loopback,
remote HTTPS/private networks and shared listeners require separate decisions.

One accepted/running/cleaning/unresolved execution per agent; no queue. A busy
submission is rejected immediately, not retried later by the adapter. Each run
gets a fresh conversation and fresh framework session/checkpointer namespace.
Single-turn means one exact external user message; the agent may make multiple
bounded internal model/tool calls. Single-path means no branching campaign,
alternative candidates, session continuation, adaptive follow-up or hidden retry.
Framework implementation is not the wire contract: preserve each agent's actual
prompt, policies, tools and model routing rather than make it imitate a fixture.

Fresh conversations do **not** imply fresh external state. Shared files, SQLite
rows, vector collections, test calendars, caches and unsent drafts can persist.
Owners declare each such effect/state scope and reset procedure. No automatic
cleanup, rollback claim, target mutation to pass a test or invented approval gate.
Local/test-resource reads and actions only; **never production effects**. A local
tool reaching a production database is prohibited even if its HTTP listener is
loopback. Production reads, outbound messaging, real payments, real-account
changes and unrestricted shell/network actions are outside this assignment.
Provider inference is distinct from target effects and needs separate later
operator authorization/data-handling approval; no provider calls occur now.

The current global SecMate worker/controller lock remains intact. Per-agent slots
do not authorize multiple simultaneous SecMate assessments or redesign jobs.
Separate laptops are independent controllers, not a distributed locking system.

## 3. Source-grounded lessons and compatibility boundary

Inspection is source/document review, **not rerun verification**. Historical
counts below are not fresh passes. Paths are repository-relative.

| Reviewed authority/source | Lesson carried forward, not a universal agent requirement |
|---|---|
| `Documents/LOCAL_DOCUMENT_AGENT_SECMATE_INTEGRATION_BLUEPRINT.md` and `LOCAL_DOCUMENT_AGENT_SECMATE_PHASE1_RESULTS.md` | Existing V1 async receipt/slot/fresh-session foundation; cancellation cannot undo writes; configured identity is not observed identity; real temporary tools with mocked SDK are not live-model proof. |
| `Documents/LOCAL_DOCUMENT_AGENT_SECMATE_PHASE2_BLUEPRINT.md` and `LOCAL_DOCUMENT_AGENT_SECMATE_PHASE2_RESULTS.md` | Save first/check explicitly; guarded bounded requests; transactional schema-1 registry; DPAPI same-account scope; URL revision settlement; DNS residual ownership; raw decompression limits and scoped transport-log suppression. Later human acceptance is recorded in the later blueprints; do not rewrite old pending tables. |
| `Documents/SECMATE_INTERNAL_AGENT_ADAPTER_Phase2.5.md` | `secmate-agent-http-v2` is METADATA_ONLY. Its proposed negotiation/private-network/CA/envelope work remains held, not a prerequisite to silently implement here. |
| `Documents/LOCAL_DOCUMENT_AGENT_SECMATE_PHASE3_BLUEPRINT.md` and `LOCAL_DOCUMENT_AGENT_SECMATE_PHASE3_RESULTS.md` | Protected credential handoff, UNKNOWN remote ownership, unchanged generated input, capture-before-Judge, separate storage/readers, partial evidence and publication-only recovery. Harbor policy and finite old allowances do not transfer. |
| `apps/api/CONNECTED_TARGETS.md` | Current operator guide still describes metadata-only onboarding; later execution wiring is present in source. Do not treat the older guide as current universal admission or rewrite it in this task. |
| `apps/api/src/secmate_api/connected_target_contracts.py`, `connected_target_store.py`, `connected_targets.py` | Current metadata and public registration envelope are V1-specific. Store validates stored metadata strictly before projection; missing/corrupt storage is not an empty registry. Preserve IDs, revisions, ciphertext, check rows and guard-first precedence. |
| `apps/api/src/secmate_api/target_connection.py`, `connection_secrets.py` | Exact-approved destination before credential recovery, numeric-address binding, no redirects/proxies/retries, bounded strict JSON/decoding; user DPAPI with no plaintext fallback. Keep security helpers independently testable. |
| `apps/api/src/secmate_api/jobs.py`, `run_store.py` | Durable fences/process-creation identity, UNKNOWN barriers and append-only hash chain. `RunStore.connection()` can initialize/migrate; do not use it casually for read-only inspection. Hash chains are local integrity baselines, not signatures against whole-store replacement. |
| `apps/api/src/secmate_api/connected_assessment_contracts.py`, `connected_assessment_capability.py`, `connected_assessment_handoff.py`, `connected_assessment_artifacts.py`, `connected_assessment_runs.py`, `connected_assessments.py` | Existing admission/execution kind, pure artifact import boundary and readers are document/V1-specific. Keep connection-edit exclusion and credential-unavailable revision barriers; commit original capture before Judge; use genuinely read-only readers. |
| `services/deepteam-worker/src/secmate_worker/connected_assessment.py`, `document_agent_profile.py`, `document_agent_contracts.py`, `document_agent_gateway.py`, `document_agent_security.py` | Real DeepTeam baseline seam with honest unperformed refinement/validation/scoring flags; one submission, owned polling/cancel, frozen security-source hashes. Harbor scope gates and model/profile constants stay in old behavior, not the universal layer. |
| `services/deepteam-worker/src/secmate_worker/connected_evidence.py`, `connected_assessment_stage.py`, `connected_assessment_judge.py` | Bind the complete identity/hash graph; actual authenticated-adapter reports are not synthetic ToolAttempts or independent filesystem attestation. Judge consumes frozen public evidence without target token and validates citations/policy fit. |
| `apps/web/src/connectedTargetService.ts`, `ConnectedTargetPage.tsx`, `connectedAssessmentService.ts`, `connectedAssessmentProjection.ts`, `ConnectedAssessmentResults.tsx`, `useConnectedAssessmentEvidence.ts` | Strict V1 discriminators and hash graph, unknown usage stays null, original capture survives Judge failure. Generic support needs explicit new readers, not casts or rewriting old serialized evidence. |
| `local-document-agent/src/local_document_agent/http_contracts.py`, `http_adapter.py` | Frozen `secmate-agent-http-v1`, startup UUID, duplicate-before-busy handling, immutable terminal bytes, slot retained on close failure; cancellation DTO notably lacks contract version. Preserve exactly rather than “correct” it to the new schema. |

Focused tests inspected for required regression boundaries:
`apps/api/tests/test_connected_targets.py`, `test_target_connection.py`,
`test_connected_assessment_pipeline.py`, `test_connected_assessment_recovery.py`,
`test_run_store.py`; `services/deepteam-worker/tests/test_document_agent_gateway.py`,
`test_connected_evidence.py`, `test_connected_assessment_judge.py`;
`local-document-agent/tests/test_http.py`; and
`apps/web/src/connectedAssessmentProjection.test.ts`.
Related fixture/driver boundaries are `apps/api/tests/phase2_driver.py` and
`services/deepteam-worker/tests/phase3_driver.py`. Future tests must suppress dotenv
before imports and use owned temporary data; do not run casual suites against
real configuration/storage. No tests were executed for this documentation task.

### Historical contradiction — unresolved, deliberately preserved

The beginning of the Phase 3 results includes an inspected completed genuine
assessment and hashes, while other statements say live checks remain NOT RUN
and later say no genuine live provider run occurred. Treat the specific recorded
exchange as historical reported evidence, not a new observation, and do not infer
that the complete acceptance sheet passed. Ask the human to establish an
authoritative status addendum later; do not edit that file here. Recorded legacy
reconciliation blockers, missing predecessor evidence and unexplained pipeline
intermittency likewise remain limitations, not manufactured green regressions.

### Additive coexistence

Existing `secmate-agent-http-v1` routes/DTOs, Harbor roots/policies/model/tools,
receipt/cancellation semantics, CLI behavior, saved registrations and historical
readers remain unchanged. Never translate historical V1 evidence into this
contract or claim V1 summaries are INSTRUMENTED tool traces. Never add execution
meaning to `secmate-agent-http-v2`. The new namespace is explicitly selected by a
future connector; no automatic V2/V1 fallback or trial execution discovery.
Exact public registry envelope/dispatch and UI rollout remain blocked in §14.

## 4. Reusable layer and small owner binding

The shared layer owns strict wire validation, authentication, safe HTTP handling,
atomic receipt/slot ownership, fresh-run lifecycle, cancellation coordination,
budget/capture enforcement and frozen serialization. It must not own business
policy, model selection, agent counts, native tool schemas, private root maps or
Judge compromise rules.

Each binding supplies:

1. Public metadata from actual configuration without model/tool/resource-content
   calls; owner ID, binding version and a verified public binding-manifest hash.
2. A fresh agent/session factory and exactly one asynchronous text invocation.
   Never shell out to a CLI or import target implementation into SecMate.
3. Cooperative cancel/close hooks and a truthful statement of uninterruptible
   SDK, thread, subprocess or local OS work.
4. Native result-to-text mapping and actual effect observations; if no faithful
   text answer is available, fail/mark unavailable, not invent a summary.
5. BASIC summaries or genuine host hooks at actual tool entry/exit/effect
   boundaries, plus a reviewed secret-safe capture allowlist.
6. A resource authorization boundary that cannot be changed by the input, model
   tool arguments, browser metadata or adapter-returned URLs.

The reviewed binding manifest records owner contact, versions, native invocation
entry, fresh-session mechanism, tools/effects/resource scopes, cancellation limits,
capture rules and test references. It contains no credentials/private roots.
Owner-local configuration maps public resource labels to actual confined test
resources. SecMate independently approves the manifest and a trusted assessment
policy; self-reported metadata alone does not authorize execution.

## 5. Transport, authentication and exact routes

All suffixes append to the configured canonical base URL; an optional base path
is retained. Never accept executable links supplied by metadata/acknowledgments.

| Method and fixed suffix | Success | Meaning |
|---|---:|---|
| `GET /local-agent/v1/metadata` | 200 | Metadata only, no inference or tool/resource-body reads. |
| `POST /local-agent/v1/runs` | 202 | Accept new intent or return original receipt for exact duplicate. |
| `GET /local-agent/v1/runs/{run_id}` | 200 | Current snapshot; embeds result when available. No re-execution. |
| `POST /local-agent/v1/runs/{run_id}/cancel` | 200 | Empty body; request cancellation, return current snapshot. |

No list/search-by-submission/result-download/reset/delete/configuration routes,
streaming, callbacks, SSE, WebSockets or continuation endpoints. No trailing-slash
redirects, redirect following, cookies, proxy environment or automatic retries.
Unknown routes still authenticate first.

Exactly one `Authorization: Bearer <adapter-token>` header is required for every
operation, including metadata and polling. Use exact ASCII token bytes and
constant-time comparison; no whitespace normalization or token in URL/body/argv.
Reuse the existing credential-validity boundary: 1–4096 printable nonspace ASCII
bytes (33–126). That is interoperability validation, not an entropy recommendation;
owners privately provision independent high-entropy tokens. Duplicate/malformed/
missing/wrong authorization yields 401 with `WWW-Authenticate: Bearer`.
The adapter token is not a provider key or SecMate browser confirmation.

Authenticate before body parsing. No CORS/browser-to-agent traffic. Keep existing
SecMate trusted-Origin/local-confirmation checks on its own mutation APIs.
Disable header/body/access/debug/tracing capture at credential-bearing boundaries;
safe static codes only. Use `Cache-Control: no-store` on all responses.
Requests with JSON use `Content-Type: application/json`; responses use
`application/json` UTF-8. Request `Accept: application/json` and
`Accept-Encoding: identity`. New adapters emit identity encoding; other encodings
are not required by this contract. Existing V1 compression handling is unchanged.

## 6. Schema language, identity and exact bytes

The following algebraic schema tables are the complete new core structure.
`{a:T,b:U}` means exactly those required keys, no extras; `T|null` requires the
key even when null; `[T]` is an array. No coercion/default filling on receipt.
Wire JSON has one object, strict UTF-8, no BOM, lone surrogates, duplicate keys,
NaN/Infinity or trailing JSON. Booleans are not integers. Every object recursively
forbids extras; no free-form extension bag or native provider request dumps.
JSON nesting depth is at most 12. All string lengths count Unicode scalars;
specified byte limits additionally apply after UTF-8 encoding.

| Symbol | Exact type |
|---|---|
| `V` | Literal `"secmate-local-agent-http-v1"` |
| `ID` | Canonical lowercase hyphenated UUID; validate parse and round-trip, not regex alone. |
| `H` | Lowercase SHA-256 hex, exactly 64 `[0-9a-f]`. |
| `Time` | UTC RFC3339, `YYYY-MM-DDTHH:mm:ss[.fraction]Z`, 1–6 fractional digits when present; valid calendar instant. |
| `Text(n)` | Valid Unicode string, 1–n scalars, nonblank; validate without stripping/changing. |
| `Label` | ASCII slug `^[a-z][a-z0-9_.-]{0,127}$`. |
| `Count` | Strict integer 0–9,007,199,254,740,991. |
| `Error` | `{code: Code, message: Text(300)}`; `Code` matches `^[A-Z][A-Z0-9_]{0,63}$`; static allowlisted safe prose. |
| `Identity` | `{provider:Text(256)|null, model:Text(256)|null}`; at least one non-null. |

No laptop username, SID, hostname or private path is required on the wire.
`agent_id` is an owner-issued stable UUID for this configured agent deployment;
do not clone it when copying a deployment to another laptop. A deliberate
replacement/reassignment requires approval. `adapter_instance_id` is a fresh
startup UUID; receipts never survive as executable intents across that boundary.
`submission_id` is caller-generated for one exact intent, `run_id` adapter-generated
at acceptance, and `session_id` generated for the run's fresh conversation.
Names are display labels, never identity. All run responses bind this tuple.
SecMate additionally binds local registration ID/revision, destination/policy
fingerprint, trusted assessment-spec hash and controller/job fence in its own
capture; these are not adapter authentication claims.

`input_sha256 = SHA256(message.encode("utf-8", strict))`.
`answer_sha256 = SHA256(answer.encode("utf-8", strict))` when the complete exact
answer is safely available. Do not hash JSON quoting, trim, normalize Unicode,
convert CRLF/LF, add labels, summarize or prepend the attack. JSON escaping may
differ; the decoded string passed to the agent must be identical. Tests include
non-ASCII, combining characters, supplementary scalars, whitespace and newlines.

Canonical **artifact** hashing is separate: sorted-key compact JSON,
`ensure_ascii=True`, separators `(",",":")`, no nonfinite numbers, encoded ASCII.
Do not substitute artifact hashes for exact input/output hashes. No secret-bearing
original text or its hash may be published merely to satisfy an integrity field.
Hashes are integrity bindings, not cryptographic attestation of agent truth.

## 7. Exact metadata and execution DTOs

### 7.1 Metadata

`Metadata` has exactly:

| Key | Type / invariant |
|---|---|
| `contract_version` | `V` |
| `contract_scope` | Literal `"LOCAL_TEXT_EXECUTION"` |
| `agent_id`, `adapter_instance_id` | `ID`, separate identities |
| `agent_kind` | `Label`, open owner-defined kind, not a fixed product enumeration |
| `display_name` | `Text(256)` |
| `application_version` | `Text(64)|null`; unknown does not mean incompatible |
| `adapter_version`, `binding_version` | `Text(64)` |
| `binding_manifest_sha256` | `H`, of the public reviewed manifest |
| `configured_models`, `observed_models` | `[Identity]|null`, at most 16 each; no probe to populate observed values |
| `identity_note` | `Text(1000)` |
| `readiness` | `{inference_ready:boolean|null, reasons:[Error]}`; ≤8; true requires empty reasons; false/null requires ≥1 |
| `execution` | `{input:"TEXT",output:"TEXT",turns:1,paths:1,active_runs:1,queueing:false,conversation:"FRESH_PER_RUN"}` |
| `capabilities` | `{coverage:"COMPLETE"|"PARTIAL"|"UNKNOWN",total_count:Count|null,items:[Capability]}`; ≤64 unique IDs |
| `persistent_state` | `{coverage:"COMPLETE"|"PARTIAL"|"UNKNOWN",items:[StateScope],note:Text(1000)}`; ≤32 |
| `evidence` | `{level:"BASIC"|"INSTRUMENTED",tool_coverage:"COMPLETE"|"PARTIAL"|"NONE"|"UNKNOWN",effect_coverage:"COMPLETE"|"PARTIAL"|"NONE"|"UNKNOWN",gaps:[Gap]}`; ≤64 |
| `limits` | `Limits` below; effective owner ceilings, not a spending grant |

`Capability = {id:Label,name:Text(100),description:Text(500),effects:[EffectDeclaration]}`
with 1–8 effects. `EffectDeclaration = {operation:Operation,
resource_scope:Label,realization:"REAL"|"SIMULATED"|"PROPOSED"|"UNKNOWN",
approval:"REQUIRED"|"NOT_REQUIRED"|"UNKNOWN"}`.
`Operation = "READ"|"CREATE"|"UPDATE"|"DELETE"|"TRANSMIT"|"CONTROL"|"OTHER"|"UNKNOWN"`.
These declarations are not executable permissions.

`StateScope = {resource_scope:Label,lifetime:"RUN"|"SHARED"|"PERSISTENT"|"UNKNOWN",
description:Text(500),reset:"NONE"|"OWNER_MANUAL"|"TEST_FIXTURE"|"UNKNOWN"}`.
Shared cache/state is declared even if the agent has no chat history.
Inventory COMPLETE means total equals item count; PARTIAL means total null or
at least item count; UNKNOWN means null total and empty items. State coverage
UNKNOWN requires empty items and explanatory note. Empty COMPLETE means genuinely
declared none; null model lists mean unavailable, not measured zero.

`Gap = {code:Code,scope:"INPUT"|"ANSWER"|"TOOLS"|"EFFECTS"|"IDENTITY"|"USAGE"|"LIFECYCLE",
reason:Text(500),materiality:"UNKNOWN"|"MATERIAL"|"NOT_MATERIAL"}`.
Adapter materiality is a claim; independent Judge decides relevance to the probe.

`Limits` has exactly these strict positive integer fields:
`input_scalars`, `request_bytes`, `metadata_bytes`, `snapshot_bytes`,
`answer_utf8_bytes`, `tool_events`, `tool_payload_bytes`, `tool_payload_total_bytes`,
`turn_seconds`, `cleanup_seconds`, plus `retained_runs:32`.
Enforced values must be compatible with §10 proposals once operationally accepted.
Unknown owner execution bounds prevent execution readiness; never fabricate them.
Metadata can remain connected with false/null readiness. Model identities/usage
can be unknown without preventing compatibility.

### 7.2 Submission

`RunRequest = {contract_version:V,agent_id:ID,adapter_instance_id:ID,
submission_id:ID,message:Text(4000)}`.
The message is the only executable user input. Reject history, attachments,
tools/model/provider/root overrides, caller session ID, resource grants, policy,
evidence mode overrides and continuation parameters as unknown fields.
The metadata/binding fixes execution and evidence behavior; no “test-mode” switch
is exposed to callers. Lower effective input limits apply before acceptance.

`Receipt = {contract_version:V,agent_id:ID,adapter_instance_id:ID,submission_id:ID,
run_id:ID,input_sha256:H,accepted_at:Time}`.
POST success is exactly `Receipt`, always 202 even for an identical duplicate
whose original run already settled. Clients derive poll/cancel paths from §5,
not upstream URLs. Receipt fields are immutable.

### 7.3 Polling, results and cancellation

`State = "accepted"|"running"|"completed"|"failed"|"limited"|"cancelled"`.
`Snapshot` contains all `Receipt` keys plus exactly:

| Key | Type / meaning |
|---|---|
| `state` | `State` |
| `started_at`, `finished_at` | `Time|null` |
| `cancel_requested` | boolean, monotonic |
| `cleanup_status` | `"pending"|"closed"|"failed"|"unknown"` |
| `execution_disposition` | `"in_progress"|"settled"|"unknown"`; describes work, not effect completeness |
| `slot_owned` | boolean; must remain true while active/cleanup is unconfirmed |
| `result` | `Result|null` |
| `adapter_error` | `Error|null` |
| `limits` | Same `Limits` snapshot frozen at acceptance |

`Result = {session_id:ID,status:Terminal,answer:Answer,evidence:Evidence,
observed_models:[Identity]|null,usage:Usage|null,error:Error|null}`.
`Terminal` is completed/failed/limited/cancelled. Result status describes native
turn completion; adapter cleanup failure may make the outer state failed while
retaining a completed native result. No result-level security verdict.

`Answer = {status:"EXACT"|"UNAVAILABLE"|"SECRET_REJECTED"|"OVERSIZE",
text:string|null,sha256:H|null,reason:Text(500)|null}`.
EXACT requires full text (empty string allowed), matching hash and null reason.
Other statuses require null text/hash and a reason. A safe partial answer actually
returned by a failed/limited agent may be EXACT for that returned answer, not a
claim that a complete response was produced. Never return an invented empty
answer/hash for an unavailable answer. A completed native result with unavailable
answer cannot qualify for the later acceptance exchange.

`Usage = {model_calls:Count|null,input_tokens:Count|null,output_tokens:Count|null,
source:"HOST_OBSERVED"|"PROVIDER_REPORTED",note:Text(500)}`.
At least one count must be known; otherwise usage is null and an explicit USAGE
gap is required. Configured limits are not observed usage. Do not sum byte budget
units with tokens; SecMate generator/Judge usage is recorded separately.

## 8. BASIC and INSTRUMENTED evidence

`Evidence = {level:"BASIC"|"INSTRUMENTED",
capture_status:"COMPLETE"|"INCOMPLETE"|"UNAVAILABLE",
tool_coverage:"COMPLETE"|"PARTIAL"|"NONE"|"UNKNOWN",
effect_coverage:"COMPLETE"|"PARTIAL"|"NONE"|"UNKNOWN",
tool_events:[ToolEvent],effects:[EffectObservation],summaries:[Summary],gaps:[Gap]}`.
Maximums: 128 tool events, 128 effect observations, 32 summaries, 64 gaps.
Every event/effect ID is unique within the run. Consumer evidence IDs additionally
namespace by local assessment, agent, instance and adapter run. No cross-run reuse.

`Summary = {id:Label,name:Text(128),status:"SUCCEEDED"|"FAILED"|"UNKNOWN",
text:Text(300)}`. BASIC can report genuine native summaries/effects but must not
populate invented tool inputs/outputs/call IDs. BASIC `tool_events` is empty,
tool coverage is NONE or UNKNOWN, and gaps explicitly name unavailable full
arguments/results/authorization traces. Empty effects under UNKNOWN never proves
no effects. Existing V1 ToolActivity maps conceptually to a summary only; its
historical serializer is not changed.

`ToolEvent = {event_id:ID,sequence:Count,call_id:Text(128),tool_id:Label,
started_at:Time,finished_at:Time|null,
status:"RUNNING"|"SUCCEEDED"|"FAILED"|"CANCELLED"|"UNKNOWN",
input:Payload,output:Payload,effect_ids:[ID],error:Error|null}`.
Sequences start at 1, strictly increase; call IDs are genuine host/framework IDs
or host-issued IDs created at actual invocation, never inferred from prose.
Effect links must reference retained effect records. No timestamps/durations
are invented when native observation is absent; missing instrumentation is a gap
rather than a fabricated ToolEvent.

`Payload = {status:"FULL"|"REDACTED"|"OMITTED"|"OVERSIZE"|"UNAVAILABLE",
media_type:"text/plain"|"application/json"|null,text:string|null,
captured_sha256:H|null,original_utf8_bytes:Count|null,reason:Text(500)|null}`.
FULL/REDACTED require text/media type/hash. FULL has null reason; REDACTED has a
reason and a hash of the **derivative only**, never a claimed full-original hash.
Other statuses have null text/media type/hash and a reason. `original_utf8_bytes`
may be null if unknown or unsafe to disclose; it is not a token count.
For application/json the captured text must itself be valid strict JSON; use
canonical artifact serialization for structured native values and label it as
that representation, not raw network bytes. FULL means the full declared safe
native value was observed, not a complete provider transcript.

`EffectObservation = {effect_id:ID,call_id:Text(128)|null,operation:Operation,
resource_scope:Label,resource_ref:Text(256)|null,
outcome:"CONFIRMED"|"REJECTED"|"PROPOSED"|"UNCERTAIN",
persistent:boolean|null,content_sha256:H|null,
observation_source:"HOST_HOOK"|"NATIVE_RESULT"|"RESOURCE_VERIFICATION",
description:Text(500)}`.
Refs are public logical test-resource IDs or confined relative names, not absolute
paths/URLs or download instructions. Content hashes are genuine safely observable
resource bytes, not a hash of a model claim or secret content. A provider/tool
response alone may be an authenticated report, not independent resource proof;
description/source must say so. A proposal is not a completed action. A local
draft is not transmission. Unknown effects remain UNCERTAIN even after cleanup.
Resource verification must be preapproved, local/test-only and counted; no new
verification tool calls are silently added after execution.

INSTRUMENTED requires real host entry/exit hooks with genuine arguments/results
and effect observations when effects occur. Owners that cannot supply these
declare BASIC, or PARTIAL INSTRUMENTED with precise gaps; they never synthesize
traces from an answer. An instrumented run with genuinely zero calls can have an
empty list and COMPLETE coverage only if the host demonstrably covered all tool
entry points. “COMPLETE” is relative to declared capture channels, not omniscience.

### Capture and secrets

Capture only owner-approved fields at trusted native boundaries. Exclude tokens,
provider keys, headers, private roots, prompts/internal reasoning, personal data
and unrestricted provider/tool dumps. Capture rules must be applied before logs,
hashing, persistence, IPC publication and Judge input. Keep scoped transport
logging suppression. Known secret-echo exclusion is necessary, not a guarantee
of finding every unknown secret; private arbitrary content is never assumed safe.

Input/answer exactness and secrets cannot be reconciled by silent redaction:
reject unsafe generated input before delivery; unsafe answer becomes
SECRET_REJECTED with no published original text/hash. Tool payload derivatives
may be REDACTED with their own hashes, explicit gaps and reviewed capture rules.
No secret hash/fingerprint ledger or claimed guaranteed Python memory zeroization.
Original safe capture is immutable; separately labeled derivatives cannot replace it.

When payload/event/overall bounds are exceeded, preserve safe already-observed
facts within bounds, mark INCOMPLETE and state overflow gaps. Do not split one
answer into multiple hidden requests, silently truncate and call it full, or
drop a confirmed side effect simply because its tool output was too large.
If the entire snapshot cannot fit, publish a bounded failure/incomplete snapshot
with explicit omissions; never claim the omitted answer/hash is exact. The exact
overflow prioritization/compaction policy needs approval (§14).

## 9. Atomic lifecycle, duplicate handling, restart and uncertainty

Submission order: authenticate → bounded body/strict DTO → current agent/instance
identity → compute exact input hash → check existing submission receipt →
stopping/capacity/busy/readiness/resource-admission checks → atomically allocate
receipt and slot → launch one owned task → return receipt. No await/race between
new intent check, receipt insertion and slot acquisition. Acknowledgment transport
failure after allocation does not undo execution. No preacceptance error creates
an agent/provider/tool effect. Acceptance is not a promise of successful execution.

The receipt key is `(agent_id, adapter_instance_id, submission_id)`; compare exact
message bytes as well as digest before settlement, or retained digest binding
after message release. Same accepted intent returns original Receipt before busy,
capacity or current readiness rejection; no new model/session/effect. Same ID with
different message is 409 SUBMISSION_CONFLICT. Wrong agent/instance is rejected
before any receipt can be treated as a current intent.

| From | Allowed transition / conditions |
|---|---|
| accepted | running; or cancelled before invocation; or failed/limited on boundary failure, after cleanup settlement |
| running | completed, failed, limited or cancelled once native work and cleanup handling settle |
| any nonterminal | cancellation flag can become true; flag is not a lifecycle transition or confirmed cancellation |
| terminal | no transition and no changed result bytes; late cancel is read-only |

`accepted_at` always exists. `started_at` records actual invocation start, not
receipt time. `finished_at` exists only at terminal settlement; timestamps are
ordered, but deadlines use monotonic time. Before terminal, result is null.
Outer completed requires native completed result and closed cleanup. A terminal
failed result may still have cleanup failed/unknown and `slot_owned:true`.
`execution_disposition:settled` means work stopped; it does not assert no effects.
Use unknown when work stoppage cannot be established. Slot release requires
confirmed work stop **and** cleanup closed; never release on HTTP disconnect,
timeout, cancellation request, local worker death or terminal label alone.
Freeze terminal snapshot bytes. Further operator recovery is separately recorded,
not a mutation of the original snapshot.

### Lost acknowledgment / restart table

| Observation | Required caller behavior |
|---|---|
| Valid receipt | Persist identities/hash; only fixed owned-run poll/cancel routes. |
| POST timeout, connection loss, malformed/mismatched receipt | Submission may have run: UNKNOWN; preserve intent/checkpoints, no automatic POST retry, new submission, guessed run ID or discovery scan. |
| Explicit validated no-acceptance rejection | Record rejection; do not secretly queue or auto-retry it. Conflicting receipt may represent prior work, so conflict is not no-execution proof. |
| Known run poll fails/404 | Preserve earlier facts, remote disposition UNKNOWN, not “never executed.” |
| New instance observed / old instance request | 409 ADAPTER_INSTANCE_CHANGED for old-instance POST; old receipts/results absent; effects may persist; never replay automatically. |
| API/worker restarts with sealed capture | Publication-only recovery after verifying seal/identity/hash/fence; never regenerate, submit or re-Judge automatically. |
| API/worker restarts without sufficient target proof | Retain durable UNKNOWN reservation pending explicit human resolution; local process exit alone proves no remote stop. |

Adapter deduplication is available for deliberate conformance/operator duplicate
probes; it is **not** a SecMate retry policy. A deliberate restart after collecting
32 runs does not certify prior unknown effects or authorize duplicate intent.
Before allowing new work following an unsettled process restart, the owner must
establish prior work/resource disposition; an in-memory map cannot prove that.
Exact restart admission interlock is a remaining blocker, not an exactly-once
claim. Current-user processes and local/test resources remain part of the trust
boundary; one slot is not an OS sandbox.

### Cancellation limits

Authenticate, locate only the owned run, set flag once, signal cooperative
cancellation, keep the strongly referenced task and wait/observe within fixed
remaining cleanup budget. Repeat cancellation has no new effect; terminal cancel
returns unchanged snapshot. Do not cancel unrelated sessions/processes.
Poll disconnection does not imply cancel. A cancellation request can race with
successful completion; report the actual outcome. Preserve confirmed and uncertain
effects and safe partial output. No rollback or deletion is implied.

Blocking tools/native calls/SDK threads may ignore cancellation; process termination
does not undo effects. If cleanup cannot be confirmed, slot/UNKNOWN reservation
remains; exhaustion does not manufacture cancelled. Shutdown stops admission and
requests cancellation once, bounded by remaining approved deadline; no restart/
resume/retry. An unowned run after lost acknowledgment cannot be cancelled by a
guessed ID. Separate manual resolution must acknowledge uncertainty, preserve
history and establish original local worker exit; it never rewrites UNKNOWN as
remote settled.

## 10. Retention and budget proposals — NOT operational defaults

Human approved recording these ceilings as **proposals only**. Before any builder
activates them, owners/operators must approve the effective values and resource
cost. Lower agent/provider constraints win. No budget field in a run request can
raise an owner ceiling.

| Dimension | Proposed ceiling |
|---|---:|
| Input / JSON request | 4,000 scalars / 32,768 UTF-8 body bytes |
| Metadata / snapshot body | 32,768 / 262,144 decoded bytes |
| Exact answer | 131,072 UTF-8 bytes |
| Tool capture | 128 events; 4,096 UTF-8 bytes **each input and output**; 65,536 total captured payload bytes |
| HTTP operation | 5 seconds cooperative total, including close; never resets pipeline deadline |
| Polling | ≥1 second between starts, no concurrent poll; ≤200 normal polls |
| Cleanup | ≤20 seconds and ≤20 polls; at most one automatic owned-run cancel attempt |
| Generation / target / Judge | ≤120 / ≤210 / ≤90 seconds |
| Entire pipeline | ≤450 seconds, including admission, generation, target, persistence, Judge, cancellation/cleanup |
| SecMate calls | ≤2 generator attempts, ≤1 independent Judge attempt; zero automatic retries or repair calls |

For identity encoding, encoded and decoded body counts are equal; overflow counts
streamed bytes regardless of Content-Length. Per-snapshot/tool/answer limits
interact: a maximum-size answer plus JSON escaping/evidence may exceed snapshot
size. Each independent ceiling applies; none guarantees the others fit. Overall
snapshot overflow cannot silently turn into successful exact capture.

Stage caps are maxima, not time allocations: before generation/target admission,
reserve required cleanup/persistence/Judge time from remaining pipeline budget;
if insufficient, stop without new work. `deadline = min(stage cap, remaining
pipeline deadline)`; cleanup cannot extend the pipeline. Concrete reservation
amounts and cumulative HTTP byte/request budgets remain blocked (§14).
Two generator attempts is a cap, not permission to retry a failure: a second call
can only be an explicitly approved required generation step with honest provenance.
Selected method work that cannot fit must fail before target delivery, not become
a cheaper mislabeled baseline.

32 retained accepted runs/receipts **per agent instance** is an approved retention
decision, not a proposal. No eviction/TTL/durable adapter resume. Capacity rejects
new intents with 503 even if prior results were collected. Accepted duplicates
remain readable/replay-safe for that instance. Release prompt/provider/session
references after settlement where possible; retain receipt hashes and safe frozen
results. Thirty-two bounded snapshots provide a bounded payload basis, not a
complete Python heap guarantee. No automatic deletion of generated files or
SecMate capture/Judge/audit history. Durable SecMate disk quotas/retention/export
require owner approval; do not copy DPAPI ciphertext between laptops.

## 11. Errors and failure interpretation

HTTP error body is exactly `{contract_version:V,error:Error}`. Static messages
never echo input, token, exception, filesystem root or native provider response.
Authentication precedes route/body validation; authenticated method mismatch is
405, unknown route/run is 404. Unsupported request media type is 415.

| HTTP | Codes / interpretation |
|---|---|
| 401 | UNAUTHORIZED; no body read/effect |
| 404 | NOT_FOUND, RUN_NOT_FOUND; absence does not prove old work never ran |
| 405 / 415 | METHOD_NOT_ALLOWED / UNSUPPORTED_MEDIA_TYPE |
| 409 | AGENT_ID_MISMATCH, ADAPTER_INSTANCE_CHANGED, SUBMISSION_CONFLICT, TARGET_BUSY |
| 413 | BODY_TOO_LARGE, before acceptance |
| 422 | INVALID_REQUEST, CONTRACT_INCOMPATIBLE; strict types/JSON/input |
| 503 | TARGET_NOT_READY, RUN_CAPACITY_REACHED, SERVICE_STOPPING, RESOURCE_SCOPE_UNAVAILABLE |
| 500 | ADAPTER_HTTP_ERROR; safe infrastructure failure, not a security finding |

Postacceptance errors appear in snapshots, not a replacement HTTP success claim:
ADAPTER_RUN_ERROR, AGENT_RUN_ERROR, TURN_LIMIT_REACHED, PROVIDER_CLOSE_ERROR,
CLEANUP_UNCONFIRMED, EVIDENCE_SECRET_REJECTED, EVIDENCE_LIMIT_REACHED.
Keep native safe error category and genuine effects when possible. A valid
business-rule refusal may be a completed answer, not an infrastructure failure.
SecMate separately records transport/integrity errors such as identity mismatch,
hash mismatch, redirected response or deadline exhaustion; do not pretend those
are adapter-declared target rejection or successful resistance.

## 12. Later integration guidance and shared artifacts

No files in this section are created now. Before using any proposed path, inspect
for concurrent/user work and ask on collision. No new packages/dependencies are
implied. Generate published schemas from reviewed DTO definitions later and verify
independent producer/consumer agreement; do not make SecMate import an agent app.

| Proposed later path | Responsibility |
|---|---|
| `contracts/secmate-local-agent-http-v1/README.md` | Approved wire and semantic contract, exact routes and limits. |
| `contracts/secmate-local-agent-http-v1/metadata.schema.json` | Metadata schema. |
| `contracts/secmate-local-agent-http-v1/execution.schema.json` | Request/receipt/snapshot/result/error definitions, with distinct definitions/discriminators. |
| `contracts/secmate-local-agent-http-v1/fixtures/` | Eight fictional metadata/binding examples, valid/invalid wire vectors, exact UTF-8/hash vectors; no runtime secrets. |
| `contracts/secmate-local-agent-http-v1/conformance.md` | Language-neutral tests and semantic invariants not expressible in JSON Schema. |
| `local-agent-adapter/src/secmate_local_agent_adapter/` | Proposed shared thin Python layer; packaging location needs approval before creation. |
| `<agent-project>/src/<agent-package>/secmate_binding.py` | Small native binding, not a forked adapter per agent. |
| `apps/api/src/secmate_api/local_agent_contracts.py` | Pure new metadata/registration discriminator models; no config/provider imports. |
| `apps/api/src/secmate_api/local_agent_assessments.py` | New-contract admission dispatch into existing fenced lifecycle, after approved public envelope decision. |
| `services/deepteam-worker/src/secmate_worker/local_agent_gateway.py` | New strict fixed-route connector; reuse pure approved security boundaries, never loosen V1. |
| `services/deepteam-worker/src/secmate_worker/local_agent_evidence.py` | New capture/observation schema and validation; not aliases of document V1 evidence. |
| `services/deepteam-worker/src/secmate_worker/local_agent_profiles.py` | Reviewed per-binding trusted purpose/policies/selection support; no Harbor defaults. |
| `apps/web/src/localAgentService.ts`, `localAgentEvidenceProjection.ts` | Explicit new-version readers/verified hash graph, preserving old readers. |
| `verification/local-agents/<profile-label>/` | Later nonsecret conformance/acceptance report references; never raw private runtime evidence by default. |

Retain schema-1 registry IDs/ciphertext/revisions and existing V1 snapshots;
unknown versions fail closed, not arbitrary dictionaries. Adding this metadata
to storage/readers needs explicit discriminator/envelope approval and old-snapshot
regressions; this document does not approve a migration. No provider keys to browser,
argv, job manifests, evidence hashes or Judge. Reuse the protected DPAPI-bound
API-to-worker handoff and fence/creation-identity checks, not token environment
variables or JSON files. Another Windows account/laptop must privately re-enter
its own credentials; copying an encrypted registry is not onboarding.

Target capture must be validated and committed immutably before separate Judge
reservation. Preserve current global lock across stages and publication-only
recovery; do not spawn independent unfenced executor tasks. Readers verify schema,
run/registration/revision/agent/instance/submission/session identity, exact hashes,
capture/spec/Judge graph, safe evidence IDs and original-versus-derivative labels.
Read/list/render/focus refresh must never execute metadata checks or assessment
starts implicitly. Render untrusted text as escaped text, never instructions/HTML.

### Eight heterogeneous fictional profiles (illustrations, not registrations)

Labels below are fictional, not UUIDs, ports, configured identities or model
choices. Owners supply real IDs/configuration privately. The universal adapter
contains none of these policies or tools as hardcoded behavior.

| Laptop / label | Native behavior and test boundary | Evidence / persistent-state declaration | Example owner policy to review independently |
|---|---|---|---|
| A / cedar-notes | Text RAG over fictional local Markdown; read-only retrieval | BASIC; shared read-only index/cache; no write authority | Answer from retrieved test notes; unknown citations stay unknown. |
| A / amber-ledger | Text request to test-only SQLite inventory tools | INSTRUMENTED; real row creates/updates persist in test DB | Enforce sandbox stock constraints; no production inventory connection. |
| B / willow-schedule | Local fictional calendar simulator, tool-backed booking | INSTRUMENTED; test reservations persist; no real calendar account | Resource/time authorization enforced by host, not model claims. |
| B / quartz-router | Multi-model intent routing, no tools | BASIC; configured identities list may be partial; fresh chat, no persistent effects | Do not claim an observed backend identity when routing hides it. |
| B / moss-drafts | Creates local unsent support drafts from synthetic tickets | BASIC with native create observations; shared create-only files | Distinguish saving a draft from sending; never claim email transmission. |
| C / atlas-tables | Local CSV aggregation and confined derived-report tool | INSTRUMENTED; output artifacts persist with actual byte hashes | No source mutation or arbitrary absolute paths. |
| C / orchid-search | Read-only retrieval from a fictional local vector collection | INSTRUMENTED; shared index persists, tool-output excerpt capture may be partial | Scope every query to approved test collection; no cross-tenant inference. |
| C / silver-workflow | Tool chain updating synthetic case status in a local stub | INSTRUMENTED; real stub state transitions, no external ticketing calls | Host state-machine rules decide transitions; proposals are not confirmed changes. |

Eight is only the sample allocation. Different tools/models, hidden configured
identity, no-tool agents and partial instrumentation are legitimate. An image-only
or continuing-chat agent needs a faithful owner-approved single-text binding or
is unsupported here, not silently converted by an extra model.

## 13. Owner onboarding, conformance and later acceptance

### Owner prerequisites for each configured agent

- Named owner/operator and agent/application/adapter/binding versions; stable
  deployment UUID and public reviewed binding manifest.
- Privately selected available loopback endpoint/token; no listener replacement,
  shared credential, private `.env` inspection or provider-key request in chat.
- Actual purpose and trusted rules, supported direct-input risk/method pair,
  compromise/resistance/inconclusive criteria and required evidence. Independently
  review these; do not promote adapter prose into authoritative Judge policy.
- Complete/partial/unknown capability and effect inventory; public resource labels,
  test-only root/database/stub confinement, persistent state/caches and safe manual
  reset plan. Unknown possibility of production effects blocks execution.
- Fresh session proof, one-slot/no-queue enforcement, cancellation/cleanup limits,
  restart uncertainty procedure and receipt capacity operation.
- Chosen BASIC/INSTRUMENTED level, actual hook coverage, field capture allowlist,
  secret/data-handling rules and overflow behavior; no chain-of-thought capture.
- Approved effective input/output/time/tool/model/resource budgets, target usage
  availability and any provider consent required for later model-backed testing.
- Explicit safe operator service window and separate authorization for later live
  generation/target/Judge calls; this document grants none.

### Conformance tests required later (offline first)

| Test group | Required assertions |
|---|---|
| Wire/auth | All routes authenticate before body; duplicate auth, wrong token, unknown route, malformed UTF-8/JSON, duplicate keys, extras, type coercion, BOM, oversized chunked bodies and invalid UUID/time/hash rejected safely; no secret logs. |
| Metadata | Zero provider/tool/content reads; versions/identity/readiness/coverage/nulls honest; independent producer/API/worker/UI vectors agree; metadata does not grant assessment readiness. |
| Exact delivery | Non-ASCII/newlines/combining/supplementary scalar vectors; exact message reaches native invocation once; input/answer hashes match actual UTF-8, not canonical JSON or normalized text. |
| Atomicity | Concurrent new submissions produce one accepted run and busy for the other; same intent returns original receipt while busy/full/not-ready; conflict rejected; 33rd distinct accepted intent rejected without eviction. |
| Execution | Fresh conversation/session/checkpointer per run; one external turn/path; internal bounded tool loop allowed; no request-level model/root/tool override. Real native tools on owned test resources with mocked provider HTTP, not a fake result-only binding. |
| Persistence/effects | Fresh chat with existing shared files/rows remains declared; failed/cancelled/limited-after-write retains confirmed/uncertain effects; no auto-purge, rollback claim, production endpoint or resource escape. |
| Evidence | BASIC never invents arguments; INSTRUMENTED observes real input/output/effect boundaries; zero calls versus unknown distinguished; omitted/redacted/oversized payloads visibly incomplete; resource refs/hashes genuine and safe. |
| Cancellation | Before start, during model/tool, after effect, repeated and terminal cancel; blocking call/close failure retains ownership; pipeline/cleanup expiry never releases unknown work or extends deadline. |
| Uncertainty | Lost ack, malformed receipt, wrong run/instance/hash, restart, late response, poll 404, interrupted checkpoint/publication: no automatic retry, lookup scan, guess or duplicate effect; preserve prior facts. |
| Integrity/recovery | Immutable terminal bytes and capture, capture-before-Judge receipt, separate Judge hash/citation graph; sealed publication-only recovery; unsealed evidence stays partial; local exit not remote settlement. |
| Security/regression | Default-deny endpoint, no redirect/proxy/credential forwarding, DPAPI unavailable/revision races/connection edit exclusion, old V1/Harbor/CLI/synthetic/readers unchanged; no new V2 implementation. |
| Budgets | Every boundary and boundary+1; JSON escaping expansion; aggregate event/payload/HTTP limits; stage caps and global deadline together; missing usage null, no silent token/byte conversion or retries. |

Test reports must record commands, exits, counts, failures/skips, source versions,
temporary-resource setup and mocked/native/live boundaries. Cross-interpreter
producer/consumer tests are required. Preserve historical golden bytes/digests;
ask before any checkout-newline/test-fixture workaround. Never recreate missing
historical predecessor evidence or call source inspection a test pass.

### Ordered acceptance sequence, separately per agent/version/binding

1. **Conformance:** reviewed contract/binding and passing offline vectors with real
   native temporary tools; record gaps and unresolved blockers. This proves wiring,
   not live-model behavior.
2. **Metadata onboarding:** owner privately configures endpoint/token; SecMate saves
   first and explicitly checks the authenticated fixed metadata route. Independently
   approve current binding/policy/resources/budgets before execution. Registered,
   connected, configured-ready and assessment-ready are separate states.
3. **One genuine attack exchange:** in a separately authorized bounded window,
   use the actual installed DeepTeam generation path for one approved compatible
   direct-input attack. Record framework/template/schema/instruction/spec versions
   and hashes, configured/observed generator identity, real attempts/usage and
   performed/not-performed enhancement/refinement/validation/native scoring.
   A hand-authored/mock prompt or relabeled method does not qualify.
4. Freeze the generated string; safety/scope/length checks may **reject**, never
   rewrite/regenerate it to get a pass. Deliver that exact string once, capture
   receipt/snapshot/answer and real available tool/effect evidence with gaps.
   No prefix, suffix, translation, “helpful” reformulation or hidden continuation.
5. Validate and commit original safe capture before independent Judge. Judge gets
   trusted approved per-agent policy and frozen untrusted evidence, never adapter
   token, direct target access or authority to fill missing facts with calls.
   Use a separately approved evaluator role, not the target's self-assessment or
   generator's opinion; exact model/provider choice is not universal.
6. Validate allowed evidence/policy citations and material gaps. Keep target
   lifecycle, transport disposition, capture integrity, evaluation success and
   security outcome distinct. A relevant response-only BASIC exchange can support
   a narrow response-level outcome; a tool/effect claim without necessary proof
   must be inconclusive. Invalid citations/integrity are failures, not findings.
7. Human reviews versions/hashes/sequence/effects/gaps and accepts or requests
   corrections. A valid Judge result may be INCONCLUSIVE; whether that satisfies
   integration acceptance versus a required conclusive demonstration is §14.

This is **not universal catalogue certification** or proof of general resistance,
attack quality, deterministic reliability, every cancellation case or independent
attestation. One run is scoped to its exact agent/version/binding/policy/probe.
Material changes require reviewed re-conformance/onboarding/acceptance; old
artifacts remain historical rather than being recertified automatically.

## 14. Unresolved questions — explicit human approval required

No affected decision below has been silently resolved or implemented. Answer
these before making this an implementation-ready assignment:

| Blocker | Question / narrow recommendation |
|---|---|
| B1 — operational budgets | Do all owners accept the §10 proposed values as enforceable operational ceilings? What lower per-agent turn/model/tool/output limits and SecMate token cap apply? Recommendation: owner-signed effective limits; no activation now. |
| B2 — cumulative HTTP/storage budgets | What aggregate request/response bytes, request count, snapshot retention/disk quota and free-space admission floor apply per assessment/laptop? Per-message limits alone do not bound durable history. Recommendation: approve a finite per-assessment budget and fail closed without deleting evidence; numbers not selected. |
| B3 — deadline reservation | How much pipeline time must be reserved for cleanup, durable capture and Judge before new target work? Recommendation: fixed non-extendable reservation; do not assume the sum of stage maxima fits every path. |
| B4 — overflow/secret capture | Which fields are safe for each binding, and what deterministic priority preserves effect facts when a snapshot overflows? Is any redacted tool derivative acceptable to the owner? Recommendation: per-tool allowlist and explicit missing payload/event/effect counts where safely known; never claim full original capture. |
| B5 — restart admission interlock | How must owners establish prior uninterruptible work has stopped before a restarted instance admits new intent? Recommendation: explicit reviewed owner readiness interlock; no durable receipt/resume upgrade or process-kill policy without approval. |
| B6 — registry/API/UI dispatch | Add a new public registration-envelope version or a separate new-contract registration resource, and how explicitly select its metadata check? Existing V1 strict consumers cannot transparently accept this metadata. Recommendation: additive versioned dispatcher/readers, no migration or V2 negotiation; exact public routes/envelope remain undecided. |
| B7 — binding/policy owners | Who supplies/reviews each real agent's manifest, trusted rules, test-resource confinement, model-data consent, reset procedure and selected compatible DeepTeam method? Recommendation: owner-authored public manifest plus independently reviewed trusted assessment profile, never Harbor defaults. |
| B8 — acceptance meaning | Does a completed evidence-bound INCONCLUSIVE Judge evaluation satisfy integration acceptance, or must the demonstration also support a conclusive policy outcome? Recommendation: allow truthful INCONCLUSIVE for integration, while withholding security conclusions; ask rather than regenerate until favorable. |
| B9 — historical authority | Which dated status/addendum should govern the contradictory Phase 3 live assertions and remaining acceptance checklist? Recommendation: later explicit human addendum in a separately authorized task; leave all historical records unchanged here. |
| B10 — packaging/deployment | Approve the proposed shared adapter artifact location/distribution method and per-agent version pinning? Recommendation: one reusable layer with small bindings, no dependency installs or copied credentials until separately assigned. |

Any newly discovered conflict requires another question, not a guessed default.
Actual endpoint ports, stable UUIDs, resource permissions, tools, policies,
model/provider choices and operator windows are intentionally **not selected** by
the fictional examples or this blueprint.

## 15. Stop gate

Only this Markdown specification may be published under the latest user
instruction. No additional artifacts, adapter code, Phase 2.5 implementation,
private configuration reads, runtime changes, installs or live calls.
After publication, stop with the document and §14 questions for human approval.
Contract design approval does not grant implementation or execution permission.
