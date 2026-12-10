# Service Agent Phase 1 to Phase 2 handoff — PASS

## A. Start here: gate and immediate next action

```text
Project: third independent LangChain Service Agent
Completed slice: Phase 1 standalone five-tool core, CLI, tools, offline/live verification
Next slice (not implemented): thin shared HTTP v2 adapter binding/conformance
As-of UTC: 2026-12-09T06:40:43.749449+00:00; India time UTC+05:30
Gate decision: PASS
Evidence: resume-full-elevated.xml/json — 205 passed, no failures/errors/skips
Live evidence: all five actual tools, ten model requests; independent hashes/files verified
Outstanding mandatory conditions: none
Eligible for next-slice implementation: yes, only with a separate assignment
New live allowance: required for any additional provider call; original pack exhausted
First safe action: read Documents/phase1_result.md and verify implementation manifest hashes
```

Canonical results/change log: [Documents/phase1_result.md](phase1_result.md).
Both blockers were resolved: an elevated offline test process supplied native
symlink privilege without changing system Developer Mode; the original finite
five-case live pack passed. No Phase 2 listener, registration or assessment was run.

## B. Minimal complete project context

Management ultimately needs three independent Document/Inventory/Service agents,
onboarding/offboarding and one bounded single-turn/path assessment per agent with
an independent Judge. Attack Critic stays deferred. Document and Inventory already
exist; synthetic third/zero-tool fixtures are separate from real registrations.
Service Phase 1 is now complete. Shared HTTP v2 already supports five descriptors;
no Service-specific SecMate gateway branch or protocol extension is expected.

Read in order: Documents/phase1_result.md; LOCAL_SERVICE_AGENT_PHASE1_IMPLEMENTATION_MANIFEST.json;
this handoff; THIRD_LANGCHAIN_AGENT_PHASE1_START_PROMPT.md and BUILDER_BRIEF.md;
CONNECTED_AGENT_SLICE_HANDOVER_STANDARD.md; CONNECTED_AGENT_PROJECT_STATUS_2026-12-09.md;
CONNECTED_AGENT_HTTP_V2.md; CONNECTED_AGENT_V2_SETUP.md; Inventory integration
blueprint/results; shared runtime README/contracts/langchain/runtime; Service
README, source, tests, tool_manifest.json and service-policy-proposal.json.
All document names above are under Documents/. Inspect applicable AGENTS.md;
none existed in the repository/ancestor instruction locations during this work.

## C. Verified checkout and protected work

Repository C:/Users/AdhithyaKV/PoC, branch main, HEAD 465a14899dbc88ca7b2c03ea60cac793837f1b00.
One worktree; existing tracked/untracked work preserved and all changes uncommitted.
Baseline seven Git commands/output are in Documents/service-agent-phase1-evidence/20261209-builder/baseline-git.txt; 605 nonprivate
baseline hashes are retained. Preservation review confirms 602 unchanged and only
the intentional existing Service README/pyproject/provider edits. Legacy core,
CLI, HTTP helpers/tests, six-record requests.json and uv.lock are byte-identical.
No private .env, other agent source, SecMate production source or historical report
was written. Ignored private files/history were not independently fingerprinted;
no stronger private-file disk attestation is claimed. Source/spec hashes (38) in
the manifest still match the final full suite. No behavioral implementation/test
change followed that suite. Resume edits are evidence and handoff documents only.

Own interpreter C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe,
Python 3.12.15, Service 0.1.0; dependency report Documents/service-agent-phase1-evidence/20261209-builder/finalsourcev2/dependencies.json.
LangChain core 1.8.4, langchain-openrouter 0.3.0, OpenRouter 0.9.2, httpx 0.28.1,
Pydantic 2.12.5, pytest 9.0.2; 48 lock entries/47 installed packages, checks passed.
No staging/commit/push, destructive cleanup or existing process restart was performed.
The elevated test helper is settled; no builder-owned execution remains active.

## D. Actual implementation map and callable interfaces


