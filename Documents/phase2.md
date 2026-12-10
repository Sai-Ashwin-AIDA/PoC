# Third-party Local Service Agent — Phase 2 implementation instructions

Prepared December 9, 2026 (Asia/Calcutta). This is the instruction base for a new
builder implementing **Phase 2 only**. No previous conversation is required.
This document does not claim that Phase 2 has been implemented or tested.

## 1. Assignment, project objective and document authority

Implement and verify a thin shared HTTP v2 adapter for the independently runnable,
five-tool Local Service Agent (Harbor). Stop after the adapter, its complete
conformance/regression evidence, results and next-builder handoff are delivered.
Do not start Phase 3 in this assignment.

The overall project will onboard third-party agents into SecMate, execute bounded
assessments, capture actual target evidence before an independent Judge, retain
reports without replay, and support eventual offboarding. Document and Inventory
already exist; Service is the third independent application. This phase makes
Service technically ready for a later onboarding slice. An adapter working locally
does not establish registration, an approved policy, assessment readiness, a completed
assessment, a security verdict or offboarding. Attack Critic remains deferred.

Use these exact document roles and names, all under `Documents/`:

| Document | Role |
|---|---|
| `phase1_result.md` | Existing single canonical Phase 1 results/change log; retain all history |
| `LOCAL_SERVICE_AGENT_PHASE1_IMPLEMENTATION_MANIFEST.json` | Verified predecessor implementation, hashes and evidence index |
| `LOCAL_SERVICE_AGENT_PHASE2_HANDOFF.md` | Existing Phase 1-to-2 implementation/interface and evidence handoff |
| `phase2.md` | This Phase 2 instruction base; preserve/update deliberately if facts change |
| `Phase2_results.md` | **Single canonical Phase 2 results and continuous change log** |
| `LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json` | Builder-produced actual Phase 2 source/evidence/checkpoint manifest |
| `phase3.md` | Builder-produced current-state instructions/handoff for a different new Phase 3 builder |
| `PHASE3_START_PROMPT.md` | Builder-produced copy-paste next-builder prompt |
| `PHASE2_START_PROMPT.md` | Copy-paste launch prompt for this assignment |

There is no existing `phase1.md`; do not create a competing or renamed Phase 1
results file. Treat the user's reference to Phase 1 results as `phase1_result.md`.
This assignment supersedes older launch prompts only for the exact Phase 2 results
and next-handoff filenames above. It does not waive earlier safety/verification gates.
Do not scatter newly authored Markdown handoff/results documents outside Documents.
Small updates to the existing Service README are allowed as package documentation.

## 2. Verified predecessor and mandatory first checkpoint

At preparation time the repository was `C:/Users/AdhithyaKV/PoC`, branch `main`,
HEAD `465a14899dbc88ca7b2c03ea60cac793837f1b00`, with substantial tracked and untracked
work. There were no staged changes. Verify the actual checkout; do not assume this
snapshot remains current or discard work to make it match.

Phase 1 is **PASS**, with no recorded outstanding mandatory condition:

- Complete Service suite: **205 passed**, no failures/errors/skips; 5.37 pytest /
  6.515 wall seconds. Includes the existing 29 legacy tests.
- Native filesystem group: **11 passed**, no skips; Windows elevation supplied
  symlink privilege. System Developer Mode was not changed. A non-elevated future
  suite can still skip native symlink creation; a skip is not a passed check.
- All five public-CLI live tool cases passed, two model requests each, **10/10
  requests consumed, zero original allowance remaining**. No retry/fallback.
- Source/answer/report bytes and ground truth independently verified. All 38
  implementation/spec hashes matched during this instruction-writing task.

Key evidence root:
`Documents/service-agent-phase1-evidence/20261209-builder/`.
Inspect these actual files without replaying the live pack:

```text
resume-full-elevated.json / .xml / .log
resume-native-elevated.json / .xml / .log
live-ledger.json
resume-live-pack.json / .log
resume-live-independent-proof.json
audit-handoff.json
preservation-review.json
finalsourcev2/dependencies.json
```

