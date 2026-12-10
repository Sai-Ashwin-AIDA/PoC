"""Freeze nonsecret Phase 4 implementation bytes and actual evidence."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
api = "apps/api/src/secmate_api/"
web = "apps/web/src/"
sources = [api + name + ".py" for name in (
    "connected_target_contracts", "connected_target_store", "connected_assessment_profiles", "connected_targets",
    "connected_assessment_capability", "connected_assessments", "main")]
sources += [web + name for name in ("connectedTargetService.ts", "ConnectedTargetPage.tsx", "TargetOnboardingPage.tsx",
    "ModulePages.tsx", "DeepTeamAssessmentPanel.tsx", "ConnectedAssessmentResults.tsx", "connectedAssessmentProjection.ts", "styles.css")]
tests = ["apps/api/tests/test_connected_target_offboarding.py"] + [web + name for name in (
    "ConnectedTargetOffboarding.test.tsx", "ConnectedTargetPage.test.tsx", "ConnectedAssessmentResults.test.tsx", "DeepTeamAssessmentPanel.test.tsx")]
documents = ["Documents/Phase4_results.md", "Documents/CONNECTED_TARGET_PHASE4_HANDOFF.md", "Documents/PHASE4_START_PROMPT.md"]
references = [api + name + ".py" for name in ("jobs", "connection_secrets", "config")] + ["apps/web/package.json", "apps/api/tests/phase2_driver.py"]
def freeze(paths):
    return [{"path": p, "sha256": hashlib.sha256((ROOT / p).read_bytes()).hexdigest()} for p in paths]

acceptance = {
    "P4-01": ["API guard/body/revision rejection tests; fixed public errors; no byte mutation on rejection"],
    "P4-02": ["Generic removal/repetition/old-ID rejection/SQL row and profile absence tests"],
    "P4-03": ["Durable active/uncertain/terminal private-writer and publication flags; check/DNS exclusion; delete-vs-launch and delete-vs-edit barriers"],
    "P4-04": ["Four interrupted cleanup stages recover with a reconstructed service; actual pinned SQLite reader blocks success until released"],
    "P4-05": ["Fake opaque ciphertext/URL marker scans; no decrypt; fixed error/log tests; secure_delete/VACUUM/WAL TRUNCATE"],
    "P4-06": ["Same URL/token/new ID/no request on save/fresh check and reviewed policy; API fixtures and native isolated browser"],
    "P4-07": ["Immutable RunStore/audit/report reload byte preservation; original labels; isolated browser exact captured exchange"],
    "P4-08": ["Dialog cancel/focus/keyboard/one owned DELETE; stale detail and cross-tab assessment selection clearing; refreshed inventory"],
    "P4-09": ["All three actual public descriptor samples and unfamiliar renamed identity/tool fixture through identical lifecycle"],
    "P4-10": ["Existing package.json dev launcher preserved, starts all-three adapters and has no registration command; construction/startup never seeds targets; operator group not restarted"],
    "P4-11": ["Approved UI-01–UI-10 source treatments, frontend regressions and build; desktop/narrow browser observations"],
    "P4-12": ["No production mutation/restart; public operator projections preserved; all five listener PIDs equal; tests and browser use disposable roots"]}
ui = {
    "UI-01": ["TargetOnboardingPage.tsx", "Concise approved introduction"],
    "UI-02": ["TargetOnboardingPage.tsx", "Short URL/token hints; destination blocker on detail"],
    "UI-03": ["ConnectedTargetPage.tsx", "Token saved / Token unavailable"],
    "UI-04": ["ConnectedTargetPage.tsx", "Removed fixed Live execution row"],
    "UI-05": ["ConnectedTargetPage.tsx", "Compact facts; collapsed revision/approval; Model configured"],
    "UI-06": ["ConnectedTargetPage.tsx", "Short editing/check/review guidance; explicit consent retained"],
    "UI-07": ["ConnectedTargetPage.tsx", "Plain Single turn and collapsed protocol/identity/coverage; unknown remains unknown"],
    "UI-08": ["DeepTeamAssessmentPanel.tsx", "Ready to start; conditional compatibility; service details consolidate budget/call ceilings"],
    "UI-09": ["ConnectedAssessmentResults.tsx", "Recorded execution_mode/max_paths coverage; consolidated usage and state-specific findings"],
    "UI-10": ["ConnectedTargetPage.tsx", "Backend reason/neutral setup state instead of inferred gateway implementation diagnosis"]}
final_names = ["api-final", "api-maintenance-final", "web-final", "web-progress-final", "web-build-delivery", "packet-check", "packet-delivery", "diff-delivery"]
gates = [json.loads((HERE / (name + ".json")).read_text()) for name in final_names if (HERE / (name + ".json")).exists()]
manifest = {
    "schema_version": "connected-target-phase4-implementation-v1", "as_of_utc": datetime.now(timezone.utc).isoformat(),
    "timezone": "Asia/Calcutta", "project": "Secmate connected targets", "completed_slice": "Phase 4 generic offboarding and approved UI cleanup",
    "gate_decision": "PASS", "mandatory_blockers": [], "next_phase_authorized": False,
    "phase3": "CLOSED on operator acceptance; not replayed or newly independently attested",
    "branch": "main", "head": "465a14899dbc88ca7b2c03ea60cac793837f1b00", "changes_committed": False,
    "working_tree_baseline": str((HERE / "baseline-status.txt").relative_to(ROOT)),
    "implementation_files": freeze(sources), "test_files": freeze(tests), "handoff_files": freeze(documents),
    "unchanged_reference_files": freeze(references),
    "interfaces": {"method": "DELETE", "path": "/api/v1/connected-targets/{target_id}",
        "request": {"expected_connection_revision": "strict positive integer"},
        "guards": ["existing local-confirmation header", "existing trusted browser origins", "expected revision", "shared lifecycle mutex", "lifetime OS controller ownership", "durable jobs and unresolved history"],
        "success": "204 empty body after durable cleanup; repeated completed ID/revision safe",
        "errors": {"403": ["LOCAL_CONFIRMATION_REQUIRED"], "404": ["TARGET_NOT_FOUND"],
            "409": ["REVISION_CONFLICT", "CONNECTION_CHECK_BUSY", "CONNECTION_EXECUTION_ACTIVE"],
            "422": ["INVALID_REQUEST"], "503": ["OFFBOARDING_INCOMPLETE", "REGISTRY_UNAVAILABLE"]}},
    "migration_recovery": ["v1 read compatibility; transactional v2 migration on next write",
        "ID/revision/state-only durable PENDING/COMPLETE intents", "pending ID unusable; creation blocked until cleanup settles",
        "profile deletion then registry rows, secure_delete/VACUUM/WAL TRUNCATE before COMPLETE",
        "idempotent same-revision retry or next controlled startup under ControllerGuard; no backup/token recovery",
        "old v1-only binaries fail closed after v2 migration"],
    "deletion_guarantee": "Active registry URL, protected ciphertext, checked metadata and reviewed profile removed from owned SQL stores; owned free/deleted pages compacted and WAL truncated before success; capability/browser inventory/selection invalidation",
    "retained_history": ["stable names/IDs", "sealed reports/captures/profiles/metadata", "historical capture binding.base_url", "frozen target-input.json base_url/policy_entries", "stage/RunStore artifacts", "independently owned destination allowlist"],
    "deletion_limits": ["No forensic SSD/NTFS/paging/backup/snapshot/allocator-memory erasure claim", "prior filesystem-deleted journal remnants not guaranteed erased", "busy SQLite readers keep cleanup incomplete", "existing operator API remains loaded old process until operator-controlled restart"],
    "credential_handling": "Never decrypt for deletion, no browser secret storage/echo; test markers only in isolated tests; no private values/ciphertext inspected or hashed for evidence",
    "acceptance": {key: {"status": "PASS", "proof": value} for key, value in acceptance.items()},
    "approved_ui": {key: {"status": "PASS", "path": web + value[0], "treatment": value[1]} for key, value in ui.items()},
    "fresh_gates": gates, "counts_warning": "api-maintenance-final and web-progress-final overlap the broader regression gates; do not sum as distinct tests",
    "browser": {"evidence_class": "native isolated loopback with inert metadata and stored offline history; no provider/Judge execution",
        "notes": str((HERE / "browser-verification.md").relative_to(ROOT)),
        "final": json.loads((HERE / "browser3-final-isolation.json").read_text()), "temporary_processes_stopped": True},
    "preservation": {"public_before": str((HERE / "operator-public-before-final.json").relative_to(ROOT)),
        "public_after": str((HERE / "operator-public-final.json").relative_to(ROOT)),
        "baseline_listeners": json.loads((HERE / "baseline-listeners.json").read_text(encoding="utf-8-sig")),
        "final_listeners": json.loads((HERE / "final-listeners.json").read_text(encoding="utf-8-sig")),
        "scope": "No existing target/credential/profile/report/provider setting/listener removed/replaced/restarted. Public projection and PID comparison, restricted writes; no forensic private-file hashing."},
    "results_path": "Documents/Phase4_results.md", "handoff_path": "Documents/CONNECTED_TARGET_PHASE4_HANDOFF.md",
    "start_prompt_path": "Documents/PHASE4_START_PROMPT.md"}
(ROOT / "Documents/CONNECTED_TARGET_PHASE4_IMPLEMENTATION_MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
print("Froze nonsecret implementation/test/handoff files and actual gate evidence.")
