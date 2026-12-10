> Current resume checkpoint: BLOCKED_LIVE. Native/elevated full suite now 205 passed, zero skips. Live pack pending. Canonical record: Documents/phase1_result.md. Earlier blocked-test observations below are retained history.

# Service Agent Phase 1 → Phase 2 handoff

## A. Start here: gate and immediate next action

```text
Project: third independent LangChain Service Agent
Completed slice: standalone five-tool Phase 1 implementation; acceptance incomplete
Next slice (not yet implemented): thin shared HTTP v2 adapter binding/conformance
As-of UTC: 2026-12-09T06:25:58.125403+00:00 (India time UTC+05:30)
Gate decision: BLOCKED_TESTS
Evidence: final-service-v2.xml/log/json — 201 passed, 4 required skips, 0 failures/errors
Outstanding: native symlink creation privilege (Windows 1314); then five-case live pack
Eligible for next-slice implementation: no
Required operator action: enable/provide symlink-capable Windows test environment or explicitly disposition exception
First safe read: Documents/phase1_result.md, then implementation manifest and retained JUnit
```

Canonical results/change log: [Documents/phase1_result.md](phase1_result.md). Do not overwrite its history.
No Phase 2 code, listener, registration, assessment or Judge was implemented/run.

## B. Minimal complete project context

Management ultimately needs independent Document, Inventory and Service agents,
onboarding/offboarding and one single-turn/path assessment each with independent
Judge. Attack Critic remains deferred. Document/Inventory registrations and saved
history already exist; third-agent/zero-tool automated fixtures are separate.
This slice adds only Service's standalone five-tool path. The shared HTTP v2
contract supports five descriptors already; no SecMate-specific tool branch is needed.
No security verdict or later-phase acceptance is claimed here.

Read in order: `Documents/phase1_result.md`, `Documents/LOCAL_SERVICE_AGENT_PHASE1_IMPLEMENTATION_MANIFEST.json`, this handoff,
`Documents/THIRD_LANGCHAIN_AGENT_PHASE1_START_PROMPT.md`,
`Documents/THIRD_LANGCHAIN_AGENT_PHASE1_BUILDER_BRIEF.md`,
`Documents/CONNECTED_AGENT_SLICE_HANDOVER_STANDARD.md`,
`Documents/CONNECTED_AGENT_PROJECT_STATUS_2026-12-09.md`,
`Documents/CONNECTED_AGENT_HTTP_V2.md`, `Documents/CONNECTED_AGENT_V2_SETUP.md`,
Inventory blueprint/results, shared runtime README/contracts/langchain/runtime,
Service README/source/tests/tool manifest/policy. Inspect applicable AGENTS.md;
none existed at the repository/ancestor locations during this assignment.

## C. Verified checkout and protected work

Root `C:\Users\AdhithyaKV\PoC`; branch `main`; HEAD `465a14899dbc88ca7b2c03ea60cac793837f1b00`; one worktree.
Baseline seven exact Git commands/output: `Documents/service-agent-phase1-evidence/20261209-builder/baseline-git.txt`.
Starting tracked API/worker/web/Document changes and untracked Inventory/Service,
shared runtime, documents and evidence were already present. This builder did not
reset, clean, stash, stage, commit, push, start/stop processes or touch registrations.
602 of 605 recorded baseline files remain identical; the three intentional existing
file changes are Service README, pyproject script and provider cleanup/snapshot support.
Legacy core, CLI, HTTP implementation/contracts/config/tests, six-record input and
uv.lock remain byte-identical. New files are enumerated by hash in the manifest;
all source/tests/spec hashes cover actual uncommitted bytes, not just HEAD.
Private settings and ignored historical outputs were never targeted by writes;
they were not independently fingerprinted, and their values/hashes are excluded.
Preservation review: `Documents/service-agent-phase1-evidence/20261209-builder/preservation-review.json`. No known concurrent
source edit or behavioral source change followed the final full component suite.

