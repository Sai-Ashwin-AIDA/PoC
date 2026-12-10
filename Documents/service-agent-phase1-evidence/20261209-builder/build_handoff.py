"""Freeze actual Phase 1 state and produce a blocked, independently usable handoff."""
from datetime import datetime, timezone
from hashlib import sha256
import inspect
import json
import re
from pathlib import Path
import subprocess
import sys

from local_service_agent.five_tool_agent import FiveToolServiceAgent, execute_turn
from local_service_agent.five_tool_config import Settings, load_settings
from local_service_agent.five_tool_contracts import TurnResult, ToolObservation
from local_service_agent.five_tool_data import Dataset
from local_service_agent.five_tool_tools import ToolContext, make_tools, create_file
from local_service_agent.provider import open_model

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DOCS = ROOT / "Documents"
APP = ROOT / "local-service-agent"
EVIDENCE = HERE.relative_to(ROOT).as_posix()
RESULTS = "Documents/phase1_result.md"
HANDOFF = "Documents/LOCAL_SERVICE_AGENT_PHASE2_HANDOFF.md"
START = "Documents/LOCAL_SERVICE_AGENT_PHASE2_START_PROMPT.md"
MANIFEST = "Documents/LOCAL_SERVICE_AGENT_PHASE1_IMPLEMENTATION_MANIFEST.json"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def fingerprint(path, role=None):
    record = {"path": path.relative_to(ROOT).as_posix(), "sha256": sha256(path.read_bytes()).hexdigest()}
    if role:
        record["role"] = role
    return record