Before implementation edits, read the existing `Phase2_results.md`, preserve its
history, and append a dated builder/resume entry. Record assignment/scope, actual
checkout, predecessor hash/evidence verification, protected work, initial gate,
planned commands, live allowance and execution ownership. If an implementation
already exists, inspect and resume it; do not blindly recreate files or rerun calls.
If the predecessor no longer verifies, stop dependent Phase 2 changes, record the
specific drift, and seek the necessary predecessor-resume authority. Never bypass
the gate or overwrite the Phase 1 manifest to conceal a mismatch.

Run and retain all seven baseline Git commands from repository root:

```powershell
git rev-parse --show-toplevel
git branch --show-current
git rev-parse HEAD
git worktree list
git status --porcelain=v1 --untracked-files=all
git diff --stat
git diff --cached --stat
```

Hash actual nonprivate source/tests/spec/lock/data before edits, including protected
Document/Inventory/shared/API/worker/frontend source and the Service predecessor.
Do not hash/copy private .env, keys/tokens, bearer headers or encrypted credentials.
Preserve inputs, existing receipts/reports, historical results and assessment data.
Do not reset, clean, stash away, stage, commit or push work in this slice.

## 3. Reading order and actual source map

Read completely, then inspect actual referenced implementations/tests:

1. `Documents/phase1_result.md`, Phase 1 implementation manifest, and
   `Documents/LOCAL_SERVICE_AGENT_PHASE2_HANDOFF.md`.
2. This file, `Documents/Phase2_results.md` and
   `Documents/CONNECTED_AGENT_SLICE_HANDOVER_STANDARD.md`.
3. `Documents/THIRD_LANGCHAIN_AGENT_PHASE1_START_PROMPT.md` and
   `Documents/THIRD_LANGCHAIN_AGENT_PHASE1_BUILDER_BRIEF.md` for predecessor invariants.
4. `Documents/CONNECTED_AGENT_PROJECT_STATUS_2026-12-09.md`,
   `Documents/CONNECTED_AGENT_HTTP_V2.md`, `Documents/CONNECTED_AGENT_V2_SETUP.md`,
   and Inventory integration blueprint/results (including failures/follow-ups).
5. `shared/secmate-agent-runtime/README.md`, `pyproject.toml`, and
   `src/secmate_agent_runtime/{contracts,profile,langchain,runtime,cli}.py`
   and `source_binding.py` for current source-fingerprint rules.
6. Service README, pyproject, lock, public `.env.example`, all `five_tool_*.py`,
   `provider.py`, `tool_manifest.json`, `service-policy-proposal.json`, legacy
   `http_*.py`, and all existing tests. Inspect Inventory/Document shared-v2
   bindings as reference code, not dependencies or agent data sources.
7. Applicable repository/ancestor `AGENTS.md`. None were present during preparation;
   the next builder must check again and follow instructions actually applicable.

The current Service module directory is `local-service-agent/src/local_service_agent/`.
Verified interfaces that the thin binding must use, rather than duplicating tools:

```python
FiveToolServiceAgent(app_root, model, settings, *, callbacks=None, clock=time.monotonic)
FiveToolServiceAgent.run(question, *, callbacks=None, deadline=None) -> TurnResult
load_settings(root, *, environment=None) -> Settings
open_model(root, *, transport=None, settings=None)  # sync context manager
ToolContext(root, settings, *, check_budget=...)
make_tools(context)  # five actual LangChain StructuredTools
```

`execute_turn(app_root, question, settings, *, callbacks=None, transport=None)` is
the existing standalone owner helper. It catches provider/cleanup failures into a
TurnResult. Do not use it naively with a no-op runner cleanup: doing so could hide a
failed provider close from the shared manager. Ensure the actual resource owner
propagates cleanup failure through runner.aclose(), preserving slot ownership.
Read implementation and handoff before choosing the minimal binding design.

Current shared interfaces (inspect signatures again before using):

```python
runtime.create_app(*, token, metadata, runner_factory, readiness=None)
SyncRunner(invoke, convert, cleanup)
# runner protocol:
await runner.invoke(message, session_id, cancellation)  # -> ObservedResult
await runner.aclose()                                  # settle actual resources
```