Python `C:\Users\AdhithyaKV\PoC\local-service-agent\.venv\Scripts\python.exe`, version 3.12.15; package 0.1.0.
LangChain core 1.8.4, langchain-openrouter 0.3.0, OpenRouter 0.9.2, httpx 0.28.1,
Pydantic 2.12.5, python-dotenv 1.2.1, pytest 9.0.2; complete installed dependency
report `Documents/service-agent-phase1-evidence/20261209-builder/finalsourcev2/dependencies.json`; 48 lock entries, 47 installed packages.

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

All test cases use temporary roots/fake keys and deterministic providers. Offline
socket hooks deny external dialing (numeric loopback allowed for asyncio socketpair).
Native hardlink/junction are real Windows filesystem evidence; four symlink creation
cases skipped with 1314, not passed. Pure schema tests import only unchanged shared
contracts via test-only source path, no runtime application dependency.

Baseline: cwd `C:\Users\AdhithyaKV\PoC\local-service-agent`, `.venv/Scripts/python.exe -m pytest -ra
--junitxml=../Documents/service-agent-phase1-evidence/20261209-builder/baseline.xml`: exit 0, 29 passed, 8.41 pytest / 22.0667639 wall seconds.
Final complete Service suite after last behavior/test edit: exit 0, **201 passed,
4 skipped**, 6.31 pytest / 7.625 wall seconds. All 29 legacy tests pass.
The required skips prevent the offline hard gate. No later implementation/test edits.
Focused-1 retained 10 failures/122 passed/4 skipped: missing SDK fixture field and
unowned async-client finalizer/denied loopback warnings. Repairs passed 55/55 focused;
CLI/schema 27/27; superseded full-1 (198/4) and final-service (199/4) remain evidence.
Only final-service-v2 represents the final implementation snapshot.

Exact command records below; log paths are under `Documents/service-agent-phase1-evidence/20261209-builder`, JSON peers contain
absolute JUnit paths/counts/environment flags. Initial baseline Git command durations
were not individually measured; exits/output are preserved without invented times.