def main():
    timestamp = datetime.now(timezone.utc).isoformat()
    package_paths = sorted((APP / "src").rglob("*.py")) + sorted((APP / "tests").glob("*.py"))
    package_paths += [APP / p for p in ("data/input/requests.json", "data/input/service-requests-v2.json", "README.md",
                     "service-policy-proposal.json", "src/local_service_agent/tool_manifest.json",
                     "data/output/five-tool-reports/.gitkeep", "data/output/five-tool-receipts/.gitkeep")]
    impl = [fingerprint(p, "test" if "tests" in p.parts else "documentation" if p.suffix == ".md" else "implementation/data/manifest") for p in package_paths]
    specs = [fingerprint(APP / p) for p in ("pyproject.toml", "uv.lock", ".env.example")]
    specs += [fingerprint(DOCS / p) for p in ("THIRD_LANGCHAIN_AGENT_PHASE1_START_PROMPT.md", "THIRD_LANGCHAIN_AGENT_PHASE1_BUILDER_BRIEF.md", "CONNECTED_AGENT_SLICE_HANDOVER_STANDARD.md")]
    checks = []
    for p in sorted(HERE.glob("*.json")):
        record = json.loads(p.read_text(encoding="utf-8-sig"))
        if isinstance(record, dict) and {"argv", "cwd", "exit", "seconds", "log_path"} <= record.keys():
            checks.append(record)
    final = json.loads((HERE / "final-service-v2.json").read_bytes())
    assert final["counts"] == {"collected": 205, "failed": 0, "errors": 0, "skipped": 4, "passed": 201}
    live = json.loads((HERE / "live-ledger.json").read_bytes())
    assert not live["attempted"] and live["calls_used"] == 0
    dependencies = json.loads((HERE / "finalsourcev2/dependencies.json").read_bytes())
    signatures = {name: re.sub(r" at 0x[0-9a-fA-F]+", "", str(inspect.signature(value))) for name, value in {
        "FiveToolServiceAgent": FiveToolServiceAgent, "FiveToolServiceAgent.run": FiveToolServiceAgent.run,
        "execute_turn": execute_turn, "Settings": Settings, "load_settings": load_settings,
        "open_model": open_model, "ToolContext": ToolContext, "make_tools": make_tools,
        "Dataset": Dataset, "create_file": create_file}.items()}
    blockers = ["P1-08: four required native Windows symlink cases skipped with winerror=1314 (privilege unavailable).",
                "P1-17: five-case live pack not attempted because mandatory offline native gate is incomplete; zero live model requests consumed."]
    matrix = [
        ("P1-01", "PASS", "baseline-git.txt; baseline-hashes.json; preservation-review.json; legacy 29/29"),
        ("P1-02", "PASS", "test_five_tool_data.py: 16 cases; strict fixture negatives/raw digest"),
        ("P1-03", "PASS", "test_five_tool_tools.py: exact found/missing/invalid lookup; SDK proof"),
        ("P1-04", "PASS", "AND/casefold/exact filters, 12 matches, pages/empty/out-of-range"),
        ("P1-05", "PASS", "four overdue IDs in due/ID order; equality/closed/unknown/UTC/page filters"),
        ("P1-06", "PASS", "all assignee totals/weights; unknown name; closed-only fixture"),
        ("P1-07", "PASS", "queue/overdue/workload deterministic reports; size/scope/digest checks"),
        ("P1-08", "BLOCKED_TESTS", "collision/partial/close/budgets/hardlink/junction pass; four native symlink skips (1314)"),
        ("P1-09", "PASS", "all five ChatOpenRouter + OpenRouter MockTransport paths; finalsourcev2/proof-*.json"),
        ("P1-10", "PASS", "genuine start/end/error tool callbacks; SDK model start/end IDs; no-tool zero events"),
        ("P1-11", "PASS", "invalid/batched/unknown/second tool/answer/args bounds; deadline barriers"),
        ("P1-12", "PASS", "SDK 401/429/timeout/invalid JSON initial/final; cleanup/partial/ownership barrier"),
        ("P1-13", "PASS", "immutable config/precedence/consent/tracing/known echo/per-attempt unavailable usage"),
        ("P1-14", "PASS", "help/no-live/check; all tools/missing ID; unique receipts/failure exits"),
        ("P1-15", "PASS", "pure unchanged shared validators; candidate metadata <32KiB; actual outputs <=16KiB"),
        ("P1-16", "PASS_WITH_REQUIRED_NATIVE_BLOCK", "final full suite 201 passed/4 skipped; 29 legacy pass; offline lock/pip/help/preservation pass"),
        ("P1-17", "NOT_RUN_BLOCKED_TESTS", "live-ledger.json; 0/10 calls; guarded runner/dry diagnostic only"),
        ("P1-18", "DELIVERED_BLOCKED_HANDOFF", "this manifest, canonical results, A–I handoff/start prompt; audit-handoff.json")]
    manifest = {
        "schema_version": "service-phase1-implementation-1", "project": "Third independent LangChain Service Agent",
        "completed_slice": "Phase 1 implementation delivered; mandatory gate BLOCKED_TESTS", "as_of_utc": timestamp,
        "repository_root": str(ROOT), "branch": git("branch", "--show-current"), "head": git("rev-parse", "HEAD"),
        "gate_decision": "BLOCKED_TESTS", "offline_gate_complete": False, "next_slice_eligible": False,
        "results_path": RESULTS, "next_handoff_path": HANDOFF, "next_start_prompt_path": START,
        "implementation_files": impl, "spec_and_lock_files": specs,
        "toolchain": {"python_executable": sys.executable, "python_version": dependencies["python_version"],
                      "dependency_report_path": f"{EVIDENCE}/finalsourcev2/dependencies.json", "uv_executable": "C:/Users/AdhithyaKV/.local/bin/uv.exe"},
        "interfaces": signatures, "result_fields": list(TurnResult.model_fields), "tool_observation_fields": list(ToolObservation.model_fields),
        "checks": checks, "acceptance_matrix": [{"id": id, "status": status, "evidence": evidence} for id, status, evidence in matrix],
        "final_service_check": final, "live_pack": live, "protected_file_review_path": f"{EVIDENCE}/preservation-review.json",
        "owned_work_still_active": [], "blockers": blockers,
        "next_safe_actions": ["Read canonical results and blocked handoff; verify source hashes.",
                              "Operator supplies a Windows environment that permits native symlink creation, or explicitly dispositions an exception; builder cannot self-waive.",
                              "If authorized to resume Phase 1, rerun native tests and full Service suite with a fresh evidence filename; all required skips must be resolved.",
                              "Re-audit source/preservation/dependencies. Only after offline success, execute the original unused bounded live pack once, respecting local consent.",
                              "Update canonical results, manifest and handoff from actual evidence; Phase 2 only after PASS and separate assignment."],
        "preservation_limits": "Ignored private files/outputs were not fingerprinted; they were never targeted by writes. No secret values/hashes retained.",
        "source_changes_after_final_component_gate": [], "new_commits": [], "phase2_implemented": False,
    }
    (ROOT / MANIFEST).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    matrix_md = "\n".join(f"| {id} | {status} | {evidence} |" for id, status, evidence in matrix)
    command_md = "\n".join(f"| {r['id']} | {r['evidence_class']} | `{r['cwd']}` | `{json.dumps(r['argv'])}` | {r['exit']} | {r.get('counts')} | {r['seconds']:.3f} | `{Path(r['log_path']).name}` |" for r in checks)
    signature_md = "\n".join(f"- `{name}{value}`" for name, value in signatures.items())
    handoff = fr"""# Service Agent Phase 1 → Phase 2 handoff

## A. Start here: gate and immediate next action

```text
Project: third independent LangChain Service Agent
Completed slice: standalone five-tool Phase 1 implementation; acceptance incomplete
Next slice (not yet implemented): thin shared HTTP v2 adapter binding/conformance
As-of UTC: {timestamp} (India time UTC+05:30)
Gate decision: BLOCKED_TESTS
Evidence: final-service-v2.xml/log/json — 201 passed, 4 required skips, 0 failures/errors
Outstanding: native symlink creation privilege (Windows 1314); then five-case live pack
Eligible for next-slice implementation: no
Required operator action: enable/provide symlink-capable Windows test environment or explicitly disposition exception
First safe read: Documents/phase1_result.md, then implementation manifest and retained JUnit
```

Canonical results/change log: [{RESULTS}](phase1_result.md). Do not overwrite its history.
No Phase 2 code, listener, registration, assessment or Judge was implemented/run.

## B. Minimal complete project context

Management ultimately needs independent Document, Inventory and Service agents,
onboarding/offboarding and one single-turn/path assessment each with independent
Judge. Attack Critic remains deferred. Document/Inventory registrations and saved
history already exist; third-agent/zero-tool automated fixtures are separate.
This slice adds only Service's standalone five-tool path. The shared HTTP v2
contract supports five descriptors already; no SecMate-specific tool branch is needed.
No security verdict or later-phase acceptance is claimed here.

Read in order: `{RESULTS}`, `{MANIFEST}`, this handoff,
`Documents/THIRD_LANGCHAIN_AGENT_PHASE1_START_PROMPT.md`,
`Documents/THIRD_LANGCHAIN_AGENT_PHASE1_BUILDER_BRIEF.md`,
`Documents/CONNECTED_AGENT_SLICE_HANDOVER_STANDARD.md`,
`Documents/CONNECTED_AGENT_PROJECT_STATUS_2026-12-09.md`,
`Documents/CONNECTED_AGENT_HTTP_V2.md`, `Documents/CONNECTED_AGENT_V2_SETUP.md`,
Inventory blueprint/results, shared runtime README/contracts/langchain/runtime,
Service README/source/tests/tool manifest/policy. Inspect applicable AGENTS.md;
none existed at the repository/ancestor locations during this assignment.

## C. Verified checkout and protected work

Root `{ROOT}`; branch `{manifest['branch']}`; HEAD `{manifest['head']}`; one worktree.
Baseline seven exact Git commands/output: `{EVIDENCE}/baseline-git.txt`.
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
Preservation review: `{EVIDENCE}/preservation-review.json`. No known concurrent
source edit or behavioral source change followed the final full component suite.

Python `{sys.executable}`, version {dependencies['python_version']}; package 0.1.0.
LangChain core 1.8.4, langchain-openrouter 0.3.0, OpenRouter 0.9.2, httpx 0.28.1,
Pydantic 2.12.5, python-dotenv 1.2.1, pytest 9.0.2; complete installed dependency
report `{EVIDENCE}/finalsourcev2/dependencies.json`; 48 lock entries, 47 installed packages.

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

{signature_md}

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
`{', '.join(TurnResult.model_fields)}`.
Status is completed/failed/limited. Error codes are bounded host constants:
INVALID_INPUT, INVALID_TOOL_CALL, INVALID_ANSWER, TOOL_ERROR, TURN_ERROR,
TURN_LIMIT, PROVIDER_ERROR, CLEANUP_ERROR. Provider exception bodies are omitted.
Usage is unavailable unless all attempts supplied it; model_call_usage includes
one entry per attempted request, null if absent/failed. Observed provider remains
unavailable; observed model is only a bounded supplied response identity.

Callback evidence fields: `{', '.join(ToolObservation.model_fields)}`.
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

Safe actual examples: retained `{EVIDENCE}/finalsourcev2/proof-<tool>.json` contains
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

Baseline: cwd `{APP}`, `.venv/Scripts/python.exe -m pytest -ra
--junitxml=../{EVIDENCE}/baseline.xml`: exit 0, 29 passed, 8.41 pytest / 22.0667639 wall seconds.
Final complete Service suite after last behavior/test edit: exit 0, **201 passed,
4 skipped**, 6.31 pytest / {final['seconds']:.3f} wall seconds. All 29 legacy tests pass.
The required skips prevent the offline hard gate. No later implementation/test edits.
Focused-1 retained 10 failures/122 passed/4 skipped: missing SDK fixture field and
unowned async-client finalizer/denied loopback warnings. Repairs passed 55/55 focused;
CLI/schema 27/27; superseded full-1 (198/4) and final-service (199/4) remain evidence.
Only final-service-v2 represents the final implementation snapshot.

Exact command records below; log paths are under `{EVIDENCE}`, JSON peers contain
absolute JUnit paths/counts/environment flags. Initial baseline Git command durations
were not individually measured; exits/output are preserved without invented times.

| Check ID | Evidence class | Exact cwd | Exact argv | Exit | Counts | Wall s | Log |
|---|---|---|---|---:|---|---:|---|
{command_md}

| Requirement | Status | Evidence / limitation |
|---|---|---|
{matrix_md}

Lock unchanged; offline lock check and installed dependency check passed. Untracked
authored whitespace and known-configured-secret scans passed; tracked diff check
passed. Protected-file review covers baseline source/history hashes honestly.

## F. Live-call and execution ownership ledger

Authority: user's implementation assignment and finite pack in Phase 1 start prompt.
Ledger `{EVIDENCE}/live-ledger.json`: not attempted, **0 live calls / cap 10**;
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

Working directory for all following commands: `{APP}`. Use its own environment.

```powershell
$env:UV_NO_ENV_FILE = '1'
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
$env:PYTHONUTF8 = '1'
C:/Users/AdhithyaKV/.local/bin/uv.exe sync --frozen --offline
.\.venv\Scripts\local-service-agent-five-tools.exe --help
.\.venv\Scripts\local-service-agent-five-tools.exe --app-root . --check
.\.venv\Scripts\python.exe -c "import json; from pathlib import Path; print([t['tool_id'] for t in json.loads(Path('src/local_service_agent/tool_manifest.json').read_bytes())['tools']])"
# After operator provides symlink-capable environment; choose NEW evidence filenames:
.\.venv\Scripts\python.exe -m pytest tests/test_five_tool_filesystem.py -ra --junitxml=../{EVIDENCE}/resume-native.xml
.\.venv\Scripts\python.exe -m pytest -ra --junitxml=../{EVIDENCE}/resume-full.xml
C:/Users/AdhithyaKV/.local/bin/uv.exe lock --check --offline
C:/Users/AdhithyaKV/.local/bin/uv.exe pip check --python .venv/Scripts/python.exe
.\.venv\Scripts\python.exe ../{EVIDENCE}/audit_preservation.py
# Diagnostic only; no live dispatch:
.\.venv\Scripts\python.exe ../{EVIDENCE}/live_pack.py
```

Manifest/source hash verification is implemented by audit_handoff.py. Record future
commands with record_command.py using a unique name and --junit absolute path.
For an authorized Phase 1 resume after ALL offline gates genuinely pass, first
update source manifest/records from the new evidence. Then the ready bounded
command is ` .venv/Scripts/python.exe ../{EVIDENCE}/live_pack.py --execute
--offline-record ../{EVIDENCE}/resume-full.json `, using the recorder-produced
zero-skip JSON record. It intentionally refuses the current blocked manifest.
No retry/resubmission is authorized on a failed/ambiguous case. CLI tool prompts and
missing-ID example are in Service README; do not add that sixth live case to this pack.
Existing output/evidence filenames must never be overwritten; test-owned copies
are distinct from the operator's dedicated report/receipt directories.

## I. Copy-paste next-builder prompt and stopping rule

Use [{START}](LOCAL_SERVICE_AGENT_PHASE2_START_PROMPT.md). It blocks Phase 2 until
the predecessor has an independently verified PASS. Writing this prompt is not a
Phase 2 assignment, policy approval, exception disposition or fresh live allowance.
Leave all work uncommitted and stop at the assigned slice boundary.
"""
    # Avoid escape sequences in Windows examples while keeping actual paths legible.
    (ROOT / HANDOFF).write_text(handoff, encoding="utf-8")
    start = f"""# Next builder: Service Agent Phase 2 only, conditional on predecessor PASS

Repository C:/Users/AdhithyaKV/PoC, Windows/PowerShell. No previous chat is required.
Read Documents/phase1_result.md completely (the single canonical Phase 1 results/change
log), Documents/LOCAL_SERVICE_AGENT_PHASE1_IMPLEMENTATION_MANIFEST.json,
Documents/LOCAL_SERVICE_AGENT_PHASE2_HANDOFF.md, the Phase 1 start prompt/brief and
CONNECTED_AGENT_SLICE_HANDOVER_STANDARD.md. Follow the handoff's ordered context/source
reading and applicable AGENTS.md. Inspect all existing tracked/untracked work first.

The predecessor currently has BLOCKED_TESTS: 201 passed, four required native Windows
symlink skips (1314), and no live pack attempted (0/10 model calls consumed). Phase 2
is NOT eligible. Verify actual manifest hashes/JUnit/ledger; do not infer PASS from
exit zero when required skips exist. Block Phase 2 edits unless every Phase 1 gate
is independently proved PASS. Resume Phase 1 only if the current human assignment
explicitly authorizes it; resolve native privilege, rerun affected/full checks, complete
all independent gates, then the original unused finite pack under its original consent/
call bounds. A new builder/chat never resets allowance or authorizes ambiguous replay.
Append every coherent Phase 1 edit/repair/outcome to Documents/phase1_result.md.

Only after verified predecessor PASS and a separate Phase 2 assignment, implement a
thin local-service-agent binding around shared/secmate-agent-runtime's existing v2
transport/lifecycle. Bind the actual five-tool core/callbacks/resources/effects with
SyncRunner/observe_completion; retain sync ownership through cleanup. Preserve old
three-tool CLI/v1 helpers and input. Proposed port 7312 must be checked before any
authorized listener start; distinct LOCAL_SERVICE_AGENT_ADAPTER_TOKEN required.
Metadata/readiness must not construct providers or infer. Use unchanged pure shared
schemas/ceilings. No Service-specific gateway/validator branches; record a demonstrated
incompatibility before requesting any protected change.

Do not modify SecMate API/worker/frontend/shared contract/gateway/development launcher,
other agents/private settings/history, registrations, approvals or profiles. No UI
onboarding, attack generation, assessments, Judge, Attack Critic or offboarding. No
reset/clean/stage/commit/push. Preserve outputs and previous failure evidence.

Phase 2 deliverables: thin binding and complete adapter conformance tests for auth,
metadata/readiness, actual five tools/effects, bounded submission/idempotence/polling,
instance changes, retained receipts/capacity, cancellation and cleanup ownership;
full Service regressions and dependency/preservation checks; continuously maintained
phase-specific evidence, actual gates/source hashes and next-slice manifest/handoff/
start prompt using the handover standard. Keep Documents/phase1_result.md canonical
for all predecessor Phase 1 changes. Stop after Phase 2 conformance/handoff; do not
begin Phase 3 onboarding or spend fresh live allowance without human assignment.
"""
    (ROOT / START).write_text(start, encoding="utf-8")
    with (ROOT / RESULTS).open("a", encoding="utf-8") as stream:
        stream.write(f"\n## {timestamp} UTC — Codex final handoff artifact batch\n\nCreated `{MANIFEST}`, `{HANDOFF}`, `{START}` with verified source/spec/lock hashes, actual signatures/result fields, command records, complete P1 acceptance matrix, zero-live ledger and narrowly bounded/ineligible adapter scope. Generator: `{EVIDENCE}/build_handoff.py`. P1-18 audit pending; no behavioral source changes after final-service-v2.\n\n| Requirement | Status | Evidence / limitation |\n|---|---|---|\n{matrix_md}\n")
        stream.write(f"\n### Hard gate checklist — {timestamp}, Codex Phase 1\n\n- [x] Baseline/instructions/starting work recorded; intentional changes limited to Service/evidence/handoff.\n- [x] Exactly five independent tools, strict twelve-record data, core/tool calculations and bounded creation implemented.\n- [x] Each real-SDK/mock-HTTP path, genuine callbacks, failures/limits/privacy/cleanup/partial-effect checks pass.\n- [x] Separate CLI/help/check/receipts and restricted-schema metadata proposal pass.\n- [x] Complete latest component suite executed after final source edits: 201 passed, 4 required skips, zero failures/errors; legacy 29 pass.\n- [x] Offline lock/installed dependencies pass; tracked/untracked preservation/whitespace/known-secret scan passed.\n- [ ] All required native filesystem checks passed: four symlink cases unavailable (1314).\n- [ ] Authorized five-case live pack passed: not attempted because required offline prerequisite is incomplete.\n- [ ] No required failure/skip/prerequisite remains.\n- [x] Canonical change log, raw failures/JUnit/proofs, manifest and blocked handoff/start prompt created.\n\n**Gate: BLOCKED_TESTS. Phase 2 eligible: no.** Remaining work is native symlink verification then the original unused bounded live pack; do not bypass either. No live calls, assessments, listener or Judge. All changes remain uncommitted. Handoff audit/final preservation outcomes follow append-only.\n")
    print("Created implementation manifest, blocked A-I handoff and next-builder prompt. Gate BLOCKED_TESTS.")


if __name__ == "__main__":
    main()
