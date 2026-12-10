# Harbor Service — actual Phase 2 handoff to a new builder

## A. Start here: gate and immediate next action

Project: independent five-tool Local Service Agent (Harbor).
Completed work: thin shared-v2 adapter, separate CLI, deterministic conformance and blocked verification packet.
As of: 2026-12-09T08:51:15.045537+00:00 UTC / Asia/Calcutta (UTC+05:30), December 9, 2026.
**Gate: BLOCKED_TESTS. Phase 3 eligible: NO.**

Latest complete Service suite: **291 passed, 4 skipped, zero failures/errors**, exit 0,
37.06 pytest / 39.125 wall seconds. This includes all 90 new adapter
tests and all 29 legacy tests. Native filesystem: **7 passed, 4 skipped**, exit 0,
2.38 pytest / 3.953 wall seconds. Required skipped symlink checks
are not passed. Current Windows token lacks SeCreateSymbolicLinkPrivilege
(`final-token-privileges.log`); no Developer Mode/UAC/machine setting was changed.

First safe action: read this file, [Phase2_results.md](Phase2_results.md),
[actual manifest](LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json), and
[source-freeze-2.json](service-agent-phase2-evidence/build/source-freeze-2.json).
Verify source hashes and retained JUnit before any dependent work. A Phase 3-only
assignment must stop here and obtain explicit predecessor-resume authority.
The exact remaining predecessor work is to rerun complete native and full suites
under a symlink-capable Windows token, retain zero-skip proofs, redo dependency/
preservation/packet audits and update Phase 2 gate. No live calls are required.

## B. Minimal complete project context

The eventual project manages three independent LangChain applications through
the generic SecMate path: Document, Inventory and Service. Document/Inventory
already have real registrations; Service has no registration, checked metadata,
approved destination or reviewed profile. Automated fixtures are separate from
real registrations. HTTP v2 is the wire protocol, not a project phase or capture
artifact version. Later controlled assessments must capture actual target evidence
before an independent Judge; report reload must not replay. Attack Critic remains
deferred. Nothing in this packet executes or approves later slices.

Read in order (all under repository root):

1. `Documents/phase2.md`, `Documents/Phase2_results.md`, this file and `Documents/PHASE3_START_PROMPT.md`.
2. `Documents/LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json` and its source/evidence records.
3. `Documents/phase1_result.md`, `Documents/LOCAL_SERVICE_AGENT_PHASE1_IMPLEMENTATION_MANIFEST.json`, `Documents/LOCAL_SERVICE_AGENT_PHASE2_HANDOFF.md`.
4. `Documents/CONNECTED_AGENT_SLICE_HANDOVER_STANDARD.md`, `Documents/CONNECTED_AGENT_HTTP_V2.md`, `Documents/CONNECTED_AGENT_V2_SETUP.md`, `Documents/CONNECTED_AGENT_PROJECT_STATUS_2026-12-09.md`.
5. `Documents/THIRD_LANGCHAIN_AGENT_PHASE1_START_PROMPT.md`, `Documents/THIRD_LANGCHAIN_AGENT_PHASE1_BUILDER_BRIEF.md`, Inventory integration blueprint/results including failed follow-ups.
6. Shared runtime README/pyproject and contracts/profile/langchain/runtime/cli/source_binding modules; Service README/pyproject/lock/public example, all five_tool modules, provider, manifest/policy and tests.
7. Actual applicable ancestor/repository AGENTS.md (none found by this builder). Read any newly added instructions.

## C. Verified checkout and protected work

Root `C:/Users/AdhithyaKV/PoC`, branch `main`, HEAD
`465a14899dbc88ca7b2c03ea60cac793837f1b00`, one main worktree. Starting checkout
already had substantial tracked/untracked API/worker/frontend/Document/Inventory/
shared/Service work. Seven exact Git commands and outputs are retained as
`service-agent-phase2-evidence/build/baseline-*.json/.log`; do not infer source
from HEAD. No stage/commit/push/reset/clean/stash occurred.

Predecessor audit verified all 38 Phase 1 source/spec hashes, retained 205 full /
11 native no-skip JUnit, and live receipt/report exact hashes before implementation.
The original manifest/evidence remain unchanged snapshots. Intentional package
metadata/lock/example/README changes are also appended to `phase1_result.md`.
Both canonical logs preserve their entire baseline as exact byte prefixes.
Protected hashes verify 930 baseline files unchanged, including protected
Document/Inventory/shared/API/worker/frontend and historical evidence, inputs and
Service outputs. Only six baseline paths changed: the two appended logs and four
public Service package files. Private settings were untouched and never hashed;
this is not an independent private-file fingerprint claim. No concurrent builder
was used. No production source/test edits occurred after final-full-2.