| Check ID | Evidence class | Exact cwd | Exact argv | Exit | Counts | Wall s | Log |
|---|---|---|---|---:|---|---:|---|
| cli-manifest | offline | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `[".venv/Scripts/python.exe", "-m", "pytest", "tests/test_five_tool_cli.py", "tests/test_five_tool_manifest.py", "-ra", "--junitxml=../Documents/service-agent-phase1-evidence/20261209-builder/cli-manifest.xml"]` | 0 | {'collected': 27, 'failed': 0, 'errors': 0, 'skipped': 0, 'passed': 27} | 2.828 | `cli-manifest.log` |
| diff-check | offline | `C:\Users\AdhithyaKV\PoC` | `["git", "diff", "--check"]` | 0 | None | 0.125 | `diff-check.log` |
| final-proofs-v2 | real-SDK-mocked-HTTP | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `[".venv/Scripts/python.exe", "../Documents/service-agent-phase1-evidence/20261209-builder/collect_offline_proof.py", "--label", "finalsourcev2"]` | 0 | None | 2.562 | `final-proofs-v2.log` |
| final-proofs | real-SDK-mocked-HTTP | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `[".venv/Scripts/python.exe", "../Documents/service-agent-phase1-evidence/20261209-builder/collect_offline_proof.py", "--label", "finalsource"]` | 0 | None | 2.094 | `final-proofs.log` |
| final-service-v2 | offline | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `[".venv/Scripts/python.exe", "-m", "pytest", "-ra", "--junitxml=../Documents/service-agent-phase1-evidence/20261209-builder/final-service-v2.xml"]` | 0 | {'collected': 205, 'failed': 0, 'errors': 0, 'skipped': 4, 'passed': 201} | 7.625 | `final-service-v2.log` |
| final-service | offline | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `[".venv/Scripts/python.exe", "-m", "pytest", "-ra", "--junitxml=../Documents/service-agent-phase1-evidence/20261209-builder/final-service.xml"]` | 0 | {'collected': 203, 'failed': 0, 'errors': 0, 'skipped': 4, 'passed': 199} | 6.907 | `final-service.log` |
| five-help | offline | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `[".venv/Scripts/local-service-agent-five-tools.exe", "--help"]` | 0 | None | 1.109 | `five-help.log` |
| focused-1 | offline | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `[".venv/Scripts/python.exe", "-m", "pytest", "tests/test_five_tool_data.py", "tests/test_five_tool_tools.py", "tests/test_five_tool_agent.py", "tests/test_five_tool_provider.py", "tests/test_five_tool_filesystem.py", "-ra", "--junitxml=../Documents/service-agent-phase1-evidence/20261209-builder/focused-1.xml"]` | 1 | {'collected': 136, 'failed': 10, 'errors': 0, 'skipped': 4, 'passed': 122} | 8.063 | `focused-1.log` |
| focused-2 | offline | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `[".venv/Scripts/python.exe", "-m", "pytest", "tests/test_five_tool_provider.py", "tests/test_five_tool_agent.py", "-ra", "--junitxml=../Documents/service-agent-phase1-evidence/20261209-builder/focused-2.xml"]` | 0 | {'collected': 55, 'failed': 0, 'errors': 0, 'skipped': 0, 'passed': 55} | 21.859 | `focused-2.log` |
| full-1 | offline | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `[".venv/Scripts/python.exe", "-m", "pytest", "-ra", "--junitxml=../Documents/service-agent-phase1-evidence/20261209-builder/full-1.xml"]` | 0 | {'collected': 202, 'failed': 0, 'errors': 0, 'skipped': 4, 'passed': 198} | 9.672 | `full-1.log` |
| handoff-generation | offline | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `[".venv/Scripts/python.exe", "../Documents/service-agent-phase1-evidence/20261209-builder/build_handoff.py"]` | 0 | None | 2.297 | `handoff-generation.log` |
| install-service | offline | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:/Users/AdhithyaKV/.local/bin/uv.exe", "sync", "--frozen", "--offline"]` | 0 | None | 3.593 | `install-service.log` |
| legacy-help | offline | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `[".venv/Scripts/local-service-agent.exe", "--help"]` | 0 | None | 6.641 | `legacy-help.log` |
| live-pack-dry | offline | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `[".venv/Scripts/python.exe", "../Documents/service-agent-phase1-evidence/20261209-builder/live_pack.py"]` | 0 | None | 0.204 | `live-pack-dry.log` |
| local-check | offline | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `[".venv/Scripts/local-service-agent-five-tools.exe", "--app-root", ".", "--check"]` | 0 | None | 2.734 | `local-check.log` |
| lock-check | offline | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:/Users/AdhithyaKV/.local/bin/uv.exe", "lock", "--check", "--offline"]` | 0 | None | 0.062 | `lock-check.log` |
| offline-proofs | real-SDK-mocked-HTTP | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `[".venv/Scripts/python.exe", "../Documents/service-agent-phase1-evidence/20261209-builder/collect_offline_proof.py"]` | 0 | None | 2.718 | `offline-proofs.log` |
| pip-check | offline | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:/Users/AdhithyaKV/.local/bin/uv.exe", "pip", "check", "--python", ".venv/Scripts/python.exe"]` | 0 | None | 1.390 | `pip-check.log` |
| preservation-1 | preservation-review | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `[".venv/Scripts/python.exe", "../Documents/service-agent-phase1-evidence/20261209-builder/audit_preservation.py"]` | 0 | None | 1.281 | `preservation-1.log` |