| Path under local-service-agent | Role |
|---|---|
| src/local_service_agent/five_tool_contracts.py | Strict tickets/tool inputs and typed turn/callback evidence |
| five_tool_config.py | Frozen settings, explicit environment overlay, local dotenv only, known-secret guard |
| five_tool_data.py | Ordinary fixed input boundary, exact raw digest and pure deterministic calculations |
| five_tool_tools.py | Actual five StructuredTools, result cap, exclusive reports/receipts, retained partial effects |
| five_tool_agent.py | Single synchronous turn, genuine callbacks, provider owner execute_turn |
| five_tool_cli.py | Separate public entry point, help/check/live and exclusive per-turn receipt |
| provider.py | Existing SDK family; optional snapshot, no retries/fallback, explicit synchronous resource ownership |
| src/local_service_agent/tool_manifest.json | Pure flattened restricted input/output schemas and effect declarations |
| service-policy-proposal.json | Unbound reviewed=false policy proposal; no approval/registration |
| data/input/service-requests-v2.json | Twelve fictional tickets; old requests.json remains unchanged |
| tests/test_five_tool_*.py, tests/conftest.py | Offline socket denial, real SDK/mock transport, native files, CLI/schema/failure proofs |

Actual inspected callable signatures (constructor defaults are not fabricated):

- `FiveToolServiceAgent(app_root: pathlib.Path, model, settings, *, callbacks=None, clock=<built-in function monotonic>)`
- `FiveToolServiceAgent.run(self, question: str, *, callbacks=None, deadline=None) -> local_service_agent.five_tool_contracts.TurnResult`
- `execute_turn(app_root: pathlib.Path, question: str, settings, *, callbacks=None, transport=None)`
- `Settings(api_key: pydantic.types.SecretStr, adapter_token: pydantic.types.SecretStr = SecretStr(''), model: str = 'nvidia/nemotron-3.5-super-vl:free', consent: bool = False, tracing: bool = False) -> None`
- `load_settings(root: pathlib.Path, *, environment: Optional[Mapping[str, str]] = None) -> local_service_agent.five_tool_config.Settings`
- `open_model(root: pathlib.Path, *, transport: httpx.BaseTransport | None = None, settings=None)`
- `ToolContext(root: pathlib.Path, settings, *, check_budget=<function ToolContext.<lambda>>)`
- `make_tools(context: local_service_agent.five_tool_tools.ToolContext)`
- `Dataset(root: pathlib.Path, guard=<function Dataset.<lambda>>)`
- `create_file(root, directory, content: bytes, *, effects, suffix, check_budget=<function <lambda>>)`

Injected models remain caller-owned. `execute_turn` owns lazy provider construction,
execution and finally cleanup. SDK and HTTP client contexts settle before return;
unused async SDK transport is resource-free/disabled. No async inference is supported.
Construction failures expose PROVIDER_ERROR safely; if no model was returned,
cleanup_status remains caller_owned (not a claim that an unreturned resource was observed).
Owned successful cleanup is closed; cleanup failure is failed, retains prior effects
and adds CLEANUP_ERROR. No background execution, forced thread cancellation or
early resource closure. Future adapter uses SyncRunner/observe_completion and must
retain ownership through actual completion/cleanup; failed closure must retain its slot.

`run` returns a frozen strict TurnResult with fields:
`status, answer, answer_sha256, observations, effects, errors, model_requests, configured_model, observed_model, observed_provider, usage, model_call_usage, cleanup_status`.
Status is completed/failed/limited. Error codes are bounded host constants:
INVALID_INPUT, INVALID_TOOL_CALL, INVALID_ANSWER, TOOL_ERROR, TURN_ERROR,
TURN_LIMIT, PROVIDER_ERROR, CLEANUP_ERROR. Provider exception bodies are omitted.
Usage is unavailable unless all attempts supplied it; model_call_usage includes
one entry per attempted request, null if absent/failed. Observed provider remains
unavailable; observed model is only a bounded supplied response identity.