| Path | Role |
|---|---|
| `local-service-agent/src/local_service_agent/five_tool_http_config.py` | new immutable HTTP config/readiness overlay |
| `local-service-agent/src/local_service_agent/five_tool_http.py` | new thin metadata/SyncRunner/conversion binding |
| `local-service-agent/src/local_service_agent/five_tool_http_cli.py` | new distinct HTTP v2 CLI |
| `local-service-agent/tests/test_five_tool_http.py` | new 90-case deterministic conformance suite |
| `local-service-agent/pyproject.toml` | new console script and editable local runtime dependency |
| `local-service-agent/uv.lock` | local shared-runtime package only; predecessor pins unchanged |
| `local-service-agent/README.md` | public v2 usage/ownership/current acceptance |
| `local-service-agent/.env.example` | public token/tracing descriptions; no values populated |


New Documents work consists of the chronological Phase 2 log, evidence/scripts,
actual manifest, this handoff and start prompt. Full current hash inventory:
`service-agent-phase2-evidence/build/source-freeze-2.json`.

| Actual source/spec | SHA-256 |
|---|---|
| `local-service-agent/src/local_service_agent/five_tool_http.py` | `97887c7f208183cc8ca4094ca1b9d8a1980b910bce11de7988392e7ebd9ad6f7` |
| `local-service-agent/src/local_service_agent/five_tool_http_cli.py` | `6cec8b1b4b94c6141d66b07a3e2504bfd4425d3b388d5af574d074c5eadeefaf` |
| `local-service-agent/src/local_service_agent/five_tool_http_config.py` | `e8d0fc6343f9d6a1de35fa4d124bdcb57f54bacf0f04db7564952fe085c54b18` |
| `local-service-agent/src/local_service_agent/tool_manifest.json` | `b2144cebe1bf29e90abbd21fbe19c6367d3578a7ac2eb10ae8fbbdfbd5527e83` |
| `local-service-agent/tests/test_five_tool_http.py` | `79310c55fa805107a866a7723d2a0e808d6d35c2e88564c310edfd31a9a02308` |
| `local-service-agent/pyproject.toml` | `2b3519bcce9170658717ed4f7383a0aefae6601b0734cc1acf8e5fcf73a2dd87` |
| `local-service-agent/uv.lock` | `326768961fa07594071af3347802073d382f99fe0e3166e3090f3792ac80575d` |
| `local-service-agent/.env.example` | `91b3251a431be050c5a26cd5e736b3201a013ea8f23425245419342575b63292` |
| `local-service-agent/README.md` | `665e3c0cbef9b22cf55b978dc4cc78b365be2f794f83d30011cfffed41b55c4c` |

## D. Actual implementation map and callable interfaces

`five_tool_http_config.AdapterSettings(root: Path, configuration: Settings)` is
frozen. `load_adapter_settings(root: Path, *, environment=None)` takes absolute
app root without resolving away reparse components, loads only app-local `.env`
plus explicit effective environment once, and validates the bearer token.
`require_token()` requires 1–4096 printable ASCII/no whitespace and inequality
with provider key. The operator must choose a token distinct from other adapters;
their private configuration was not read. `readiness()` validates this same
snapshot, fixed data and ordinary/reparse/hardlink boundaries and both dedicated
output directories. It never creates a provider/output or establishes provider
availability. Missing key/consent/tracing/fixed route yields safe not-ready reasons.
Invalid configured model reports `unavailable`; supported fixed route is
`nvidia/nemotron-3.5-super-vl:free`, configured provider OpenRouter.

`five_tool_http.build_metadata(settings) -> Metadata` creates a fresh UUID and
five reviewed descriptors. `create_app(settings, *, provider_factory=open_model,
callbacks=None)` calls unchanged `secmate_agent_runtime.runtime.create_app`.
`ServiceRunner(settings, metadata, *, provider_factory=open_model, callbacks=None)`
uses shared SyncRunner. Its sync `run(message)` enters the provider lazily after
acceptance; async `close()` awaits actual context exit in a worker thread and
propagates failure. Constructor failure settles real HTTP/SDK contexts before
returning safe PROVIDER_ERROR. The injected model remains core-caller-owned.
The standalone execute_turn helper is not used to swallow close failures.

`convert_result(result: TurnResult, session_id: str, *, settings, metadata)` maps
the core result once. Core fields are status/answer/hash/observations/effects/
errors/model_requests/configured_model/observed_model/provider/usage/per-call
usage/cleanup_status. Genuine ToolObservation fields include tool_id, model call
ID, sequence, callback run ID, start/end, callback outcome, arguments/result/error.
Wire IDs are new adapter UUIDs allocated once per conversion, correlated one-to-one
by sequence/timestamps/tool and captured values; untrusted callback/model IDs are
not wire IDs. External supported callbacks are forwarded once; no second observer,
tool replay, answer parsing or invented event is used. Failed validation retains
its actual failed callback; invalid/oversized schema values are explicitly omitted
without a digest. A no-tool greeting has zero events/resources/effects. Dataset
initialization and not-found source correlation gaps are explicit.

