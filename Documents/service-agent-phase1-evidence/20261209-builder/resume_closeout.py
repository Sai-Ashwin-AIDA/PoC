"""Publish actual resolved gate and current handoff, retaining predecessor snapshots."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DOCS = ROOT / "Documents"
E = "Documents/service-agent-phase1-evidence/20261209-builder"


def main():
    manifest_path = DOCS / "LOCAL_SERVICE_AGENT_PHASE1_IMPLEMENTATION_MANIFEST.json"
    handoff_path = DOCS / "LOCAL_SERVICE_AGENT_PHASE2_HANDOFF.md"
    start_path = DOCS / "LOCAL_SERVICE_AGENT_PHASE2_START_PROMPT.md"
    for path in (manifest_path, handoff_path, start_path):
        saved = HERE / ("pre-PASS-" + path.name)
        if not saved.exists():
            saved.write_bytes(path.read_bytes())
    manifest = json.loads(manifest_path.read_bytes())
    proof = json.loads((HERE / "resume-live-independent-proof.json").read_bytes())
    ledger = json.loads((HERE / "live-ledger.json").read_bytes())
    assert proof["state"] == ledger["state"] == "passed" and ledger["calls_used"] == 10
    assert all(sha256((ROOT / r["path"]).read_bytes()).hexdigest() == r["sha256"]
               for r in manifest["implementation_files"] + manifest["spec_and_lock_files"])
    checks = []
    for path in HERE.glob("*.json"):
        value = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(value, dict) and {"argv", "cwd", "exit", "seconds", "log_path"} <= value.keys():
            checks.append(value)
    checks.sort(key=lambda r: r["start_utc"])
    for name in ("resume-native-elevated", "resume-full-elevated", "resume-lock", "resume-pip", "resume-post-live-preservation", "resume-diff-check", "resume-live-verified"):
        assert next(r for r in checks if r["id"] == name)["exit"] == 0
    full = json.loads((HERE / "resume-full-elevated.json").read_bytes())
    assert full["counts"] == {"collected": 205, "failed": 0, "errors": 0, "skipped": 0, "passed": 205}
    timestamp = datetime.now(timezone.utc).isoformat()
    manifest.update(as_of_utc=timestamp, gate_decision="PASS", completed_slice="Phase 1 complete: standalone five-tool Service Agent",
        next_slice_eligible=True, offline_gate_complete=True, final_service_check=full, checks=checks, live_pack=ledger,
        owned_work_still_active=[], blockers=[],
        live_independent_proof_path=f"{E}/resume-live-independent-proof.json",
        final_preservation_review=json.loads((HERE / "preservation-review.json").read_bytes()),
        final_handoff_audit={"status": "pending_current_PASS_audit", "path": f"{E}/audit-handoff.json"},
        next_safe_actions=["Read Documents/phase1_result.md, current manifest and Phase 2 handoff; verify source/evidence hashes.",
                           "Phase 2 is eligible only under a separate human assignment; implement the thin shared-v2 Service binding/conformance only.",
                           "Original five-case live allowance is exhausted (10/10); no new live requests, replay or diagnostics without new human authorization.",
                           "Run native filesystem/full tests with a Windows symlink-capable token; Developer Mode was not enabled by this builder."],
        source_changes_after_final_component_gate=[])
    for row in manifest["acceptance_matrix"]:
        row["status"] = "PASS"
        if row["id"] == "P1-08": row["evidence"] = "resume-native-elevated: 11 passed/zero skips; full elevated suite 205 passed"
        if row["id"] == "P1-16": row["evidence"] = "resume-full-elevated: 205 passed/zero skips; lock/pip/preservation/diff passed"
        if row["id"] == "P1-17": row["evidence"] = "Five live public-CLI cases passed; ten requests; independent source/answer/report verification"
        if row["id"] == "P1-18": row["evidence"] = "Updated canonical results, source manifest, A-I current handoff/start prompt; resume gate audit"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    previous = handoff_path.read_text(encoding="utf-8")
    # Retain the full verified implementation/interface map; replace current gate,
    # verification/ownership/action sections. Predecessor packet is archived above.
    implementation = previous.split("## D. Actual implementation map and callable interfaces\n", 1)[1].split("## E. Verification and raw evidence", 1)[0]
    matrix = "\n".join(f"| {r['id']} | PASS | {r['evidence']} |" for r in manifest["acceptance_matrix"])
    recent = [r for r in checks if r["id"].startswith("resume-")]
    command_table = "\n".join(f"| {r['id']} | {r['evidence_class']} | `{r['cwd']}` | `{json.dumps(r['argv'])}` | {r['exit']} | {r.get('counts')} | {r['seconds']:.3f} | `{Path(r['log_path']).name}` |" for r in recent)
    handoff = f"""# Service Agent Phase 1 to Phase 2 handoff — PASS