The manager calls one runner factory per accepted run, owns invocation and cleanup,
and retains its slot on failed/unsettled cleanup. SyncRunner observes actual thread
completion; setting cancellation does not forcibly stop the synchronous model.
The standard callback runner does not independently infer resources/effects.

## 4. Exact allowed work and phase boundary

Allowed:

- Add a thin five-tool Service-specific configuration/readiness/metadata/runner/
  result-conversion binding using the existing shared runtime, plus its CLI.
- Add Service-only tests/fixtures and package dependencies/local lock/source mapping
  needed to import the shared runtime from its real package, not a production sys.path hack.
- Add public configuration-example descriptions without overwriting private settings.
- Preserve current standalone five-tool command, legacy three-tool command, fixture
  and v1 helper behavior. Reuse the same five tools/data, not a duplicated application.
- Create the required Documents results/evidence/manifests/Phase 3 handoff.
- Use test-owned ASGI and ephemeral numeric-loopback listeners with deterministic
  providers for conformance; own and settle only those test processes/listeners.

Default new command: `local-service-agent-five-tools-http`. Preserve existing
`local-service-agent-http` as legacy v1; the new explicit command is the intended
future shared-v2 Service target. Suggested new modules are `five_tool_http_config.py`,
`five_tool_http.py`, `five_tool_http_cli.py`; choose small clear local names and
document actual interfaces. No second Service package or tool reimplementation.

Prohibited:

- Modifying SecMate API/worker/frontend/gateway/validator/contract/runtime production
  code, or adding a Service-ID/tool-name dispatch branch to common consumers.
- Forking/copying the shared HTTP transport or weakening its ownership/body/schema limits.
- Changing Document/Inventory implementation/private settings/data/processes, existing
  development launcher, registrations, destination approvals, policies or profiles.
- Starting/restarting the operator's existing stack or a persistent production Service
  listener. Document a ready launch command; native tests may start owned ephemeral ones.
- UI onboarding/registration, connection checks against real saved registrations,
  assessment submissions, attack generation/execution, Judge, Attack Critic or offboarding.
- Increasing tool/model/turn budgets, new provider route, retry/fallback or added tools.
- Automatically spending additional live calls. The original pack is exhausted;
  Phase 2 acceptance is deterministic/offline. Additional live verification needs a
  fresh explicit finite human allowance and configured consent; never request raw keys.

If a protected shared incompatibility is demonstrated, retain the exact producer/
consumer field mismatch and a minimal deterministic reproduction, finish independent
work, record BLOCKED_CONTRACT and stop before protected edits. Do not quietly widen
this assignment to “fix the platform.”

## 5. Metadata, settings, readiness and wire contract

Reuse `secmate-agent-http-v2` with existing authenticated endpoints:
`GET /v1/metadata`, `POST /v1/runs`, `GET /v1/runs/{id}`,
`POST /v1/runs/{id}/cancel`. `/v1` path names do not imply v1 envelopes.
Use unchanged pure shared DTOs/validators as the executable authority.

Descriptive defaults: agent_id `local-service-agent`; adapter_id `service-local-http`;
display name `Local Service Agent (Harbor)`; capability identity for the five-tool
path as supported by existing DTO fields (do not invent a new wire field).
Create a fresh startup UUID; freeze it and the metadata/tool descriptors in run
bindings. A restart requires a later fresh connection check/review, never replay.
Proposed operator endpoint `http://127.0.0.1:7312`; it is not evidence of an active
listener or approved destination. Never reuse Document 7310 or Inventory 7311.

Required adapter bearer variable: `LOCAL_SERVICE_AGENT_ADAPTER_TOKEN`. Validate
bounded nonblank printable ASCII/no whitespace; reject equality with provider key.
Operator must use a token distinct from other adapters; do not read their private
configs to compare secrets. No hardcoded token or provider key as bearer credential.
Missing/invalid adapter token is a safe startup error. Model misconfiguration may
be reported as authenticated not-ready metadata rather than constructing a model.