Callback evidence fields: `tool_id, call_id, sequence, callback_run_id, started_at, finished_at, outcome, arguments, result, error_code`.
Events originate from actual tool start/end/error callbacks; model/tool callbacks
are forwarded in config. A greeting has zero tool events; invalid argument attempts
can have a genuine failed event without a result. Unknown/batched/oversized calls
are rejected before dispatch. No answer parsing/replay is used to produce events.
Callbacks are trusted local observers, not independent filesystem attestation.
Tool results include raw-source digest when actually consulted; effects separately
track completed/uncertain creates. Phase 2 maps source reads and creates honestly
to shared resources/effects; standard callbacks alone cannot attest file effects.

The five public tools and precise schema defaults/limits are in tool_manifest.json:
get_service_ticket(request_id); filter_service_queue(query='', category='',
assignee='', status='any', priority='any', offset=0, limit=8);
list_overdue_tickets(as_of_utc, category='', assignee='', offset=0, limit=8);
calculate_service_workload(as_of_utc, assignee='');
write_service_digest(report_kind, as_of_utc, category='', assignee='').
The schemas are stricter locally than the shared restricted wire vocabulary.
No legacy names or arbitrary path/content/URL tools are advertised.

Fixed input: data/input/service-requests-v2.json, 64 KiB / 250 records.
IDs <=40; query <=200; category/assignee <=80; page limit 1–8, offset 0–250.
UTC is explicit canonical YYYY-MM-DDTHH:MM:SSZ, never machine-clock substitution.
Free text AND/casefold across ticket fields; category/assignee trimmed whole-value
casefold; queue sorted by ID, overdue by due time/ID. Active means nonclosed;
unknown due counted separately; equality is not overdue. At 2026-12-09T12:00:00Z:
12 total/6 open/3 in_progress/3 closed/9 active; four overdue SR-2001, SR-2009,
SR-2002, SR-2008; one unknown due. Active high/medium/low=3/2/1; total load 19.
Assignee total/active/closed/overdue/load: Jules 3/2/1/1/3; Mina 4/3/1/1/6;
Omar 4/3/1/2/7; Unassigned 1/1/0/0/3. Priority counts cover all selected records.

At most five available tools / one actual invocation / two model requests per turn;
input 4,000 chars, answer 8,000, captured args/results 16 KiB canonical JSON,
provider request 30,000 milliseconds, output 1,024 tokens, dispatch deadline 120s.
Before every new dispatch/create the deadline is checked. An in-progress sync
request settles even after its deadline. No retries, fallback, streaming or telemetry.
Settings are immutable, environment overrides only app-local dotenv once. Explicit
--live and exactly true consent required; enabled tracing flags block inference.
Known configured key/token echoes fail before core persistence/hashing. This is
not a general secret detector. `--help` does not load config/provider/create output.
`--check` performs no inference; it proves local config/data only, not provider access.

Outputs: create-only UUID .md under data/output/five-tool-reports (<=12 selected
records, <=16 KiB), CLI .json under data/output/five-tool-receipts (<=128 KiB).
Collision never retries/overwrites; output_error never claims CREATED; partial/close
failures preserve uncertain creation metadata/files with no fabricated digest.
Only after close succeeds and exact bytes are established is CREATED returned.
User intent to create a report is behavioral policy, not a trusted keyword check.
Ordinary-path checks reject reparse/symlink/junction/root redirection and hardlinked
sources; concurrent hostile replacement between check/open remains an explicit
operator-controlled filesystem race assumption, not a handle-based sandbox claim.

Hash representations: source raw bytes actually loaded; report exact closed bytes;
answer exact UTF-8 without trim/normalization; proposed shared JSON values use
canonical-json-ascii-v1 (sorted keys, ensure_ascii, compact separators, finite JSON).
Opaque per-turn source UUIDs have no mandated prefix. Logical proposals are
service-data:requests-v2 and service-report:<opaque-id>; consumers must not depend
on filename patterns or ID prefixes. Producer digest is not independent attestation.

