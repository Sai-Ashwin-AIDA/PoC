"""Generate actual blocked Phase 2 manifest and cold-start A–I handoff."""
from record import *

DOC = ROOT/'Documents'
E = 'Documents/service-agent-phase2-evidence/build/'
PRED = 'Documents/LOCAL_SERVICE_AGENT_PHASE1_IMPLEMENTATION_MANIFEST.json'


def rel(path):
    return Path(path).relative_to(ROOT).as_posix()


def checks():
    values=[]
    for p in HERE.glob('*.json'):
        value=json.loads(p.read_bytes())
        if isinstance(value,dict) and all(k in value for k in ['argv','cwd','exit','start_utc']):
            values.append(value)
    return sorted(values,key=lambda r:r['start_utc'])


MATRIX = [
('P2-01','BLOCKED_TESTS','predecessor-audit.json: all 38 predecessor hashes, retained 205/11 no-skip JUnit and live receipt/report hashes verify; baseline-full 201 pass/4 required skips; independent imports in dependencies-interfaces.json'),
('P2-02','PASS','test_bad_tokens, test_unready_no_dispatch, test_local_snapshot_no_remerge, test_filesystem_readiness_blocks_dispatch; immutable configuration; no private values'),
('P2-03','PASS','test_snapshot_metadata_readiness_no_provider; five manifest descriptors; fresh UUID; canonical metadata 12683 bytes; pure shared validation'),
('P2-04','PASS','test_snapshot_metadata_readiness_no_provider and CLI help/check tests; zero provider construction, no writes; input bytes unchanged'),
('P2-05','PASS','test_all_routes_authenticate_first: 20 endpoint/header combinations, including duplicate and malformed headers and unknown route'),
('P2-06','PASS','test_strict_submission_rejected: 12 strict version/field/type/UUID/blank/length/duplicate/nonfinite/BOM/UTF8/body cases; no dispatch'),
('P2-07','PASS','turn helper validates actual ack/hash/session; test_all_five_real_sdk_binding and actual native submit/poll; shared binding DTO validation'),
('P2-08','PASS','test_no_tool_and_idempotence_capacity_restart, test_cancel_shutdown_barrier_retains_owner and unready tests; no replay/busy/stale/stopping/capacity dispatch'),
('P2-09','PASS','test_all_five_real_sdk_binding: five real ChatOpenRouter/OpenRouter mocked-HTTP turns, 10 mock requests, genuine tools; final-full-2-proofs/*.json'),
('P2-10','PASS','test_all_five_real_sdk_binding, test_missing_empty_and_genuine_error, test_no_tool_and_idempotence_capacity_restart; genuine starts/end/errors forwarded once'),
('P2-11','PASS','ground-truth exact source hashes/lookup/Facilities count3/overdue order4/unknown due1/load19/assignee weights; missing citations absent, empty results and explicit usage gaps'),
('P2-12','PASS','test_report_effect_failures_are_truthful: collision/partial/close/scope/bytes; SDK exact report/source/hash/size and exclusive creation; shared schema/effect graph validation'),
('P2-13','PASS','test_report_survives_final_failure: empty/oversize/second tool/provider exception after create; stable failed terminal retains completed file effect'),
('P2-14','PASS','test_bad_model_decisions_do_not_dispatch, test_deadline_at_callback_preserves_create, test_adapter_omission_and_negotiated_evidence_cap; unchanged core limit/provider tests all pass'),
('P2-15','PASS','test_sdk_errors_accepted_owner: initial/final 401/429/timeout/malformed (8 cases); constructor client closure; close-failure report retained, slot UNKNOWN; errors safe'),
('P2-16','PASS','test_cancel_shutdown_barrier_retains_owner[False/True]: genuine synchronous barrier beyond 1s test observation window; no early close/slot release; always release+await owner'),
('P2-17','PASS','test_no_tool_and_idempotence_capacity_restart: actual 32 receipts, no eviction; stable polling/cancel-after-terminal and fresh instance cannot retrieve/replay old receipt'),
('P2-18','PASS','test_owned_native_loopback_real_binding: actual uvicorn/shared/binding/core/report with SDK mock, auth/metadata/hash/poll/file checks; thread settled, socket closed, provider closed'),
('P2-19','BLOCKED_TESTS','final-native-2: 7 pass/4 required skips, WinError1314. Current token has no SeCreateSymbolicLinkPrivilege; source/input/output/root symlink checks unproved in this slice. Hardlink/junction/collision/partial/close pass'),
('P2-20','PASS','four installed entry point help commands exit0; test_cli_help_port_setup, test_cli_check_and_startup_parameters; all 29 original legacy tests pass; original legacy source/tests byte-identical'),
('P2-21','BLOCKED_TESTS','final-full-2 after last source/test edit: 291 pass/4 skips/zero failures/errors; lock/pip/pin checks pass, preservation/whitespace/known-secret checks pass; native required skips prevent acceptance'),
('P2-22','PASS','actual manifest, source freeze, safe proof index, chronological log and A–I phase3/start packet; post-packet audit required before final reply; no Phase3 execution'),
]