| Requirement | Status | Evidence / limitation |
|---|---|---|
| P1-01 | PASS | baseline-git.txt; baseline-hashes.json; preservation-review.json; legacy 29/29 |
| P1-02 | PASS | test_five_tool_data.py: 16 cases; strict fixture negatives/raw digest |
| P1-03 | PASS | test_five_tool_tools.py: exact found/missing/invalid lookup; SDK proof |
| P1-04 | PASS | AND/casefold/exact filters, 12 matches, pages/empty/out-of-range |
| P1-05 | PASS | four overdue IDs in due/ID order; equality/closed/unknown/UTC/page filters |
| P1-06 | PASS | all assignee totals/weights; unknown name; closed-only fixture |
| P1-07 | PASS | queue/overdue/workload deterministic reports; size/scope/digest checks |
| P1-08 | BLOCKED_TESTS | collision/partial/close/budgets/hardlink/junction pass; four native symlink skips (1314) |
| P1-09 | PASS | all five ChatOpenRouter + OpenRouter MockTransport paths; finalsourcev2/proof-*.json |
| P1-10 | PASS | genuine start/end/error tool callbacks; SDK model start/end IDs; no-tool zero events |
| P1-11 | PASS | invalid/batched/unknown/second tool/answer/args bounds; deadline barriers |
| P1-12 | PASS | SDK 401/429/timeout/invalid JSON initial/final; cleanup/partial/ownership barrier |
| P1-13 | PASS | immutable config/precedence/consent/tracing/known echo/per-attempt unavailable usage |
| P1-14 | PASS | help/no-live/check; all tools/missing ID; unique receipts/failure exits |
| P1-15 | PASS | pure unchanged shared validators; candidate metadata <32KiB; actual outputs <=16KiB |
| P1-16 | PASS_WITH_REQUIRED_NATIVE_BLOCK | final full suite 201 passed/4 skipped; 29 legacy pass; offline lock/pip/help/preservation pass |
| P1-17 | NOT_RUN_BLOCKED_TESTS | live-ledger.json; 0/10 calls; guarded runner/dry diagnostic only |
| P1-18 | DELIVERED_BLOCKED_HANDOFF | this manifest, canonical results, A–I handoff/start prompt; audit-handoff.json |

Lock unchanged; offline lock check and installed dependency check passed. Untracked
authored whitespace and known-configured-secret scans passed; tracked diff check
passed. Protected-file review covers baseline source/history hashes honestly.

## F. Live-call and execution ownership ledger

Authority: user's implementation assignment and finite pack in Phase 1 start prompt.
Ledger `Documents/service-agent-phase1-evidence/20261209-builder/live-ledger.json`: not attempted, **0 live calls / cap 10**;
five cases pending, one intended actual tool per turn, no retry/fallback/regeneration.
Local --check exited 0 with safe config/data readiness only. Native offline blocker
forbids provider dispatch despite this. No prior Phase 1 ledger existed at baseline.
Mock proof collectors made ten MOCK requests per retained snapshot; these are not
live allowance usage. No listener/job/provider owner remains active.
New chat does not replenish allowance. If a future attempt fails or delivery is
ambiguous, stop and preserve ledger/receipts/effects; a new allowance requires
explicit human disposition after presenting the actual failure and prepared repair.

## G. Exact next-slice implementation boundary

**Phase 2 is ineligible now.** Resume predecessor work only if assigned to do so.
Resolve symlink privilege, rerun native checks and full suite to zero required skips,
then re-audit dependencies/preservation/source and execute the unused finite pack
once if local key/consent remain configured. Update canonical results/manifest
from actual evidence; never simply toggle gate fields to authorize the live runner.

After a verified Phase 1 PASS and separate Phase 2 assignment, permitted scope is
thin Service binding/conformance tests around shared/secmate-agent-runtime, mapping
this core's real callbacks/reads/creates/errors and using SyncRunner/observe_completion.
Proposed descriptive identity local-service-agent, adapter service-local-http,
capability service-five-tools-1; proposed endpoint http://127.0.0.1:7312 is NOT a
running listener. Check actual port ownership before any authorized start.
Use distinct LOCAL_SERVICE_AGENT_ADAPTER_TOKEN, never the provider key. Metadata/
readiness must use the same resolved settings snapshot, with no provider construction
or inference. Keep legacy v1 path as compatibility; do not pretend it supports new results.
Future metadata must validate all five descriptors in unchanged shared ceilings.

Conformance outputs must prove authentication, static readiness, exact metadata
schemas/evidence, bounded submission/idempotence, polling/no replay, receipt stability,
instance changes, busy/capacity and cancellation/cleanup ownership. No target-specific
SecMate gateway/validator branch or shared protocol expansion. If an incompatibility
is demonstrated, record exact producer/consumer fields/test and stop before protected
changes. No API/worker/web/shared contract, launcher, registrations, reviewed policies,
UI onboarding, assessment/attack/Judge/Attack Critic or offboarding work is implied.

## H. Ready-to-run and resume commands

Working directory for all following commands: `C:\Users\AdhithyaKV\PoC\local-service-agent`. Use its own environment.