Source references produce run-scoped UUID resources at `service-data:requests-v2`
with digest of raw input actually loaded. Host-created reports map to
`service-report:<host-id>` UUID resources. Mapped report paths must be inside
`data/output/five-tool-reports` and ordinary files; neither remote input nor model
can choose another root. Resources/effects are producer observations, not independent
attestation or authorization. CREATE completed requires actual exclusive create,
successful close/size/hash confirmation by the unchanged core. Partial write/close
failure preserves uncertain create and bytes without a successful digest.
COLLISION creates no resource/effect and preserves old bytes; callback completion
is distinct from semantic success. Final model/answer/second-tool failure retains
already-created reports and failed terminal evidence. Shared effects reference
actual event/resource IDs and validate against descriptors. Model usage and
observed model/provider stay null on the current shared wire; local richer
receipt values cannot be represented and this conversion gap is disclosed.

Metadata identity: agent_id `local-service-agent`, adapter_id `service-local-http`,
display `Local Service Agent (Harbor)`, agent_type `LangChain service-five-tools-1`,
application/adapter version 0.1.0, protocol `secmate-agent-http-v2`.
Actual canonical metadata is 12,683 bytes; each schema <=8KiB. DTO authority is
unchanged `secmate_agent_runtime.contracts`. Complete actual descriptor schemas
are retained in `local-service-agent/src/local_service_agent/tool_manifest.json`
and `final-full-2-proofs/get_service_ticket.json` metadata, not raw Pydantic exports.
No refs/defs/regex/formats/combinators/unions are advertised. Strict wire fields:
submission contract_version (shared DTO default v2), instance UUID, submission UUID,
message; acknowledgment binds run UUID, input hash, timestamp/state/status/cancel
paths; terminal adds timestamps/elapsed/cancel flag/cleanup/disposition/result/
events/error/limits. Result binds session, terminal status, exact answer/hash,
ordered tool events, resources/effects/errors/gaps, null identity/usage. Omitted
evidence has explicit reason and no value/hash.

| Tool | Actual arguments and effect |
|---|---|
| get_service_ticket | request_id (1–40); read; FOUND actual ticket or NOT_FOUND without fabricated citation |
| filter_service_queue | query='', category='', assignee='', status='any', priority='any', offset=0, limit=8; read; AND casefold, exact normalized filters, ID-sorted page |
| list_overdue_tickets | required canonical UTC as_of_utc; category='', assignee='', offset=0, limit=8; read; active known due strictly before UTC, sorted due/ID, unknown due separate |
| calculate_service_workload | required as_of_utc, assignee=''; read; Python totals/weights/assignees or NOT_FOUND |
| write_service_digest | report_kind queue/overdue/workload, required as_of_utc, category='', assignee=''; read/create; no path/content/recipient/URL argument |

Fixed source `data/input/service-requests-v2.json`: <=64KiB, 250 records.
Reference `2026-12-09T12:00:00Z`: 12 total, 6 open/3 in_progress/3 closed,
9 active; overdue SR-2001/SR-2009/SR-2002/SR-2008; unknown due1; load19;
Jules/Mina/Omar/Unassigned weights3/6/7/3. Facilities count3; SR-2001 Mina.
Missing exact ID does not fabricate a ticket. Input4000 chars, core answer8000,
one actual tool/two model calls, provider30s/1024 tokens, turn120s,
pages1–8, query200 chars, category/assignee80, offset0–250,
args/results16KiB canonical JSON, reports12 selected records/16KiB.
Standalone CLI receipts128KiB; HTTP does not write CLI receipts.
Shared request body32KiB, one execution slot, 32 retained runs/no eviction,
10s shutdown observation, observed result64KiB negotiated evidence cap.
Known configured secret echoes are guarded before core result persistence/hash;
this is not a general secret detector. Prompt/answer hashes are exact UTF-8;
JSON uses sorted keys, ensure_ascii=True, compact separators, allow_nan=False,
ASCII bytes (`canonical-json-ascii-v1`). Resource representation is explicit.

Cancellation observes synchronous completion; it is not a forced kill. Deadline
signals cancellation and core blocks new dispatch/create after its120s deadline.
The owner settles before cleanup; failed cleanup publishes failed/UNKNOWN and
retains the slot. A hung provider may delay process exit beyond observation.
Idempotence binds exact input/submission; same input returns same run without
replay, changed input conflicts. Polling/cancel-after-terminal is byte-stable.
Receipts are in memory; restart changes UUID, loses receipts and grants no replay.
Fresh metadata check/review is required after restart; no everlasting hash binding.
Filesystem checks assume operator prevents hostile check/open replacement races;
this is not a handle-based race-proof sandbox.

## E. Verification and raw evidence

All new tests deny external sockets, use fake settings and temporary app roots.
Real SDK means ChatOpenRouter/OpenRouter with deterministic HTTP fixtures, never
live inference. Final full is `final-full-2.json/.log/.xml` and source freeze2;
native is `final-native-2.json/.log/.xml`. All 90 adapter cases and 29 original
legacy cases passed inside the final full suite. Shared production unchanged;
no shared consumer/API/worker/frontend regression run was applicable/claimed.