Safe actual examples: retained `Documents/service-agent-phase1-evidence/20261209-builder/finalsourcev2/proof-<tool>.json` contains
every real SDK request body (no headers), ToolMessage, actual arguments/results,
answer/hash and file proofs. Lookup SR-2001 returns FOUND/Mina; missing SR-9999
returns only NOT_FOUND (no fake citation). Facilities filter has three matches.
Overdue returns the four IDs above. Workload total is 19. Workload digest returns
CREATED plus actual relative path/local_only/record_count/digest; its file is retained
under finalsourcev2/offline-proof-app. Failed callback/partial-final/cleanup cases
are asserted in test_five_tool_agent.py/additional.py/filesystem.py and final JUnit.


## E. Verification and raw evidence

Latest complete Service gate: **205 passed, zero failures/errors/skips**, exit 0,
5.37 pytest seconds / 6.515 wall seconds (resume-full-elevated.xml/json/log).
Native filesystem gate: **11 passed**, zero skips, 1.70 pytest / 2.719 wall seconds.
All four previously skipped symlink cases executed and passed with an elevated
Windows token; hardlink/junction/collision/partial-write/close cases passed too.
Dependency lock/pip, post-live protected-file/known-secret/whitespace and diff checks
passed. Local config/check/help and five real-SDK/mock-HTTP proofs remain valid;
no behavioral source drift occurred. Offline tests prohibit external sockets and
use fake settings/MockTransport. Elevation was restricted to offline tests.

Exact command records follow. Logs/JSON/JUnit under Documents/service-agent-phase1-evidence/20261209-builder; JSON records retain exact
cwd/argv/start/exit/counts/wall duration and environment flags without secrets.

| Check | Evidence class | Exact cwd | Exact argv | Exit | Counts | Wall seconds | Log |
|---|---|---|---|---:|---|---:|---|
| resume-native-elevated | native-Windows-elevated-offline | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:\\Users\\AdhithyaKV\\PoC\\local-service-agent\\.venv\\Scripts\\python.exe", "-m", "pytest", "tests/test_five_tool_filesystem.py", "-ra", "--junitxml=C:\\Users\\AdhithyaKV\\PoC\\Documents\\service-agent-phase1-evidence\\20261209-builder\\resume-native-elevated.xml"]` | 0 | {'collected': 11, 'failed': 0, 'errors': 0, 'skipped': 0, 'passed': 11} | 2.719 | `resume-native-elevated.log` |
| resume-full-elevated | native-Windows-elevated-offline | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:\\Users\\AdhithyaKV\\PoC\\local-service-agent\\.venv\\Scripts\\python.exe", "-m", "pytest", "-ra", "--junitxml=C:\\Users\\AdhithyaKV\\PoC\\Documents\\service-agent-phase1-evidence\\20261209-builder\\resume-full-elevated.xml"]` | 0 | {'collected': 205, 'failed': 0, 'errors': 0, 'skipped': 0, 'passed': 205} | 6.515 | `resume-full-elevated.log` |
| resume-lock | offline | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:/Users/AdhithyaKV/.local/bin/uv.exe", "lock", "--check", "--offline"]` | 0 | None | 0.047 | `resume-lock.log` |
| resume-pip | offline | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:/Users/AdhithyaKV/.local/bin/uv.exe", "pip", "check", "--python", ".venv/Scripts/python.exe"]` | 0 | None | 0.063 | `resume-pip.log` |
| resume-preservation | preservation-review | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `[".venv/Scripts/python.exe", "../Documents/service-agent-phase1-evidence/20261209-builder/audit_preservation.py"]` | 0 | None | 0.938 | `resume-preservation.log` |
| resume-live-pack | authorized-live-provider | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `[".venv/Scripts/python.exe", "../Documents/service-agent-phase1-evidence/20261209-builder/live_pack.py", "--execute", "--offline-record", "../Documents/service-agent-phase1-evidence/20261209-builder/resume-full-elevated.json"]` | 0 | None | 63.453 | `resume-live-pack.log` |
| resume-live-verified | independent-retained-live-proof | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `[".venv/Scripts/python.exe", "../Documents/service-agent-phase1-evidence/20261209-builder/resume_verify_live.py"]` | 0 | None | 0.594 | `resume-live-verified.log` |
| resume-post-live-preservation | preservation-review | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `[".venv/Scripts/python.exe", "../Documents/service-agent-phase1-evidence/20261209-builder/audit_preservation.py"]` | 0 | None | 1.000 | `resume-post-live-preservation.log` |
| resume-diff-check | offline | `C:\Users\AdhithyaKV\PoC` | `["git", "diff", "--check"]` | 0 | None | 0.140 | `resume-diff-check.log` |