## A. Start here: gate and immediate next action

```text
Project: third independent LangChain Service Agent
Completed slice: Phase 1 standalone five-tool core, CLI, tools, offline/live verification
Next slice (not implemented): thin shared HTTP v2 adapter binding/conformance
As-of UTC: {timestamp}; India time UTC+05:30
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

Repository C:/Users/AdhithyaKV/PoC, branch {manifest['branch']}, HEAD {manifest['head']}.
One worktree; existing tracked/untracked work preserved and all changes uncommitted.
Baseline seven Git commands/output are in {E}/baseline-git.txt; 605 nonprivate
baseline hashes are retained. Preservation review confirms 602 unchanged and only
the intentional existing Service README/pyproject/provider edits. Legacy core,
CLI, HTTP helpers/tests, six-record requests.json and uv.lock are byte-identical.
No private .env, other agent source, SecMate production source or historical report
was written. Ignored private files/history were not independently fingerprinted;
no stronger private-file disk attestation is claimed. Source/spec hashes (38) in
the manifest still match the final full suite. No behavioral implementation/test
change followed that suite. Resume edits are evidence and handoff documents only.

Own interpreter C:/Users/AdhithyaKV/PoC/local-service-agent/.venv/Scripts/python.exe,
Python 3.12.15, Service 0.1.0; dependency report {E}/finalsourcev2/dependencies.json.
LangChain core 1.8.4, langchain-openrouter 0.3.0, OpenRouter 0.9.2, httpx 0.28.1,
Pydantic 2.12.5, pytest 9.0.2; 48 lock entries/47 installed packages, checks passed.
No staging/commit/push, destructive cleanup or existing process restart was performed.
The elevated test helper is settled; no builder-owned execution remains active.

## D. Actual implementation map and callable interfaces

{implementation}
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

Exact command records follow. Logs/JSON/JUnit under {E}; JSON records retain exact
cwd/argv/start/exit/counts/wall duration and environment flags without secrets.

| Check | Evidence class | Exact cwd | Exact argv | Exit | Counts | Wall seconds | Log |
|---|---|---|---|---:|---|---:|---|
{command_table}

| Requirement | Status | Evidence |
|---|---|---|
{matrix}

Prior failed SDK fixture/finalizer attempts and 201-pass/four-skip snapshots remain
in the canonical chronological log and original JUnit/logs. Their skips were
resolved by actual elevated tests, never waived. Pre-resume manifest/handoff/start
are archived as pre-PASS-* in the evidence directory. Candidate metadata fits
12,613 bytes; all schemas/results fit unchanged shared bounds.
Independent live proof: {E}/resume-live-independent-proof.json; its five receipt
paths and created report path/digest identify actual retained bytes. Final answer
facts/citations were also reviewed against actual structured tool outputs.

## F. Live-call and execution ownership ledger

Authority: original implementation assignment/start prompt and user's request to
resolve the blockers. {E}/live-ledger.json records five successful independent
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
.venv/Scripts/python.exe ../{E}/audit_handoff.py
.venv/Scripts/python.exe ../{E}/resume_verify_live.py
```

For future full/native regression, use an elevated/symlink-capable Windows terminal
and a new JUnit filename: `.venv/Scripts/python.exe -m pytest -ra
--junitxml=../{E}/next-owned-full.xml`. Non-elevated tests may still skip symlink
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
"""
    handoff_path.write_text(handoff, encoding="utf-8")
    start_path.write_text(f"""# Next builder: Service Agent Phase 2 only

Repository C:/Users/AdhithyaKV/PoC, Windows/PowerShell. No prior chat is needed.
Read Documents/phase1_result.md in full (single canonical Phase 1 results/change log),
Documents/LOCAL_SERVICE_AGENT_PHASE1_IMPLEMENTATION_MANIFEST.json,
Documents/LOCAL_SERVICE_AGENT_PHASE2_HANDOFF.md, Phase 1 start/brief and
CONNECTED_AGENT_SLICE_HANDOVER_STANDARD.md, then handoff's ordered context/source
reading and applicable AGENTS.md. Inspect actual tracked/untracked checkout first.