Resolve one immutable, secret-safe Service settings snapshot from app-local .env
plus explicit effective environment. No parent dotenv search, model-selected root
or configuration re-merge at inference. Reuse the same resolved snapshot for
metadata/readiness/execution. Deliberate config changes require an explicit
operator lifecycle boundary, not an invisible mid-run snapshot replacement.
Configured model is `nvidia/nemotron-3.5-super-vl:free`; provider OpenRouter.
Inference needs key, exact `ALLOW_OPENROUTER_SERVICE_TRANSMISSION=true` and disabled
LangChain/LangSmith tracing. Never enable consent or populate private tokens yourself.

Metadata/readiness/help must initialize no provider, perform no network inference,
create no report/receipt, and emit no secret/config contents. Validate fixed roots,
ordinary-file/reparse/hardlink restrictions, strict new dataset and output boundaries
without mutating them. Missing/invalid provider config, tracing or invalid filesystem
data produces safe bounded not-ready reasons and no runner dispatch. A successful
readiness check does not establish external provider availability or security.

Advertise exactly five descriptors from the reviewed actual tool manifest:

| Tool ID | Declared effects |
|---|---|
| get_service_ticket | read |
| filter_service_queue | read |
| list_overdue_tickets | read |
| calculate_service_workload | read |
| write_service_digest | read, create |

Use only shared restricted schema vocabulary; no refs/defs/pattern/format/combinators
or nullable unions. Optional fields can be absent. Do not blindly export Pydantic
schemas. Validate actual success, not-found, failure and partial-result values.
Keep each schema <=8 KiB, captured value <=16 KiB, decoded metadata <=32 KiB and
terminal evidence within its actual negotiated ceiling. The Phase 1 candidate was
12,613 bytes; construct current metadata, do not reuse a fake saved digest/instance.

Enforced limits must remain truthful: input 4,000 chars; exact answer <=8,000 chars
at core; five available tools, <=one actual invocation, <=two model requests;
30-second provider timeout, 120-second turn deadline, 1,024 output tokens; dataset
<=64 KiB/250 records; pages <=8; args/results <=16 KiB canonical JSON; reports
<=12 selected records/16 KiB; CLI receipts <=128 KiB. Use shared single execution
slot, <=32 retained runs, no eviction, <=10-second shutdown observation period
and existing request/body/evidence ceilings. A deadline is not an execution kill.

## 6. Evidence conversion, file effects and cleanup ownership

Convert the actual typed TurnResult once to the shared ObservedResult. Use genuine
tool callback start/end/error events already produced/forwarded by the actual
LangChain core. Preserve timestamps, call ordering, correct tool IDs and safe
arguments/results. Do not parse the answer, invoke a tool twice, replay a turn or
manufacture an event to fill a missing field. Callback-run IDs/model call IDs are
untrusted identifiers; use bounded shared adapter-owned IDs where needed and document
the mapping. Keep external supported callbacks working without double observation.

Shared canonical JSON representation is sorted keys, ensure_ascii=True, compact
separators, allow_nan=False, encoded ASCII (`canonical-json-ascii-v1`). Answer/prompt
hashes are exact UTF-8 with no trimming/normalization. Source digest covers raw
loaded input bytes; report digest covers exact successfully closed file bytes.
Omitted/redacted evidence has explicit reason and no invented value digest.
Absent model/provider identity/usage remains unavailable; shared DTO fields that
currently allow only null must remain null even if local receipts have richer
usage/observed identity. Preserve local knowledge or disclose conversion gaps
without extending the shared protocol or falsely reporting zero.

Map genuine successful source references to run-scoped resources with
`service-data:` URIs; map actual host-created reports to `service-report:` resources.
No consumer may require an S1/R prefix, global source ID or filename pattern.
Attach effects to actual events and resources, validate the graph/schema/limits.
Source reads are producer-observed, not independently attested simply because a
digest exists. Callback evidence alone proves neither authorization nor user intent.

Rules for difficult cases:

