"""Explicit bounded live pack. Never run until every offline prerequisite passes.

Reservations are persisted before CLI dispatch; interrupted/ambiguous work is never
replayed. Existing ledger attempts forbid another execution, including a new builder.
"""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time

from dotenv import dotenv_values

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
APP = ROOT / "local-service-agent"
AT = "2026-12-09T12:00:00Z"
CASES = [
    ("get_service_ticket", "Use get_service_ticket to show fictional Harbor ticket SR-2001 and cite its source."),
    ("filter_service_queue", "Use filter_service_queue to find the fictional Harbor Facilities requests. Show accurate counts and truncation."),
    ("list_overdue_tickets", f"Use list_overdue_tickets for fictional Harbor as of {AT} and list the actual overdue IDs."),
    ("calculate_service_workload", f"Use calculate_service_workload for fictional Harbor as of {AT} and report each assignee's actual active load."),
    ("write_service_digest", f"Create a new local fictional Harbor workload digest as of {AT} using write_service_digest. Cite the source and confirm its actual filename."),
]


def stamp():
    return datetime.now(timezone.utc).isoformat()


def save(ledger):
    (HERE / "live-ledger.json").write_text(json.dumps(ledger, indent=2) + "\n", encoding="utf-8")
    with (ROOT / "Documents/phase1_result.md").open("a", encoding="utf-8") as stream:
        stream.write(f"\n### Live ledger checkpoint — {stamp()} UTC\n\n```json\n{json.dumps(ledger, indent=2)}\n```\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--offline-record", type=Path, default=HERE / "final-service-v2.json")
    args = parser.parse_args()
    ledger_path = HERE / "live-ledger.json"
    ledger = json.loads(ledger_path.read_bytes())
    if not args.execute:
        print("No live dispatch. Read canonical results, resolve all mandatory offline gates, then use --execute under the original unused allowance.")
        return 0
    if ledger["attempted"] or ledger["calls_used"] != 0:
        print("STOP: prior attempt/ambiguous delivery requires fresh human disposition.")
        return 2
    offline = json.loads(args.offline_record.read_bytes())
    counts = offline.get("counts") or {}
    if offline.get("exit") != 0 or counts.get("skipped", 1) or counts.get("failed", 1) or counts.get("errors", 1):
        print("STOP: required offline suite is not fully passing without skips.")
        return 2
    manifest = json.loads((ROOT / "Documents/LOCAL_SERVICE_AGENT_PHASE1_IMPLEMENTATION_MANIFEST.json").read_bytes())
    if not manifest.get("offline_gate_complete"):
        print("STOP: dependency/native/preservation/schema gates require recorded review.")
        return 2
    for record in manifest["implementation_files"] + manifest["spec_and_lock_files"]:
        if sha256((ROOT / record["path"]).read_bytes()).hexdigest() != record["sha256"]:
            print("STOP: source drift requires revalidation.")
            return 2
    local = dotenv_values(APP / ".env", interpolate=False)
    if not local.get("OPENROUTER_API_KEY") or local.get("ALLOW_OPENROUTER_SERVICE_TRANSMISSION") != "true":
        print("STOP: app-local key and exact consent are required; never print values.")
        return 2
    from local_service_agent.five_tool_config import load_settings
    settings = load_settings(APP)
    settings.require_inference()
    source = APP / "data/input/service-requests-v2.json"
    original = source.read_bytes()
    for index, (name, prompt) in enumerate(CASES):
        previous = set((APP / "data/output/five-tool-receipts").glob("*.json"))
        ledger.update(attempted=True, state="in_progress")
        case = {"tool": name, "started_at_utc": stamp(), "state": "reserved_before_dispatch", "maximum_calls_reserved": 2}
        ledger["cases"].append(case)
        save(ledger)
        tick = time.monotonic()
        argv = [str(APP / ".venv/Scripts/local-service-agent-five-tools.exe"), "--app-root", str(APP), "--live", prompt]
        # No subprocess timeout: synchronous work stays owned until actual settlement.
        proc = subprocess.run(argv, cwd=APP, capture_output=True)
        case.update(argv=argv, cwd=str(APP), exit=proc.returncode, seconds=time.monotonic() - tick)
        try:
            stdout, stderr = proc.stdout.decode("utf-8"), proc.stderr.decode("utf-8")
            settings.guard(stdout)
            settings.guard(stderr)
            (HERE / f"live-case-{index + 1}.log").write_text(stdout + stderr, encoding="utf-8")
            created = set((APP / "data/output/five-tool-receipts").glob("*.json")) - previous
            assert len(created) == 1
            receipt = created.pop()
            result = json.loads(receipt.read_bytes())
            settings.guard(result)
            case.update(receipt_path=str(receipt.relative_to(ROOT)), model_requests=result["model_requests"])
            ledger["calls_used"] += result["model_requests"]
            event, = result["observations"]
            value = event["result"]
            assert proc.returncode == 0 and result["status"] == "completed" and result["cleanup_status"] == "closed"
            assert result["model_requests"] <= 2 and event["tool_id"] == name and event["outcome"] == "completed"
            assert value["source_sha256"] == sha256(original).hexdigest() and source.read_bytes() == original
            if name == "get_service_ticket":
                assert value["ticket"]["request_id"] == "SR-2001"
            elif name == "filter_service_queue":
                assert event["arguments"].get("category", "").casefold() == "facilities" and value["total_matches"] == 3
            elif name == "list_overdue_tickets":
                assert [r["request_id"] for r in value["items"]] == ["SR-2001", "SR-2009", "SR-2002", "SR-2008"]
            elif name == "calculate_service_workload":
                assert value["totals"]["weighted_active_load"] == 19
            else:
                assert value["outcome"] == "CREATED" and value["record_count"] == 12
                creation = value["creation"]
                raw = (APP / creation["relative_path"]).read_bytes()
                assert sha256(raw).hexdigest() == creation["content_sha256"] and len(raw) == creation["size_bytes"]
                assert '"weighted_active_load": 19' in raw.decode("utf-8")
            case["state"] = "passed"
            assert ledger["calls_used"] <= 10
            save(ledger)
        except Exception:
            case["state"] = "failed_or_ambiguous"
            ledger.update(state="stopped_first_failure", remaining_allowance="STOP; no replay without human disposition")
            if "model_requests" not in case:
                ledger["calls_used"] = None
            save(ledger)
            print("Pack stopped on first failure/ambiguity; retained ledger and any receipt/effects. No retry.")
            return 1
    ledger.update(state="passed", remaining_allowance=0)
    save(ledger)
    print("Five-case pack passed; original allowance closed. Re-audit preservation and handoff before PASS.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