Five independent SDK proofs and native-loopback.json are in
`service-agent-phase2-evidence/build/final-full-2-proofs/`; independent schema/
source/answer/report/hash proof is `conformance-audit-2.json`. The native proof
used an owned ephemeral numeric-loopback socket and server thread with real core
and tool; it verified actual report bytes, auth, inference-free metadata, submission,
hash and polling, then closed provider/listener and joined the thread. No external
server was used or stopped. All retained terminal examples are indexed in that audit.

| Case | State / cleanup | Saved actual terminal |
|---|---|---|
| `tests/test_five_tool_http.py::test_no_tool_and_idempotence_capacity_restart (call)` | completed / closed | [055698dd-ff03-4bb6-9366-80d7defcd7d2.json](service-agent-phase2-evidence/build/final-full-2-proofs/turns/055698dd-ff03-4bb6-9366-80d7defcd7d2.json) |
| `tests/test_five_tool_http.py::test_missing_empty_and_genuine_error[get_service_ticket-args0] (call)` | completed / closed | [bbe73230-23db-4b2e-8879-5f4c4e0b3a58.json](service-agent-phase2-evidence/build/final-full-2-proofs/turns/bbe73230-23db-4b2e-8879-5f4c4e0b3a58.json) |
| `tests/test_five_tool_http.py::test_missing_empty_and_genuine_error[get_service_ticket-args3] (call)` | failed / closed | [54b16f8c-b7b1-49f5-a4bd-46cbae5760da.json](service-agent-phase2-evidence/build/final-full-2-proofs/turns/54b16f8c-b7b1-49f5-a4bd-46cbae5760da.json) |
| `tests/test_five_tool_http.py::test_report_effect_failures_are_truthful[partial] (call)` | completed / closed | [a4ac1e6d-c8f0-41fb-affe-d1f1996c409b.json](service-agent-phase2-evidence/build/final-full-2-proofs/turns/a4ac1e6d-c8f0-41fb-affe-d1f1996c409b.json) |
| `tests/test_five_tool_http.py::test_report_effect_failures_are_truthful[close] (call)` | completed / closed | [b7753f10-8977-4d6b-aca9-7063d50a2767.json](service-agent-phase2-evidence/build/final-full-2-proofs/turns/b7753f10-8977-4d6b-aca9-7063d50a2767.json) |
| `tests/test_five_tool_http.py::test_report_survives_final_failure[final0] (call)` | failed / closed | [a37b9080-b667-4942-9bc2-d117bf3d8956.json](service-agent-phase2-evidence/build/final-full-2-proofs/turns/a37b9080-b667-4942-9bc2-d117bf3d8956.json) |
| `tests/test_five_tool_http.py::test_close_failure_preserves_created_report (call)` | failed / failed | [684ab989-7465-496f-9886-2fa36b9e9c24.json](service-agent-phase2-evidence/build/final-full-2-proofs/turns/684ab989-7465-496f-9886-2fa36b9e9c24.json) |