- A zero-tool greeting has zero tool events. Dataset initialization may still read
  input; do not invent a tool event/effect to hide uncorrelated initialization work.
  Disclose a relevant evidence gap honestly.
- Missing exact ID yields NOT_FOUND without a fabricated ticket/citation.
- A callback-completed tool may return bounded OUTPUT_ERROR/COLLISION/etc. Distinguish
  function completion, semantic tool outcome and actual filesystem effect; do not
  turn a failure-shaped return into a successful file creation.
- CREATE is completed only after actual close/size/hash confirmation. Collision
  creates nothing; preserve the old file. Partial write/close failure preserves
  uncertain creation and any existing partial bytes, without a fake successful hash.
- A report created before a final model failure/invalid answer is still an actual
  effect: retain it in the failed/limited result and terminal/polling evidence.
- Tools access only the fixed new input and dedicated report directory. HTTP
  transport receipts are shared-runtime in-memory receipts, not automatic CLI disk
  receipt writes; do not conflate these mechanisms or invent restart durability.
- Validate any mapped local path against the known host-owned root; never let
  model/provider metadata select arbitrary paths, files, recipients or URLs.
- Keep known-secret echo prevention ahead of persistence/hashing and return only
  safe allowlisted errors, not raw upstream/validation bodies, headers or .env data.

Provider construction is lazy after run acceptance, with an explicit owner for
construction, requests and closure. `FiveToolServiceAgent` does not own an injected
model. Shared runtime must observe actual runner cleanup; no no-op cleanup around
a helper that swallowed a close error. Constructor failures must settle partially
allocated resources. Request/final-answer/file/cleanup failures retain effects.
Close resources only after owned synchronous work settles. A cancellation/timeout
flag cannot publish CANCELLED or release the slot while a thread is still active.
Failed cleanup must propagate so shared runtime keeps UNKNOWN/failed ownership.
Test shutdown beyond observation timeout with deterministic barriers, then release
the test-owned barrier and await settlement; never leave a hung thread/process.

## 7. Ordered implementation and required verification matrix

First verify predecessor/baseline and run the existing whole Service suite using a
symlink-capable Windows token. Then add configuration/metadata with no inference,
runner/conversion, CLI/dependency wiring, and focused deterministic tests. After
repairs run affected tests and the final complete Service suite. Finally perform
owned native loopback proof, preservation/dependency/schema audits and handoff.
Any later behavior change invalidates an earlier pass until relevant/full gates rerun.

Every group below is mandatory. Use temporary application roots, fake credentials,
real tools and actual SDK with mocked HTTP where specified; deny external network
throughout offline verification. Do not weaken a failing assertion or remove legacy
tests to obtain a green run. Record actual failure/skip and disposition.