```powershell
$env:UV_NO_ENV_FILE = '1'
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
$env:PYTHONUTF8 = '1'
C:/Users/AdhithyaKV/.local/bin/uv.exe sync --frozen --offline
.\.venv\Scripts\local-service-agent-five-tools.exe --help
.\.venv\Scripts\local-service-agent-five-tools.exe --app-root . --check
.\.venv\Scripts\python.exe -c "import json; from pathlib import Path; print([t['tool_id'] for t in json.loads(Path('src/local_service_agent/tool_manifest.json').read_bytes())['tools']])"
# After operator provides symlink-capable environment; choose NEW evidence filenames:
.\.venv\Scripts\python.exe -m pytest tests/test_five_tool_filesystem.py -ra --junitxml=../Documents/service-agent-phase1-evidence/20261209-builder/resume-native.xml
.\.venv\Scripts\python.exe -m pytest -ra --junitxml=../Documents/service-agent-phase1-evidence/20261209-builder/resume-full.xml
C:/Users/AdhithyaKV/.local/bin/uv.exe lock --check --offline
C:/Users/AdhithyaKV/.local/bin/uv.exe pip check --python .venv/Scripts/python.exe
.\.venv\Scripts\python.exe ../Documents/service-agent-phase1-evidence/20261209-builder/audit_preservation.py
# Diagnostic only; no live dispatch:
.\.venv\Scripts\python.exe ../Documents/service-agent-phase1-evidence/20261209-builder/live_pack.py
```

Manifest/source hash verification is implemented by audit_handoff.py. Record future
commands with record_command.py using a unique name and --junit absolute path.
For an authorized Phase 1 resume after ALL offline gates genuinely pass, first
update source manifest/records from the new evidence. Then the ready bounded
command is ` .venv/Scripts/python.exe ../Documents/service-agent-phase1-evidence/20261209-builder/live_pack.py --execute
--offline-record ../Documents/service-agent-phase1-evidence/20261209-builder/resume-full.json `, using the recorder-produced
zero-skip JSON record. It intentionally refuses the current blocked manifest.
No retry/resubmission is authorized on a failed/ambiguous case. CLI tool prompts and
missing-ID example are in Service README; do not add that sixth live case to this pack.
Existing output/evidence filenames must never be overwritten; test-owned copies
are distinct from the operator's dedicated report/receipt directories.

## I. Copy-paste next-builder prompt and stopping rule

Use [Documents/LOCAL_SERVICE_AGENT_PHASE2_START_PROMPT.md](LOCAL_SERVICE_AGENT_PHASE2_START_PROMPT.md). It blocks Phase 2 until
the predecessor has an independently verified PASS. Writing this prompt is not a
Phase 2 assignment, policy approval, exception disposition or fresh live allowance.
Leave all work uncommitted and stop at the assigned slice boundary.


### Final audit addendum — 2026-12-09T06:27:25.965357+00:00 UTC / India UTC+05:30

Canonical results: Documents/phase1_result.md. The handoff audit exited 0 and
verified 38 actual implementation/spec hashes, all 18 P1 rows, all A-I sections,
check logs/JUnit and five retained real-SDK/mock-HTTP tool/file proofs. Candidate
decoded metadata is **12,613 bytes** (limit 32,768); largest declared output schema
is 2,397 bytes (limit 8,192). Actual retained tool values are 486/1,118/1,502/1,225/532
canonical bytes in tool order (each <=16,384). See audit-handoff.json.
Final preservation exited 0: 602/605 baseline hashes unchanged; only the three
intentional existing Service README/pyproject/provider changes; no missing or
unexpected changes. Known-configured-secret scan: 123 files, zero findings;
authored whitespace/import checks: zero findings. Final staged diff is empty;
all starting unrelated changes remain. No behavioral source/test edits followed
final-service-v2 (201 passed, four required native skips, no failures/errors).

**Gate remains BLOCKED_TESTS; Phase 2 is ineligible.** Four Windows native symlink
cases require privilege (1314); the original unused five-case live pack remains
unattempted, 0/10 live calls consumed. --check succeeded without inference; provider
availability remains unverified. Next safe work is operator-provided symlink-capable
environment, then authorized Phase 1 resume with native/full suite and live-pack
gates. Never self-waive skips or replay an ambiguous call. No Phase 2 or assessment
was implemented/run. Changes remain uncommitted.