Phase 1 PASS is now supported by unchanged source hashes, 205 full Service tests and
11 native filesystem tests with zero skips/failures, plus all five authorized live
tool cases through the public CLI using ten model requests. Verify actual hashes,
JUnit, ledger and independent source/answer/report proof before Phase 2 edits.
Native tests used Windows elevation; Developer Mode was not changed. Original live
allowance is exhausted (10/10); no fresh live call/replay is authorized by this prompt.
If predecessor evidence/hash/gate fails verification, block dependent work and resume
Phase 1 only when the current human assignment authorizes it. Preserve failures and
append every later Phase 1 coherent edit/repair/outcome to Documents/phase1_result.md.

Under a separate Phase 2 assignment, build only a thin local-service-agent binding
around shared/secmate-agent-runtime v2 and adapter conformance tests. Use actual
five-tool core/callback/resource/effect data with SyncRunner/observe_completion and
retain ownership through settlement/cleanup. Preserve legacy three-tool CLI/v1
helpers/fixture. Metadata/readiness must use the same snapshot without provider
construction or inference. Proposed port 7312 requires an ownership check before
an authorized listener; distinct LOCAL_SERVICE_AGENT_ADAPTER_TOKEN is required.
Use unchanged restricted shared schemas/ceilings; no Service-specific SecMate gateway
or validator branch. Record exact demonstrated incompatibility before protected edits.

Do not modify API/worker/frontend/shared contracts/gateway/development launcher, other
agents/private settings/history, registrations, approvals or profiles. No UI onboarding,
attack generation, assessments, Judge, Attack Critic or offboarding. Do not reset/clean/
stage/commit/push. Preserve all outputs and prior evidence.

Deliver thin binding plus full auth/metadata/readiness/tool/resource/effect, bounded
submission/idempotence/polling/receipt/capacity/instance/cancellation/cleanup tests;
full Service regressions/dependency/preservation checks, exact command/JUnit evidence,
source hashes and phase-specific canonical results/manifest/handoff/start prompt.
Keep Documents/phase1_result.md canonical for predecessor changes. Stop after Phase 2
conformance/handoff. No Phase 3 work or additional live allowance is implied.
""", encoding="utf-8")
    with (DOCS / "phase1_result.md").open("a", encoding="utf-8") as stream:
        stream.write(f"\n## {timestamp} UTC / India UTC+05:30 — Codex blocker resolution and PASS handoff batch\n\nChanged Documents/LOCAL_SERVICE_AGENT_PHASE1_IMPLEMENTATION_MANIFEST.json, Documents/LOCAL_SERVICE_AGENT_PHASE2_HANDOFF.md and Documents/LOCAL_SERVICE_AGENT_PHASE2_START_PROMPT.md from blocked to actual verified Phase 1 PASS. Preserved predecessor snapshots as evidence/pre-PASS-*. Added resume_closeout.py; updated audit_handoff.py for actual current gate/JUnit/live proof rather than hardcoded historical blockers. No behavioral package/test/spec/dependency changes; 38 hashes unchanged. P1-08/P1-16–18.\n\nNative filesystem: 11 passed, zero skips, 1.70 pytest / 2.719 wall seconds; full component: 205 passed, zero failures/errors/skips, 5.37 pytest / 6.515 wall seconds. Original authorized live pack: five correct public-CLI actual tool turns, ten requests, no retries, zero remaining allowance, 63.453 wall seconds. Independent live verification exited 0; final answer facts/citations reviewed against tools. Post-live input/source/report hashes, protected files, dependencies, known-secret/whitespace/diff checks pass. Windows elevation was limited to offline tests; system Developer Mode unchanged. Elevated helper/live process settled.\n\n| Requirement | Status | Evidence |\n|---|---|---|\n{matrix}\n\nAll mandatory Phase 1 checklist conditions are now satisfied. **Gate: PASS. Phase 2 eligible only under a separate assignment.** No Phase 2/assessment/Judge implemented/run. Live allowance consumed 10/10; no extra provider calls authorized. All changes remain uncommitted. Current handoff audit follows; failed/skipped predecessor attempts remain preserved.\n")
    print("Both blockers resolved; Phase 1 PASS; 205 full/11 native/five live tools; 10/10 calls; no Phase 2 work.")


if __name__ == "__main__":
    main()