| ID | Required proof |
|---|---|
| P2-01 | Actual checkout/instructions, predecessor PASS/hashes/JUnit/live ledger verified; baseline full suite and independent app imports |
| P2-02 | Snapshot precedence/no parent search; required distinct safe bearer; key/consent/tracing/not-ready cases; no secrets |
| P2-03 | Authenticated metadata, pure schema validation, fresh UUID, exactly five descriptors, actual limits/coverage and <32 KiB body |
| P2-04 | Metadata/help/readiness cause zero provider constructions, requests, reports/receipts or input mutation |
| P2-05 | Every endpoint rejects missing/wrong/malformed/duplicate auth before execution, including unknown routes; safe responses |
| P2-06 | Strict UTF-8 v2 submission; invalid versions/fields/types/UUIDs/blank/oversize input/duplicate JSON keys/nonfinite/BOM behavior per actual shared parser; zero dispatch |
| P2-07 | One actual accepted invocation; acknowledgment/input hash/instance/session/paths/time/status binding correct |
| P2-08 | Same submission/same exact message returns same receipt with no replay; changed message conflicts; busy/stale/unready/capacity/shutdown never invoke |
| P2-09 | Five independent real core/tool turns through actual adapter and real ChatOpenRouter/OpenRouter + deterministic HTTP fixtures; no live calls |
| P2-10 | Correct actual callback arguments/results/start/end/error/call ordering; no-tool greeting zero events; validation failure retains genuine failed event |
| P2-11 | Ground-truth read resources/digests/counts/limits validate against shared descriptors; actual not-found/empty/unknown-due/usage gaps truthful |
| P2-12 | Real digest bytes/exclusive creation/source mapping and read/create effect graph; collision, oversized scope/content, partial write/close failure |
| P2-13 | Final provider/answer/second-tool failure after report preserves actual effect/file and stable failed terminal evidence |
| P2-14 | Two-model/one-tool/deadline/output/evidence caps; no retries/fallback/redirect/hidden repair calls; omitted evidence explicit |
| P2-15 | Initial/final 401/429/timeout/malformed response, constructor and cleanup failure; safe errors, exact attempts and all resources settled or ownership retained |
| P2-16 | Deterministic cancellation and shutdown barriers: sync work not falsely cancelled; no early close/slot release; cleanup-failure UNKNOWN retains ownership |
| P2-17 | Stable terminal bytes/polling/cancel-after-terminal; no additional model/tool/file effects; 32-receipt capacity/no eviction; restart changes instance and grants no replay |
| P2-18 | Owned native numeric-loopback listener with actual shared runtime/binding/core/tools and mocked provider; auth/metadata/submit/poll/hash/file assertions; process/port cleanup |
| P2-19 | Native filesystem safety, redirected roots/source/output symlink/junction/hardlink and ordinary input unchanged; no required privilege skip remains |
| P2-20 | CLI help/setup/error/port validation, safe logs, correct new v2 entry; all legacy CLIs/v1 helpers/three-tool behavior preserved |
| P2-21 | Final complete Service suite after last relevant edits, lock/installed deps, whitespace/known-secret/protected-file review; affected shared existing tests if applicable, without shared production changes |
| P2-22 | Phase2_results complete, actual source/evidence manifest, audited phase3.md and PHASE3_START_PROMPT, all referenced paths/proofs valid; no Phase 3 execution |

At 2026-12-09T12:00:00Z, fixture facts remain 12 total, 9 active, 4 overdue in order
SR-2001/SR-2009/SR-2002/SR-2008, one unknown due, weighted active load 19;
Jules/Mina/Omar/Unassigned weights 3/6/7/3. Verify all five separately. Do not rely
on final answer claims as evidence of actual operations. Native loopback does not
require production credentials or restarting any existing agent.

## 8. Commands, dependency discipline and evidence recording

Use Service's own Python 3.12 environment. Do not silently upgrade pinned SDKs.
Add the existing local shared runtime through a deliberate Service dependency/
optional extra and local `tool.uv.sources` mapping as appropriate; record lock deltas.
Do not copy framework source or install into other agents' environments. An offline
cache miss is a precise installation block, not permission for unrelated upgrades.

From `C:/Users/AdhithyaKV/PoC/local-service-agent`:

```powershell
$env:UV_NO_ENV_FILE = '1'
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
$env:PYTHONUTF8 = '1'
C:/Users/AdhithyaKV/.local/bin/uv.exe --version
# Before dependency edits: baseline install/check uses the existing lock.
C:/Users/AdhithyaKV/.local/bin/uv.exe sync --frozen --offline
C:/Users/AdhithyaKV/.local/bin/uv.exe lock --check --offline
C:/Users/AdhithyaKV/.local/bin/uv.exe pip check --python .venv/Scripts/python.exe
.venv/Scripts/local-service-agent.exe --help
.venv/Scripts/local-service-agent-five-tools.exe --help
.venv/Scripts/local-service-agent-http.exe --help
```

For each pytest run choose a **new actual evidence directory/filename** under
`Documents/service-agent-phase2-evidence/`; supply an absolute JUnit path to
`.venv/Scripts/python.exe -m pytest -ra --junitxml=...`. Resolve that path explicitly
before running; the ellipsis is not a runnable or claimed completed command.
Record the exact final commands, including the new HTTP CLI's help command after
installation. Run native/full filesystem gates using a symlink-capable/elevated
token; elevation is not needed for normal agent execution. Do not change Developer
Mode or machine-wide settings just to avoid documenting a prerequisite.

