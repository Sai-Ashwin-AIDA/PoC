"""Append final audited facts and index all completed safe command records."""
from datetime import datetime, timezone
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    manifest_path = ROOT / "Documents/LOCAL_SERVICE_AGENT_PHASE1_IMPLEMENTATION_MANIFEST.json"
    manifest = json.loads(manifest_path.read_bytes())
    records = []
    for path in sorted(HERE.glob("*.json")):
        record = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(record, dict) and {"argv", "cwd", "exit", "seconds", "log_path"} <= record.keys():
            records.append(record)
    audit = json.loads((HERE / "audit-handoff.json").read_bytes())
    preservation = json.loads((HERE / "preservation-review.json").read_bytes())
    manifest.update(checks=records, as_of_utc=datetime.now(timezone.utc).isoformat(),
        tool_manifest_path="local-service-agent/src/local_service_agent/tool_manifest.json",
        policy_proposal_path="local-service-agent/service-policy-proposal.json",
        final_handoff_audit_path=str((HERE / "audit-handoff.json").relative_to(ROOT)).replace("\\", "/"),
        candidate_metadata_bytes=audit["candidate_metadata_bytes"],
        limits={"available_tools": 5, "tool_calls_per_turn": 1, "model_requests_per_turn": 2,
                "message_characters": 4000, "answer_characters": 8000, "raw_dataset_bytes": 65536,
                "records": 250, "page_items": 8, "captured_arguments_and_result_bytes_each": 16384,
                "report_items": 12, "report_bytes": 16384, "receipt_bytes": 131072,
                "request_timeout_ms": 30000, "turn_dispatch_deadline_seconds": 120, "max_output_tokens": 1024},
        final_preservation_review=preservation, final_handoff_audit=audit)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    text = f"""

### Final audit addendum — {manifest['as_of_utc']} UTC / India UTC+05:30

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
"""
    handoff = ROOT / "Documents/LOCAL_SERVICE_AGENT_PHASE2_HANDOFF.md"
    with handoff.open("a", encoding="utf-8") as stream:
        stream.write(text)
    with (ROOT / "Documents/phase1_result.md").open("a", encoding="utf-8") as stream:
        stream.write(f"\n## {manifest['as_of_utc']} UTC — Codex final evidence/index batch\n\nChanged Documents/LOCAL_SERVICE_AGENT_PHASE1_IMPLEMENTATION_MANIFEST.json to index final completed command/audit/preservation records, enforced limits and schema/policy paths; appended final audited facts to Documents/LOCAL_SERVICE_AGENT_PHASE2_HANDOFF.md. Added evidence/finalize_record.py. P1-18. No package/test/dependency/input changes. Final generated evidence snapshot is finalsourcev2 (five proof JSONs, dependency report, summary, copied input and UUID workload digest); earlier snapshots retained.\n")
        stream.write(text)
    print("Final audited handoff/manifest/results updated. BLOCKED_TESTS; 201 passed, 4 required skips; 0 live calls; uncommitted.")


if __name__ == "__main__":
    main()