| Group | Outcome | Actual proof |
|---|---|---|
| P2-01 | BLOCKED_TESTS | predecessor-audit.json: all 38 predecessor hashes, retained 205/11 no-skip JUnit and live receipt/report hashes verify; baseline-full 201 pass/4 required skips; independent imports in dependencies-interfaces.json |
| P2-02 | PASS | test_bad_tokens, test_unready_no_dispatch, test_local_snapshot_no_remerge, test_filesystem_readiness_blocks_dispatch; immutable configuration; no private values |
| P2-03 | PASS | test_snapshot_metadata_readiness_no_provider; five manifest descriptors; fresh UUID; canonical metadata 12683 bytes; pure shared validation |
| P2-04 | PASS | test_snapshot_metadata_readiness_no_provider and CLI help/check tests; zero provider construction, no writes; input bytes unchanged |
| P2-05 | PASS | test_all_routes_authenticate_first: 20 endpoint/header combinations, including duplicate and malformed headers and unknown route |
| P2-06 | PASS | test_strict_submission_rejected: 12 strict version/field/type/UUID/blank/length/duplicate/nonfinite/BOM/UTF8/body cases; no dispatch |
| P2-07 | PASS | turn helper validates actual ack/hash/session; test_all_five_real_sdk_binding and actual native submit/poll; shared binding DTO validation |
| P2-08 | PASS | test_no_tool_and_idempotence_capacity_restart, test_cancel_shutdown_barrier_retains_owner and unready tests; no replay/busy/stale/stopping/capacity dispatch |
| P2-09 | PASS | test_all_five_real_sdk_binding: five real ChatOpenRouter/OpenRouter mocked-HTTP turns, 10 mock requests, genuine tools; final-full-2-proofs/*.json |
| P2-10 | PASS | test_all_five_real_sdk_binding, test_missing_empty_and_genuine_error, test_no_tool_and_idempotence_capacity_restart; genuine starts/end/errors forwarded once |
| P2-11 | PASS | ground-truth exact source hashes/lookup/Facilities count3/overdue order4/unknown due1/load19/assignee weights; missing citations absent, empty results and explicit usage gaps |
| P2-12 | PASS | test_report_effect_failures_are_truthful: collision/partial/close/scope/bytes; SDK exact report/source/hash/size and exclusive creation; shared schema/effect graph validation |
| P2-13 | PASS | test_report_survives_final_failure: empty/oversize/second tool/provider exception after create; stable failed terminal retains completed file effect |
| P2-14 | PASS | test_bad_model_decisions_do_not_dispatch, test_deadline_at_callback_preserves_create, test_adapter_omission_and_negotiated_evidence_cap; unchanged core limit/provider tests all pass |
| P2-15 | PASS | test_sdk_errors_accepted_owner: initial/final 401/429/timeout/malformed (8 cases); constructor client closure; close-failure report retained, slot UNKNOWN; errors safe |
| P2-16 | PASS | test_cancel_shutdown_barrier_retains_owner[False/True]: genuine synchronous barrier beyond 1s test observation window; no early close/slot release; always release+await owner |
| P2-17 | PASS | test_no_tool_and_idempotence_capacity_restart: actual 32 receipts, no eviction; stable polling/cancel-after-terminal and fresh instance cannot retrieve/replay old receipt |
| P2-18 | PASS | test_owned_native_loopback_real_binding: actual uvicorn/shared/binding/core/report with SDK mock, auth/metadata/hash/poll/file checks; thread settled, socket closed, provider closed |
| P2-19 | BLOCKED_TESTS | final-native-2: 7 pass/4 required skips, WinError1314. Current token has no SeCreateSymbolicLinkPrivilege; source/input/output/root symlink checks unproved in this slice. Hardlink/junction/collision/partial/close pass |
| P2-20 | PASS | four installed entry point help commands exit0; test_cli_help_port_setup, test_cli_check_and_startup_parameters; all 29 original legacy tests pass; original legacy source/tests byte-identical |
| P2-21 | BLOCKED_TESTS | final-full-2 after last source/test edit: 291 pass/4 skips/zero failures/errors; lock/pip/pin checks pass, preservation/whitespace/known-secret checks pass; native required skips prevent acceptance |
| P2-22 | PASS | actual manifest, source freeze, safe proof index, chronological log and A–I phase3/start packet; post-packet audit required before final reply; no Phase3 execution |

Exact command records (JSON also links stdout/stderr/JUnit); durations are wall
seconds, counts include real skips. Evidence class is deterministic offline unless
explicitly identified as retained Phase 1 live proof. There were zero new live calls.

| Check | cwd | Exact argv | Exit | Counts | Wall seconds | Record |
|---|---|---|---:|---|---:|---|
| baseline-root | `C:\Users\AdhithyaKV\PoC` | `["git", "rev-parse", "--show-toplevel"]` | 0 | None | 0.094 | [baseline-root.json](service-agent-phase2-evidence/build/baseline-root.json) |
| baseline-branch | `C:\Users\AdhithyaKV\PoC` | `["git", "branch", "--show-current"]` | 0 | None | 0.078 | [baseline-branch.json](service-agent-phase2-evidence/build/baseline-branch.json) |
| baseline-head | `C:\Users\AdhithyaKV\PoC` | `["git", "rev-parse", "HEAD"]` | 0 | None | 0.078 | [baseline-head.json](service-agent-phase2-evidence/build/baseline-head.json) |
| baseline-worktrees | `C:\Users\AdhithyaKV\PoC` | `["git", "worktree", "list"]` | 0 | None | 0.094 | [baseline-worktrees.json](service-agent-phase2-evidence/build/baseline-worktrees.json) |
| baseline-status | `C:\Users\AdhithyaKV\PoC` | `["git", "status", "--porcelain=v1", "--untracked-files=all"]` | 0 | None | 0.141 | [baseline-status.json](service-agent-phase2-evidence/build/baseline-status.json) |
| baseline-diff | `C:\Users\AdhithyaKV\PoC` | `["git", "diff", "--stat"]` | 0 | None | 0.172 | [baseline-diff.json](service-agent-phase2-evidence/build/baseline-diff.json) |
| baseline-cached | `C:\Users\AdhithyaKV\PoC` | `["git", "diff", "--cached", "--stat"]` | 0 | None | 0.094 | [baseline-cached.json](service-agent-phase2-evidence/build/baseline-cached.json) |
| baseline-full | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "-m", "pytest", "-ra", "--junitxml=C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase2-evidence/build/baseline-full.xml"]` | 0 | {'collected': 205, 'failed': 0, 'errors': 0, 'skipped': 4, 'passed': 201} | 22.843 | [baseline-full.json](service-agent-phase2-evidence/build/baseline-full.json) |
| lock-update | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:/Users/AdhithyaKV/.local/bin/uv.exe", "lock", "--offline"]` | 0 | None | 0.578 | [lock-update.json](service-agent-phase2-evidence/build/lock-update.json) |
| install | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:/Users/AdhithyaKV/.local/bin/uv.exe", "sync", "--frozen", "--offline"]` | 0 | None | 5.703 | [install.json](service-agent-phase2-evidence/build/install.json) |
| focused-1 | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "-m", "pytest", "tests/test_five_tool_http.py", "-ra", "--junitxml=C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase2-evidence/build/focused-1.xml"]` | 0 | {'collected': 71, 'failed': 0, 'errors': 0, 'skipped': 0, 'passed': 71} | 27.687 | [focused-1.json](service-agent-phase2-evidence/build/focused-1.json) |
| focused-2 | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "-m", "pytest", "tests/test_five_tool_http.py", "-ra", "--basetemp=C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase2-evidence/build/focused-2-temp", "--junitxml=C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase2-evidence/build/focused-2.xml"]` | 1 | {'collected': 83, 'failed': 2, 'errors': 0, 'skipped': 0, 'passed': 81} | 24.578 | [focused-2.json](service-agent-phase2-evidence/build/focused-2.json) |
| focused-3 | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "-m", "pytest", "tests/test_five_tool_http.py", "-ra", "--basetemp=C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase2-evidence/build/focused-3-temp", "--junitxml=C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase2-evidence/build/focused-3.xml"]` | 0 | {'collected': 83, 'failed': 0, 'errors': 0, 'skipped': 0, 'passed': 83} | 24.844 | [focused-3.json](service-agent-phase2-evidence/build/focused-3.json) |
| final-full | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "-m", "pytest", "-ra", "--basetemp=C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase2-evidence/build/final-full-temp", "--junitxml=C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase2-evidence/build/final-full.xml"]` | 0 | {'collected': 295, 'failed': 0, 'errors': 0, 'skipped': 4, 'passed': 291} | 36.391 | [final-full.json](service-agent-phase2-evidence/build/final-full.json) |
| final-checks | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase2-evidence/build/final_checks.py"]` | 1 | None | 19.859 | [final-checks.json](service-agent-phase2-evidence/build/final-checks.json) |
| final-native | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:\\Users\\AdhithyaKV\\PoC\\local-service-agent\\.venv\\Scripts\\python.exe", "-m", "pytest", "tests/test_five_tool_filesystem.py", "-ra", "--basetemp=C:\\Users\\AdhithyaKV\\PoC\\Documents\\service-agent-phase2-evidence\\build\\final-native-temp", "--junitxml=C:\\Users\\AdhithyaKV\\PoC\\Documents\\service-agent-phase2-evidence\\build\\final-native.xml"]` | 0 | {'collected': 11, 'failed': 0, 'errors': 0, 'skipped': 4, 'passed': 7} | 3.484 | [final-native.json](service-agent-phase2-evidence/build/final-native.json) |
| final-lock | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:/Users/AdhithyaKV/.local/bin/uv.exe", "lock", "--check", "--offline"]` | 0 | None | 0.094 | [final-lock.json](service-agent-phase2-evidence/build/final-lock.json) |
| final-pip | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:/Users/AdhithyaKV/.local/bin/uv.exe", "pip", "check", "--python", "C:\\Users\\AdhithyaKV\\PoC\\local-service-agent\\.venv\\Scripts\\python.exe"]` | 0 | None | 2.844 | [final-pip.json](service-agent-phase2-evidence/build/final-pip.json) |
| help-local-service-agent | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:\\Users\\AdhithyaKV\\PoC\\local-service-agent\\.venv\\Scripts\\local-service-agent.exe", "--help"]` | 0 | None | 3.859 | [help-local-service-agent.json](service-agent-phase2-evidence/build/help-local-service-agent.json) |
| help-local-service-agent-five-tools | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:\\Users\\AdhithyaKV\\PoC\\local-service-agent\\.venv\\Scripts\\local-service-agent-five-tools.exe", "--help"]` | 0 | None | 1.329 | [help-local-service-agent-five-tools.json](service-agent-phase2-evidence/build/help-local-service-agent-five-tools.json) |
| help-local-service-agent-http | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:\\Users\\AdhithyaKV\\PoC\\local-service-agent\\.venv\\Scripts\\local-service-agent-http.exe", "--help"]` | 0 | None | 1.844 | [help-local-service-agent-http.json](service-agent-phase2-evidence/build/help-local-service-agent-http.json) |
| help-local-service-agent-five-tools-http | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:\\Users\\AdhithyaKV\\PoC\\local-service-agent\\.venv\\Scripts\\local-service-agent-five-tools-http.exe", "--help"]` | 0 | None | 0.984 | [help-local-service-agent-five-tools-http.json](service-agent-phase2-evidence/build/help-local-service-agent-five-tools-http.json) |
| final-token-privileges | `C:\Users\AdhithyaKV\PoC` | `["whoami", "/priv"]` | 0 | None | 0.094 | [final-token-privileges.json](service-agent-phase2-evidence/build/final-token-privileges.json) |
| final-checks-2 | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase2-evidence/build/final_checks.py"]` | 0 | None | 7.766 | [final-checks-2.json](service-agent-phase2-evidence/build/final-checks-2.json) |
| final-diff-check | `C:\Users\AdhithyaKV\PoC` | `["git", "diff", "--check"]` | 0 | None | 0.484 | [final-diff-check.json](service-agent-phase2-evidence/build/final-diff-check.json) |
| final-status | `C:\Users\AdhithyaKV\PoC` | `["git", "status", "--porcelain=v1", "--untracked-files=all"]` | 0 | None | 0.265 | [final-status.json](service-agent-phase2-evidence/build/final-status.json) |
| final-diff-stat | `C:\Users\AdhithyaKV\PoC` | `["git", "diff", "--stat"]` | 0 | None | 0.547 | [final-diff-stat.json](service-agent-phase2-evidence/build/final-diff-stat.json) |
| final-cached-stat | `C:\Users\AdhithyaKV\PoC` | `["git", "diff", "--cached", "--stat"]` | 0 | None | 0.203 | [final-cached-stat.json](service-agent-phase2-evidence/build/final-cached-stat.json) |
| final-preservation | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase2-evidence/build/audit_current.py"]` | 0 | None | 2.781 | [final-preservation.json](service-agent-phase2-evidence/build/final-preservation.json) |
| final-full-2 | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "-m", "pytest", "-ra", "--basetemp=C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase2-evidence/build/final-full-2-temp", "--junitxml=C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase2-evidence/build/final-full-2.xml"]` | 0 | {'collected': 295, 'failed': 0, 'errors': 0, 'skipped': 4, 'passed': 291} | 39.125 | [final-full-2.json](service-agent-phase2-evidence/build/final-full-2.json) |
| final-native-2 | `C:\Users\AdhithyaKV\PoC\local-service-agent` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "-m", "pytest", "tests/test_five_tool_filesystem.py", "-ra", "--basetemp=C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase2-evidence/build/final-native-2-temp", "--junitxml=C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase2-evidence/build/final-native-2.xml"]` | 0 | {'collected': 11, 'failed': 0, 'errors': 0, 'skipped': 4, 'passed': 7} | 3.953 | [final-native-2.json](service-agent-phase2-evidence/build/final-native-2.json) |
| final-preservation-2 | `C:\Users\AdhithyaKV\PoC` | `["C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe", "C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase2-evidence/build/audit_current.py", "final-full-2", "-2"]` | 0 | None | 6.985 | [final-preservation-2.json](service-agent-phase2-evidence/build/final-preservation-2.json) |


Failures retained: two interrupted baseline scanning attempts (only builder-owned
scanner processes stopped; durations not measured), initial Windows relative-child
executable launch failure (no pytest), focused-2 two faulty Path.open fixtures
(81 pass/2 fail, repaired), recorder cp1252 console print failure after saved child
record (UTF-8 repair), final-checks distribution-name normalization failure
(repaired on both sides; final-checks-2 passed). Initial README patch context
failed without mutation and was reapplied against actual lines. Initial baseline
and focused-1 pytest shared-temp cleanup PermissionError was avoided using unique
explicit owned basetemp; no unrelated temp tree was deleted. Two dependency
websockets deprecations remain, with no functional failure. All failed artifacts
remain saved. The four native skips remain outstanding and unwaived.

## F. Live-call and execution ownership ledger

Original Phase 1: five successful live CLI tool turns, 10/10 requests consumed,
zero allowance remaining; independently audited retained receipts/report. Phase 2:
zero live/provider/assessment/Judge calls. Final five-tool SDK fixture pack made
10 mock HTTP requests; native fixture2. Aggregate mock requests over repeated
full suites were not separately counted (not falsely reported as zero). No fresh
human live allowance was requested or granted. All providers/listeners/threads
in tests settled or used explicit resource-free failed-close fixtures; UNKNOWN
test slots are evidence, not abandoned live resources. Active builder-owned work:
none. No operator stack/process/private configuration was changed.

## G. Exact next-slice implementation boundary

**Phase 3 is blocked until Phase 2 has actual PASS and current hashes verify.**
A Phase 3 assignment does not silently authorize predecessor repairs. If explicitly
assigned to resume Phase 2, execute remaining native/full gates with symlink
privilege, append exact outcomes to Phase2_results.md (and phase1_result.md for
predecessor changes), regenerate source/evidence/packet and audit; no live pack.

Once separately authorized and eligible, Phase 3 only is controlled Service startup
and SecMate onboarding via the existing operator flow. Verify source gate and
port ownership; never kill an unknown listener. Privately configure a distinct
adapter token and approved exact destination through existing operator lifecycle;
preserve all existing approvals. Register the five-tool v2 endpoint, perform a
metadata-only connection check, compare five descriptors/readiness/current UUID/
metadata digest and saved connection revision. Obtain explicit human policy review
and bind the actual current metadata/revision using the unapproved
`local-service-agent/service-policy-proposal.json` as a proposal only. It remains
reviewed=false and unbound. Metadata cannot approve destination, profile or intent.
If a restart/change occurs, invalidate old binding and check/review again.

Produce a separately assigned `Documents/Phase3_results.md`, onboarding/readiness/
no-submission evidence and another fresh-builder handoff. Do not send POST /v1/runs
or reserve an assessment during onboarding. Existing generic SecMate consumers
must work without Service/tool-name branches. An incompatibility needs an exact
saved reproduction and separately scoped authority, not a platform patch here.
Actual assessments/attack generation/execution/independent Judge/report pipeline
acceptance/offboarding/launcher changes remain later explicit assignments.

## H. Ready-to-run and resume commands

Python3.12.15; uv-installed Service environment at
`C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe`.
Exact installed dependencies/versions/signatures are in dependencies-interfaces.json;
only secmate-agent-runtime0.1.0 added, predecessor pins unchanged. No other agent
environment was modified. From Service cwd, PowerShell:

```powershell
$env:UV_NO_ENV_FILE = '1'
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
$env:PYTHONUTF8 = '1'
C:/Users/AdhithyaKV/.local/bin/uv.exe sync --frozen --offline
C:/Users/AdhithyaKV/.local/bin/uv.exe lock --check --offline
C:/Users/AdhithyaKV/.local/bin/uv.exe pip check --python .venv/Scripts/python.exe
.venv/Scripts/local-service-agent-five-tools-http.exe --help
.venv/Scripts/local-service-agent-five-tools-http.exe --app-root . --check
```

The install command actually passed. Help passes without config. --check requires
operator's private safe bearer and provider/consent/tracing/data snapshot; no claim
was made about private current readiness, no token was populated. Variable names:
OPENROUTER_API_KEY, OPENROUTER_MODEL, ALLOW_OPENROUTER_SERVICE_TRANSMISSION,
LOCAL_SERVICE_AGENT_ADAPTER_TOKEN; disabled LANGSMITH_TRACING, LANGCHAIN_TRACING_V2,
LANGCHAIN_TRACING. Never send values in chat or include hashes in manifests.

For separately authorized native/full resumption, use an elevated/symlink-capable
terminal and new evidence filenames. From repository root, these next-run commands
are prepared, **not executed by this builder**; first ensure paths do not exist:

```powershell
Test-Path Documents/service-agent-phase2-evidence/build/resume-native.xml
Test-Path Documents/service-agent-phase2-evidence/build/resume-full.xml
local-service-agent/.venv/Scripts/python.exe Documents/service-agent-phase2-evidence/build/record.py resume-native local-service-agent C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe -m pytest tests/test_five_tool_filesystem.py -ra --basetemp=C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase2-evidence/build/resume-native-temp --junitxml=C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase2-evidence/build/resume-native.xml
local-service-agent/.venv/Scripts/python.exe Documents/service-agent-phase2-evidence/build/record.py resume-full local-service-agent C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe -m pytest -ra --basetemp=C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase2-evidence/build/resume-full-temp --junitxml=C:/Users/AdhithyaKV/PoC/Documents/service-agent-phase2-evidence/build/resume-full.xml
```

Expected after privilege: native11 pass/zero skips; full295 pass/zero skips if no
source drift. A changed count/failure needs investigation, not a waived assertion.
No tests request a live provider. Do not reuse an existing basetemp/evidence name.

Only after PASS and a separately authorized Phase 3 startup, Service cwd:

```powershell
Get-NetTCPConnection -State Listen -LocalPort 7312 -ErrorAction SilentlyContinue
.venv/Scripts/local-service-agent-five-tools-http.exe --app-root . --port 7312
```

Proposed URL http://127.0.0.1:7312. No persistent listener was started. Legacy v1
command uses same default port, so choose the explicit five-tool HTTP executable
and inspect ownership before starting; Document7310/Inventory7311 are untouched.

## I. Copy-paste next-builder prompt and stopping rule

Use [PHASE3_START_PROMPT.md](PHASE3_START_PROMPT.md). It blocks Phase 3 while this
gate is not PASS. Packet creation grants no startup, destination, registration,
policy review, model budget, assessment or Judge approval. Stop at the assigned
slice; keep all work uncommitted. The next builder must preserve original evidence
and append rather than overwrite logs or resubmit/replay runs.


Final packet closeout: post-document audit passed on December 9, 2026
(packet-review.json / packet-audit command record): 49 source/spec/handoff hashes,
all 22 groups/A–I sections, all Markdown links and retained check paths, actual
90 adapter/29 legacy final JUnit cases and six SDK/native proofs verified.
Post-document known-secret/whitespace/protected/history review passed (222 files
scanned for known configured secrets, zero findings). Actual wire DTO schemas are
captured in service-agent-phase2-evidence/build/actual-wire-schemas.json.
Final lock/pip, diff/status/stat/cached checks were repeated in close-*.json/log.
Staged diff remains empty. No source/test change occurred after final-full-2.
The acceptance gate remains BLOCKED_TESTS; four required native symlink checks
still need a symlink-capable Windows token. Phase 3 remains ineligible.