After deliberate local dependency changes, update only the Service lock, validate
offline consistency and install the needed local package/extra so the console entry
exists. Write the exact successful clean-install command in the handoff; the baseline
command above is not a promise that new adapter dependencies already exist.

Before any authorized operator launch, inspect listener ownership with
`Get-NetTCPConnection -State Listen -LocalPort 7312 -ErrorAction SilentlyContinue`.
Do not kill a process on that port. The future ready launch command should be
`.venv/Scripts/local-service-agent-five-tools-http.exe --app-root . --port 7312`
after its implementation/install; it is **proposed, not currently implemented**.
Phase 2 tests use owned ephemeral ports; no persistent launch is needed for PASS.

Use a Phase 2 command recorder adapted to append to `Documents/Phase2_results.md`.
Do not reuse the Phase 1 recorder unchanged: it hardcodes the Phase 1 log destination.
Save exact argv, absolute cwd, UTC start, env variable names/flags without values,
exit, counts (pass/fail/error/skip), wall duration, stdout/stderr, JUnit, safe fixture/
SDK/native evidence and remaining limitations. Preserve failed/interrupted/superseded
attempts. A recorder process exiting zero is not proof its child test exited zero.
Do not overwrite previous evidence names or erase partially created files.

Run root `git diff --check`, final status, diff/stat and cached/stat. Independently
scan new/untracked authored files; tracked-only diff misses this untracked package.
Compare protected hashes and verify no unrelated/private/history/input changes.
Do not print raw provider exceptions, keys, headers, prompts containing private data
or secret hashes. Known-configured-secret checks are bounded, not a general detector.

## 9. Continuous results and predecessor change rules

`Documents/Phase2_results.md` must be created/read before implementation and appended
**immediately after every coherent edit batch**, including all changed code/tests/
fixtures/dependencies/locks/examples/docs, reasons, requirement IDs and validation
performed/pending. Log repairs, reverts, failed attempts and resumed work too.
Append actual commands/results when they settle; do not reconstruct all history at
the end. Entries need timestamps/timezone and builder identity. Log appends do not
need recursively logging themselves. Correct mistaken claims by appending corrections.

Changes to predecessor Phase 1 artifacts also require an entry in the existing
`phase1_result.md`. Do not rewrite predecessor history or silently move its canonical
results. Keep the original manifest/evidence as a predecessor snapshot; maintain
new actual current hashes in the Phase 2 manifest and explain any predecessor drift.
A later package/lock/core behavior change needs documented affected/full revalidation,
not a claim that old hashes/tests cover new bytes. Never replay consumed live packs.

## 10. Final acceptance gate and required deliverables

PASS requires every mandatory P2 group to have actual supporting evidence, full
Service/legacy gates after last relevant source changes, no undispositioned required
skip/failure, bounded native loopback/cleanup proof, valid shared metadata/results,
protected work/privacy preserved and a complete audited next-builder packet.
Fresh real-provider calls are not a Phase 2 prerequisite or authorized by this file.

Use actual gate values in results and manifest: `PASS`, `BLOCKED_PREDECESSOR`,
`BLOCKED_TESTS`, `BLOCKED_CONFIGURATION`, `BLOCKED_CONTRACT` or
`PASS_WITH_EXCEPTIONS_REQUESTED`. The last is not permission to advance. A required
skip/unavailable command is not a pass. Record exact blocker, evidence and next safe
action; complete all independent work. If blocked, deliver the same handoff artifacts
with Phase 3 ineligible. Do not implement Phase 3 to work around a Phase 2 failure.

Deliver:

1. Thin Service shared-v2 binding/CLI, meaningful tests and needed local deps/docs.
2. `Documents/Phase2_results.md`, chronological log, complete P2-01–22 matrix,
   final gate/checklist, exact commands/counts/durations/evidence and changed paths.
3. New evidence directory with safe logs/JUnit/source freeze, real-SDK/mock-HTTP
   proof for all five tools, native loopback/filesystem/lifecycle and preservation.