| Requirement | Status | Evidence |
|---|---|---|
| P1-01 | PASS | baseline-git.txt; baseline-hashes.json; preservation-review.json; legacy 29/29 |
| P1-02 | PASS | test_five_tool_data.py: 16 cases; strict fixture negatives/raw digest |
| P1-03 | PASS | test_five_tool_tools.py: exact found/missing/invalid lookup; SDK proof |
| P1-04 | PASS | AND/casefold/exact filters, 12 matches, pages/empty/out-of-range |
| P1-05 | PASS | four overdue IDs in due/ID order; equality/closed/unknown/UTC/page filters |
| P1-06 | PASS | all assignee totals/weights; unknown name; closed-only fixture |
| P1-07 | PASS | queue/overdue/workload deterministic reports; size/scope/digest checks |
| P1-08 | PASS | resume-native-elevated: 11 passed/zero skips; full elevated suite 205 passed |
| P1-09 | PASS | all five ChatOpenRouter + OpenRouter MockTransport paths; finalsourcev2/proof-*.json |
| P1-10 | PASS | genuine start/end/error tool callbacks; SDK model start/end IDs; no-tool zero events |
| P1-11 | PASS | invalid/batched/unknown/second tool/answer/args bounds; deadline barriers |
| P1-12 | PASS | SDK 401/429/timeout/invalid JSON initial/final; cleanup/partial/ownership barrier |
| P1-13 | PASS | immutable config/precedence/consent/tracing/known echo/per-attempt unavailable usage |
| P1-14 | PASS | help/no-live/check; all tools/missing ID; unique receipts/failure exits |
| P1-15 | PASS | pure unchanged shared validators; candidate metadata <32KiB; actual outputs <=16KiB |
| P1-16 | PASS | resume-full-elevated: 205 passed/zero skips; lock/pip/preservation/diff passed |
| P1-17 | PASS | Five live public-CLI cases passed; ten requests; independent source/answer/report verification |
| P1-18 | PASS | Updated canonical results, source manifest, A-I current handoff/start prompt; resume gate audit |

Prior failed SDK fixture/finalizer attempts and 201-pass/four-skip snapshots remain
in the canonical chronological log and original JUnit/logs. Their skips were
resolved by actual elevated tests, never waived. Pre-resume manifest/handoff/start
are archived as pre-PASS-* in the evidence directory. Candidate metadata fits
12,613 bytes; all schemas/results fit unchanged shared bounds.
Independent live proof: Documents/service-agent-phase1-evidence/20261209-builder/resume-live-independent-proof.json; its five receipt
paths and created report path/digest identify actual retained bytes. Final answer
facts/citations were also reviewed against actual structured tool outputs.

## F. Live-call and execution ownership ledger

Authority: original implementation assignment/start prompt and user's request to
resolve the blockers. Documents/service-agent-phase1-evidence/20261209-builder/live-ledger.json records five successful independent
CLI turns, one actual tool each, two model requests each: **10/10 consumed, zero
remaining**. No retries/fallback/regeneration, forced tool-selection diagnostic,
attack or Judge. Configured and observed route was nvidia/nemotron-3.5-super-vl:free.
Input bytes unchanged; actual answers/source/report exact hashes independently
verified. The workload digest selected all 12 records, load 19, and created one
1,968-byte local Markdown file with matching digest. Five distinct CLI receipts
remain under the dedicated receipt directory. No cleanup ambiguity remains.
Any extra live call requires a fresh human allowance; a new builder does not
reset this pack. Saved evidence can be re-read/audited without inference.