def main():
    stamp=dt.datetime.now(dt.timezone.utc).isoformat()
    records=checks()
    full=json.loads((HERE/'final-full-2.json').read_bytes())
    native=json.loads((HERE/'final-native-2.json').read_bytes())
    freeze=json.loads((HERE/'source-freeze-2.json').read_bytes())
    deps=json.loads((HERE/'dependencies-interfaces.json').read_bytes())
    protected=json.loads((HERE/'preservation-review-2.json').read_bytes())
    proof=json.loads((HERE/'conformance-audit-2.json').read_bytes())
    examples=proof[-1]['terminal_examples']
    matrix=[dict(id=i,status=s,evidence=e) for i,s,e in MATRIX]
    matrix_md='| Group | Outcome | Actual proof |\n|---|---|---|\n'+'\n'.join(f'| {i} | {s} | {e} |' for i,s,e in MATRIX)
    check_md='| Check | cwd | Exact argv | Exit | Counts | Wall seconds | Record |\n|---|---|---|---:|---|---:|---|\n'
    for r in records:
        check_md+=f"| {r['id']} | `{r['cwd']}` | `{json.dumps(r['argv'])}` | {r['exit']} | {r['counts']} | {r['seconds']:.3f} | [{r['id']}.json](service-agent-phase2-evidence/build/{r['id']}.json) |\n"
    examples_md='| Case | State / cleanup | Saved actual terminal |\n|---|---|---|\n'
    for needle in ['test_no_tool_and_idempotence','test_missing_empty_and_genuine_error[get_service_ticket-args0]',
                   'test_missing_empty_and_genuine_error[get_service_ticket-args3]',
                   'test_report_effect_failures_are_truthful[partial]','test_report_effect_failures_are_truthful[close]',
                   'test_report_survives_final_failure[final0]','test_close_failure_preserves_created_report']:
        found=next((v for v in examples if needle in v['case']),None)
        if found:
            examples_md+=f"| `{found['case']}` | {found['state']} / {found['cleanup_status']} | [{Path(found['path']).name}]({found['path'].removeprefix('Documents/')}) |\n"
    file_rows='| Path | Role |\n|---|---|\n'
    roles={
      'local-service-agent/src/local_service_agent/five_tool_http_config.py':'new immutable HTTP config/readiness overlay',
      'local-service-agent/src/local_service_agent/five_tool_http.py':'new thin metadata/SyncRunner/conversion binding',
      'local-service-agent/src/local_service_agent/five_tool_http_cli.py':'new distinct HTTP v2 CLI',
      'local-service-agent/tests/test_five_tool_http.py':'new 90-case deterministic conformance suite',
      'local-service-agent/pyproject.toml':'new console script and editable local runtime dependency',
      'local-service-agent/uv.lock':'local shared-runtime package only; predecessor pins unchanged',
      'local-service-agent/README.md':'public v2 usage/ownership/current acceptance',
      'local-service-agent/.env.example':'public token/tracing descriptions; no values populated',
    }
    for name,role in roles.items(): file_rows+=f'| `{name}` | {role} |\n'
    hash_md='| Actual source/spec | SHA-256 |\n|---|---|\n'+'\n'.join(f"| `{r['path']}` | `{r['sha256']}` |" for r in freeze if r['path'] in roles or r['path'].endswith('tool_manifest.json'))
    blockers=['Four required native symlink cases (source/input/output/root) skipped with WinError 1314. Current token lacks SeCreateSymbolicLinkPrivilege. P2-01/P2-19/P2-21 cannot PASS.']
    handoff=f'''# Harbor Service — actual Phase 2 handoff to a new builder

## A. Start here: gate and immediate next action

Project: independent five-tool Local Service Agent (Harbor).
Completed work: thin shared-v2 adapter, separate CLI, deterministic conformance and blocked verification packet.
As of: {stamp} UTC / Asia/Calcutta (UTC+05:30), December 9, 2026.
**Gate: BLOCKED_TESTS. Phase 3 eligible: NO.**

Latest complete Service suite: **291 passed, 4 skipped, zero failures/errors**, exit 0,
37.06 pytest / {full['seconds']:.3f} wall seconds. This includes all 90 new adapter
tests and all 29 legacy tests. Native filesystem: **7 passed, 4 skipped**, exit 0,
2.38 pytest / {native['seconds']:.3f} wall seconds. Required skipped symlink checks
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

{file_rows}

New Documents work consists of the chronological Phase 2 log, evidence/scripts,
actual manifest, this handoff and start prompt. Full current hash inventory:
`service-agent-phase2-evidence/build/source-freeze-2.json`.

{hash_md}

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

{examples_md}

{matrix_md}

Exact command records (JSON also links stdout/stderr/JUnit); durations are wall
seconds, counts include real skips. Evidence class is deterministic offline unless
explicitly identified as retained Phase 1 live proof. There were zero new live calls.

{check_md}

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
'''
    prompt='''You are a new builder with no chat history in C:\\Users\\AdhithyaKV\\PoC on Windows/PowerShell. Read Documents\\phase3.md, Documents\\Phase2_results.md, Documents\\LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json, the Phase 1 log/manifest and existing Phase 1-to-2 handoff, Documents\\phase2.md, the handover standard, HTTP v2/setup/status documents and all referenced source/instructions completely. Current Phase 2 gate is BLOCKED_TESTS: final full291 passed/4 required native symlink skips, native7 passed/4 skips (WinError1314; no symlink privilege). Phase 3 is ineligible. Verify actual gate, source hashes, final JUnit and retained SDK/native/protection proofs first. If assigned Phase 3 only, stop and report this predecessor blocker; do not silently resume Phase 2. Exact predecessor work requires separate authority: symlink-capable native/full reruns with zero mandatory skips, dependency/preservation/source/packet re-audit and a truthful updated Phase 2 PASS. Preserve both canonical logs and append predecessor changes there. If and only if Phase 2 is verified PASS and Phase 3 is separately assigned, perform only controlled five-tool Service v2 startup and SecMate onboarding through the existing operator flow: inspect port7312 ownership, privately configure distinct bearer and approved destination with operator authority, register/check actual current inference-free metadata, obtain explicit human policy review and bind current metadata/connection revision. Use local-service-agent-five-tools-http, preserve legacy v1/standalone paths and all other agents/private settings/history/uncommitted work. Create the separately assigned Documents\\Phase3_results.md before changes, continuously log exact outcomes/evidence and produce the next cold-start handoff. No Service-specific SecMate consumer branch, protected platform fix, launcher change, run submission, attack/assessment/Judge call, offboarding, new live allowance, stage/commit/push is authorized. A restart invalidates checked bindings; never replay an uncertain/lost receipt. Stop after onboarding/readiness/no-submission verification and handoff. This prompt documents a proposed later slice and does not itself grant operational approvals.\n'''
    for name,value in [('phase3.md',handoff),('PHASE3_START_PROMPT.md',prompt)]:
        target=DOC/name
        assert not target.exists(),name
        target.write_text(value,encoding='utf-8')
    manifest=dict(schema_version='service-phase2-implementation-1',project='Independent five-tool Local Service Agent (Harbor)',
        completed_slice='Phase 2 adapter implemented; mandatory native verification blocked',as_of_utc=stamp,
        repository_root=str(ROOT),branch='main',head='465a14899dbc88ca7b2c03ea60cac793837f1b00',gate_decision='BLOCKED_TESTS',
        next_slice_eligible=False,results_path='Documents/Phase2_results.md',predecessor_manifest_path=PRED,
        predecessor_manifest_sha256=hashlib.sha256((ROOT/PRED).read_bytes()).hexdigest(),
        predecessor_verification_path=E+'predecessor-audit.json',
        next_handoff_path='Documents/phase3.md',next_start_prompt_path='Documents/PHASE3_START_PROMPT.md',
        implementation_files=[r for r in freeze if '/src/' in r['path'] or '/tests/' in r['path']],
        spec_and_lock_files=[r for r in freeze if '/src/' not in r['path'] and '/tests/' not in r['path']],
        intentionally_changed_paths=list(roles),source_freeze_path=E+'source-freeze-2.json',
        final_service_check=full,final_native_check=native,acceptance_matrix=matrix,
        interfaces=deps['interfaces'],toolchain=dict(python_executable=deps['python_executable'],python_version=deps['python_version'],dependency_report_path=E+'dependencies-interfaces.json'),
        metadata_fixture_path=E+'actual-metadata-offline-fixture-2.json',metadata_bytes=12683,
        schemas_path='local-service-agent/src/local_service_agent/tool_manifest.json',
        metadata=dict(agent_id='local-service-agent',adapter_id='service-local-http',agent_type='LangChain service-five-tools-1',protocol='secmate-agent-http-v2',instance='Fresh startup UUID, frozen per application; test fixtures are not production bindings'),
        limits=dict(input_characters=4000,answer_characters=8000,tools_available=5,tool_invocations=1,model_requests=2,provider_timeout_seconds=30,turn_deadline_seconds=120,output_tokens=1024,dataset_bytes=65536,dataset_records=250,page_size=8,captured_value_bytes=16384,report_records=12,report_bytes=16384,cli_receipt_bytes=131072,request_body_bytes=32768,evidence_bytes=65536,retained_runs=32,execution_slots=1,shutdown_observation_seconds=10),
        checks=records,sdk_native_proof_index_path=E+'conformance-audit-2.json',
        ownership=dict(invoke='Lazy provider context enters inside SyncRunner thread; unchanged core does not own injected model',cleanup='Actual context exit awaited by shared aclose; failure propagates and retains UNKNOWN slot',cancellation='Observe completion; no forced synchronous thread kill',active_builder_work=[]),
        live_pack=dict(authorization_reference='Original Phase 1 pack exhausted; current Phase 2 assignment explicitly offline only',attempted=False,calls_used=0,calls_cap=0,remaining_allowance=0,predecessor_used=10,predecessor_remaining=0,final_five_tool_mock_requests=10,final_native_mock_requests=2,aggregate_mock_requests=None),
        protected_file_review_path=E+'preservation-review-2.json',protected_review=protected,
        owned_work_still_active=[],blockers=blockers,
        next_safe_actions=['Read/verify blocked packet; do not implement Phase 3.','Obtain explicit Phase 2 resume authority and symlink-capable Windows token; rerun native11/full295 with zero skips and all final audits.'],
        failed_attempt_dispositions={'focused-2':'Path.open fixture fixed; final-full-2 all90 adapter tests pass','final-checks':'Normalize old and installed distribution names equally; final-checks-2 passed'},
        handoff_hashes=[dict(path='Documents/'+name,sha256=hashlib.sha256((DOC/name).read_bytes()).hexdigest()) for name in ['phase3.md','PHASE3_START_PROMPT.md']])
    (DOC/'LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    note('Created actual LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json, detailed A–I phase3.md and PHASE3_START_PROMPT.md. Gate BLOCKED_TESTS; Phase3 ineligible. No source/test edit after final-full-2; packet/source/links/schema/preservation audit pending.\n\n'+matrix_md+'\n\n'+check_md)


if __name__=='__main__':
    main()