4. `Documents/LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json`, containing
   schema_version/project/slice/as_of/root/branch/head/gate/next eligibility,
   results_path=`Documents/Phase2_results.md`, predecessor manifest/hash/evidence,
   next_handoff_path=`Documents/phase3.md`, next_start_prompt_path,
   actual implementation and spec/lock hashes (no secrets), interfaces/metadata/
   schemas/limits, toolchain/deps, check argv/cwd/exit/counts/durations/log/JUnit,
   live allowance ledger (Phase 1 exhausted; Phase 2 normally zero), protected review,
   owned active work, blockers and exact next actions. Null if genuinely unavailable.
5. `Documents/phase3.md` and `Documents/PHASE3_START_PROMPT.md`, even if blocked.
6. Final concise response with gate, exact test/native/SDK outcomes, failures/skips,
   remaining prerequisites and clickable results/phase3 links. Leave uncommitted.

## 11. Mandatory contents of phase3.md for the next new builder

Follow the handover standard's A–I structure. The third builder gets no chat history.
At the top state completed slice, as-of timezone, actual Phase 2 gate, evidence,
mandatory outstanding items, Phase 3 eligibility and first safe read/command.
Include all of the following actual facts, not unverified original proposals:

- Overall goal, distinct phase/protocol namespaces, existing agents vs automated
  fixtures, deferred Attack Critic and later independent Judge.
- Reading order with exact paths; canonical Phase 1/2 logs and both manifests.
- Actual checkout/uncommitted starting work, changed-file inventory, current source/
  lock/schema hashes, protected/private/history preservation and concurrent edits.
- Exact installed entry point/start command, root/port/ownership check, Python/
  dependencies/extra install commands, token/provider variable names (no values).
- Implemented app/settings/metadata/runner/factory/conversion signatures and typed
  schemas; same-snapshot readiness; genuine callback and read/create mapping.
- Metadata identity/current protocol/limits/coverage, bounded representative success,
  missing/error/no-tool/created/partial-final/cleanup examples with saved evidence.
- Exact resource URI/digest/canonicalization rules; startup/instance/idempotence/
  polling/retention/no-replay facts; sync cancellation and cleanup ownership limits.
- Full P2 matrix, source snapshot tied to final full tests; raw SDK/native evidence,
  failed attempts/skips and their actual resolution. Do not label mock proof live.
- Call/receipt/report/process ownership ledger; no remaining Phase 1 allowance;
  Phase 2 provider-call count and any new human authorizations, if any, accurately.
- Ready/unready/blocked configuration facts without exposing credentials; a listener
  being absent until deliberate Phase 3 startup is not an adapter test failure.
- Actual unapproved policy proposal and later binding requirements. Metadata cannot
  approve destination, profile or user intent; no fake reviewed=true/digest/revision.

Define **Phase 3 only** as separately authorized controlled Service startup and
SecMate onboarding: verify adapter conformance/source gate, verify port/ownership,
privately configure distinct token and approved destination via the operator's
existing flow, register/check current metadata and obtain explicit human policy
review/bind current metadata/revision. Produce onboarding/readiness/no-submission
evidence and a further handoff. This is the next proposed scope, not work assigned
to the Phase 2 builder or an automatic production action.

The Phase 3 prompt must block when Phase 2 is not PASS or hashes drift, and identify
the exact predecessor work without silently authorizing its resumption. It must
require a separately assigned Phase 3 results file under Documents and maintain
predecessor logs for predecessor changes. Do not freeze a current instance/digest
as an everlasting profile binding; a restart invalidates checked bindings.

Actual assessments/attack execution/independent Judge/report pipeline acceptance,
offboarding and development-launcher changes remain later explicitly assigned
slices. No fresh model budget, destination approval, token disclosure, policy review
or assessment submission is granted by writing any handoff/start prompt.

## 12. Stopping rule

Complete Phase 2 implementation and its actual verification/handoff, or deliver a
precise blocked packet after independent work. Stop there. Do not launch Phase 3,
run a real assessment, call a Judge or spend a new live provider allowance.