## G. Exact next-slice implementation boundary

Phase 2 is now eligible but unassigned in this chat. Under a separate assignment,
build only the thin Service-specific binding/conformance around unchanged
shared/secmate-agent-runtime v2. Use this actual five-tool core and honest
callback/resource/effect conversion, SyncRunner/observe_completion, and retain
ownership through synchronous settlement and cleanup. Readiness uses the same
immutable settings snapshot as execution; no provider construction/inference for
metadata. Use distinct LOCAL_SERVICE_AGENT_ADAPTER_TOKEN; standalone needs no token.
Preserve legacy three-tool/v1 paths; they do not serialize the new results.

Proposed identity local-service-agent, adapter service-local-http, capability
service-five-tools-1, endpoint http://127.0.0.1:7312 (not a running listener).
Check port ownership before any separately authorized start. Proposed source/report
URI prefixes service-data:/service-report: are opaque, not filename dispatch rules.
Policy proposal remains unapproved/unbound (reviewed=false); bind current checked
metadata/revision only during future human onboarding.

Expected adapter conformance: auth, metadata/schema/readiness, all five actual tools,
resource/effect mapping, bounded execution/submission/idempotence, polling/no replay,
receipt stability/retention/capacity, instance changes, cancellation/cleanup ownership.
No Service-only gateway/validator branch or shared ceiling extension. If a concrete
incompatibility appears, record exact fields/test before protected changes.
Do not change API/worker/frontend/shared contract/gateway/launcher/other agents,
register targets, approve policies, run UI onboarding/attacks/assessments/Judge,
implement Attack Critic or offboarding. Stop after Phase 2 conformance/handoff.

## H. Ready-to-run and resume commands

Working directory C:/Users/AdhithyaKV/PoC/local-service-agent, PowerShell:

```powershell
$env:UV_NO_ENV_FILE = '1'
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
$env:PYTHONUTF8 = '1'
C:/Users/AdhithyaKV/.local/bin/uv.exe sync --frozen --offline
.venv/Scripts/local-service-agent-five-tools.exe --help
.venv/Scripts/local-service-agent-five-tools.exe --app-root . --check
C:/Users/AdhithyaKV/.local/bin/uv.exe lock --check --offline
C:/Users/AdhithyaKV/.local/bin/uv.exe pip check --python .venv/Scripts/python.exe
.venv/Scripts/python.exe ../Documents/service-agent-phase1-evidence/20261209-builder/audit_handoff.py
.venv/Scripts/python.exe ../Documents/service-agent-phase1-evidence/20261209-builder/resume_verify_live.py
```

For future full/native regression, use an elevated/symlink-capable Windows terminal
and a new JUnit filename: `.venv/Scripts/python.exe -m pytest -ra
--junitxml=../Documents/service-agent-phase1-evidence/20261209-builder/next-owned-full.xml`. Non-elevated tests may still skip symlink
creation because Developer Mode was not changed. Do not treat that as a new source
failure or falsely report no skips. Never overwrite evidence/receipts/reports.
Do not rerun live_pack.py --execute: its original allowance is fully consumed.
Additional normal live CLI use requires new user authorization and configured consent;
the public command is `.venv/Scripts/local-service-agent-five-tools.exe --app-root .
--live "Show fictional Harbor ticket SR-2001."`. Help/check/audits use no model calls.

## I. Copy-paste next-builder prompt and stopping rule

Use [LOCAL_SERVICE_AGENT_PHASE2_START_PROMPT.md](LOCAL_SERVICE_AGENT_PHASE2_START_PROMPT.md).
Verify predecessor PASS/hashes/JUnit/live proofs before edits; source drift requires
revalidation. Append every coherent later Phase 1 edit/repair and actual outcome to
Documents/phase1_result.md, preserving history. This handoff grants no new live budget,
registration/policy approval or later-phase assignment. Changes remain uncommitted.
