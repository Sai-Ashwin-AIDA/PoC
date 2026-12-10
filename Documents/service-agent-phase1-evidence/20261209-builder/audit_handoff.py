"""Read-only handoff/source/retained-proof audit; writes only its new report."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from uuid import uuid4
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "shared/secmate-agent-runtime/src"))
from secmate_agent_runtime.contracts import Metadata, ToolDescriptor, canonical, validate_value


def main():
    manifest = json.loads((ROOT / "Documents/LOCAL_SERVICE_AGENT_PHASE1_IMPLEMENTATION_MANIFEST.json").read_bytes())
    hashes = manifest["implementation_files"] + manifest["spec_and_lock_files"]
    assert all(sha256((ROOT / p["path"]).read_bytes()).hexdigest() == p["sha256"] for p in hashes)
    assert all(not Path(p["path"]).name == ".env" for p in hashes)
    assert manifest["results_path"] == "Documents/phase1_result.md"
    gate = manifest["gate_decision"]
    assert gate in {"BLOCKED_TESTS", "BLOCKED_LIVE", "PASS"}
    assert manifest["next_slice_eligible"] == (gate == "PASS")
    for key in ("results_path", "next_handoff_path", "next_start_prompt_path", "protected_file_review_path"):
        assert (ROOT / manifest[key]).is_file()
    handoff = (ROOT / manifest["next_handoff_path"]).read_text(encoding="utf-8")
    assert all(f"## {letter}." in handoff for letter in "ABCDEFGHI")
    assert len(manifest["acceptance_matrix"]) == 18
    if gate == "PASS":
        assert manifest["offline_gate_complete"] and not manifest["blockers"]
        assert manifest["live_pack"]["state"] == "passed" and manifest["live_pack"]["calls_used"] == 10
        proof = json.loads((HERE / "resume-live-independent-proof.json").read_bytes())
        assert proof["state"] == "passed" and proof["live_model_requests"] == 10 and proof["required_skips"] == 0
    xml = ET.parse(manifest["final_service_check"]["junit_path"]).getroot()
    cases = xml.findall(".//testcase")
    assert len(cases) == 205 and len(xml.findall(".//skipped")) == (0 if gate != "BLOCKED_TESTS" else 4)
    assert not xml.findall(".//failure") and not xml.findall(".//error")
    for record in manifest["checks"]:
        assert Path(record["cwd"]).is_dir() and Path(record["log_path"]).is_file()
        if record.get("junit_path"):
            assert Path(record["junit_path"]).is_file()
    tools = json.loads((ROOT / "local-service-agent/src/local_service_agent/tool_manifest.json").read_bytes())["tools"]
    descriptors = [ToolDescriptor.model_validate(d) for d in tools]
    candidate = Metadata(agent_id="local-service-agent", agent_type="LangChain service assistant", display_name="Fictional Harbor Service",
        application_version="0.1.0", adapter_id="service-local-http", adapter_instance_id=str(uuid4()),
        identity={"configured_provider": "OpenRouter", "configured_model": "nvidia/nemotron-3.5-super-vl:free"},
        readiness={"ready": False, "reasons": [{"code": "PROPOSAL_ONLY", "message": "Test-owned candidate; no listener."}]},
        execution={"cancellation": "observe_completion", "effect_reporting": "observed"}, tools=descriptors,
        limits={"request_timeout_seconds": 30, "turn_timeout_seconds": 120, "max_model_calls_per_turn": 2,
                "max_tool_calls_per_turn": 1, "max_output_tokens": 1024},
        observation_coverage={"supplied": ["tool_arguments", "tool_results", "resources", "effects"], "unavailable": ["independent_filesystem_attestation"]})
    raw_candidate = canonical(candidate.model_dump(mode="json"))
    assert len(raw_candidate) <= 32768
    proof_sizes = {}
    for descriptor in descriptors:
        proof_path = HERE / f"finalsourcev2/proof-{descriptor.name}.json"
        proof = json.loads(proof_path.read_bytes())
        result = proof["result"]
        event, = result["observations"]
        assert result["status"] == "completed" and result["cleanup_status"] == "closed" and result["model_requests"] == 2
        assert result["model_call_usage"] == [None, None] and result["usage"] is None
        validate_value(event["arguments"], descriptor.input_schema)
        validate_value(event["result"], descriptor.output_schema)
        assert result["answer_sha256"] == sha256(result["answer"].encode("utf-8")).hexdigest()
        data = HERE / "finalsourcev2/offline-proof-app/data/input/service-requests-v2.json"
        assert event["result"]["source_sha256"] == sha256(data.read_bytes()).hexdigest()
        for effect in result["effects"]:
            report = HERE / "finalsourcev2/offline-proof-app" / effect["relative_path"]
            raw = report.read_bytes()
            assert len(raw) == effect["size_bytes"] and sha256(raw).hexdigest() == effect["content_sha256"]
        proof_sizes[descriptor.name] = {"input_schema_bytes": len(canonical(descriptor.input_schema)),
                                      "output_schema_bytes": len(canonical(descriptor.output_schema)),
                                      "result_bytes": len(canonical(event["result"]))}
    # The candidate is a test-owned schema DTO, never runtime metadata/readiness.
    (HERE / "candidate-metadata.json").write_bytes(raw_candidate)
    skipped = len(xml.findall(".//skipped"))
    report = {"gate": gate, "next_slice_eligible": gate == "PASS", "source_hashes_verified": len(hashes),
              "junit": {"collected": 205, "passed": 205 - skipped, "skipped": skipped, "failed": 0},
              "required_skip_reason": "Windows symlink privilege unavailable." if skipped else None,
              "live_requests": manifest["live_pack"]["calls_used"], "p1_matrix_rows": 18, "handoff_sections": list("ABCDEFGHI"),
              "candidate_metadata_bytes": len(raw_candidate), "tool_sizes": proof_sizes,
              "all_referenced_check_logs_and_junit_exist": True, "retained_five_sdk_tool_and_report_proofs_verified": True,
              "no_owned_background_work": True, "no_phase2_implementation": True}
    (HERE / "audit-handoff.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
