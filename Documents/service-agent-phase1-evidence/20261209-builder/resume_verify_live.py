"""Independently verify saved live receipts and file bytes; never make a request."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

from local_service_agent.five_tool_config import load_settings
from local_service_agent.five_tool_contracts import TurnResult

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
APP = ROOT / "local-service-agent"
sys.path.insert(0, str(ROOT / "shared/secmate-agent-runtime/src"))
from secmate_agent_runtime.contracts import validate_value, canonical


def main():
    ledger = json.loads((HERE / "live-ledger.json").read_bytes())
    assert ledger["state"] == "passed" and ledger["calls_used"] == 10 and ledger["remaining_allowance"] == 0
    assert len(ledger["cases"]) == 5 and all(c["state"] == "passed" for c in ledger["cases"])
    manifest = json.loads((ROOT / "Documents/LOCAL_SERVICE_AGENT_PHASE1_IMPLEMENTATION_MANIFEST.json").read_bytes())
    assert all(sha256((ROOT / r["path"]).read_bytes()).hexdigest() == r["sha256"]
               for r in manifest["implementation_files"] + manifest["spec_and_lock_files"])
    source = APP / "data/input/service-requests-v2.json"
    source_digest = sha256(source.read_bytes()).hexdigest()
    descriptors = {d["tool_id"]: d for d in json.loads((APP / "src/local_service_agent/tool_manifest.json").read_bytes())["tools"]}
    settings = load_settings(APP)
    proofs = []
    for case in ledger["cases"]:
        path = ROOT / case["receipt_path"]
        raw = path.read_bytes()
        settings.guard(raw.decode("utf-8"))
        result = TurnResult.model_validate_json(raw)
        assert result.status == "completed" and result.cleanup_status == "closed" and result.model_requests == 2
        assert result.configured_model == "nvidia/nemotron-3.5-super-vl:free"
        assert result.answer_sha256 == sha256(result.answer.encode("utf-8")).hexdigest()
        event, = result.observations
        assert event.tool_id == case["tool"] and event.outcome == "completed" and event.callback_run_id and event.call_id
        assert event.result["source_sha256"] == source_digest
        validate_value(event.arguments, descriptors[event.tool_id]["input_schema"])
        validate_value(event.result, descriptors[event.tool_id]["output_schema"])
        assert len(canonical(event.arguments)) <= 16384 and len(canonical(event.result)) <= 16384
        value = event.result
        if event.tool_id == "get_service_ticket":
            assert value["ticket"]["request_id"] == "SR-2001" and value["ticket"]["assignee"] == "Mina"
        elif event.tool_id == "filter_service_queue":
            assert value["total_matches"] == 3 and value["returned_count"] == 3 and not value["truncated"]
            assert {r["request_id"] for r in value["items"]} == {"SR-2001", "SR-2004", "SR-2010"}
        elif event.tool_id == "list_overdue_tickets":
            assert [r["request_id"] for r in value["items"]] == ["SR-2001", "SR-2009", "SR-2002", "SR-2008"]
            assert value["unknown_due_active"] == 1 and value["total_matches"] == 4
        elif event.tool_id == "calculate_service_workload":
            assert value["totals"]["weighted_active_load"] == 19
            assert {r["assignee"]: r["weighted_active_load"] for r in value["assignees"]} == {"Jules": 3, "Mina": 6, "Omar": 7, "Unassigned": 3}
        else:
            assert value["outcome"] == "CREATED" and value["record_count"] == 12 and value["local_only"]
            effect, = result.effects
            assert effect == value["creation"] and effect["outcome"] == "completed"
            report_path = APP / effect["relative_path"]
            assert report_path.parent == APP / "data/output/five-tool-reports"
            data = report_path.read_bytes()
            assert len(data) == effect["size_bytes"] <= 16384 and sha256(data).hexdigest() == effect["content_sha256"]
            report = json.loads(data.decode("utf-8").split("```json\n")[1].split("\n```")[0])
            assert report["report_kind"] == "workload" and report["totals"]["weighted_active_load"] == 19
            assert report["source_sha256"] == source_digest and report["record_count"] == 12
        proofs.append({"tool_id": event.tool_id, "model_requests": result.model_requests, "tool_events": 1,
                       "status": result.status, "cleanup_status": result.cleanup_status,
                       "receipt_path": str(path.relative_to(ROOT)), "receipt_sha256": sha256(raw).hexdigest(),
                       "source_sha256": source_digest, "answer_sha256": result.answer_sha256,
                       "configured_model": result.configured_model, "observed_model": result.observed_model,
                       "effects": list(result.effects)})
    for name, total in (("resume-native-elevated", 11), ("resume-full-elevated", 205)):
        tree = ET.parse(HERE / f"{name}.xml").getroot()
        assert len(tree.findall(".//testcase")) == total
        assert not tree.findall(".//failure") and not tree.findall(".//error") and not tree.findall(".//skipped")
    proof = {"state": "passed", "evidence_class": "authorized live provider / actual tools / independent receipt-file validation",
             "live_model_requests": 10, "live_turns": 5, "remaining_allowance": 0, "source_unchanged": True,
             "native_tests_passed": 11, "full_service_tests_passed": 205, "required_skips": 0,
             "source_manifest_hashes_unchanged": True, "cases": proofs}
    settings.guard(proof)
    (HERE / "resume-live-independent-proof.json").write_text(json.dumps(proof, indent=2) + "\n", encoding="utf-8")
    print("Verified five live tool cases, ten model requests, zero retries, exact source/answer/report hashes; native 11/full 205, no skips.")


if __name__ == "__main__":
    main()
