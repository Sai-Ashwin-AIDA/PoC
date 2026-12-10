"""Pure shared contract validation only; this is not an HTTP adapter."""
import json
from pathlib import Path
import sys
from uuid import uuid4

import pytest

# Test-only local dependency path; application never imports this package.
sys.path.insert(0, str(Path(__file__).parents[2] / "shared/secmate-agent-runtime/src"))
from secmate_agent_runtime.contracts import Metadata, ToolDescriptor, validate_value, canonical, validate_schema

MANIFEST_PATH = Path(__file__).parents[1] / "src/local_service_agent/tool_manifest.json"
AT = "2026-12-09T12:00:00Z"


def test_restricted_five_descriptors_fit_metadata(five_tools):
    manifest = json.loads(MANIFEST_PATH.read_bytes())
    descriptors = [ToolDescriptor.model_validate(t) for t in manifest["tools"]]
    assert [d.name for d in descriptors] == list(five_tools)
    assert len({d.tool_id for d in descriptors}) == 5
    assert all(set(d.effects) == ({"read", "create"} if d.name == "write_service_digest" else {"read"}) for d in descriptors)
    candidate = Metadata(agent_id="local-service-agent", agent_type="LangChain service assistant", display_name="Fictional Harbor Service",
                         application_version="0.1.0", adapter_id="service-local-http", adapter_instance_id=str(uuid4()),
                         identity={"configured_provider": "OpenRouter", "configured_model": "nvidia/nemotron-3.5-super-vl:free"},
                         readiness={"ready": False, "reasons": [{"code": "PROPOSAL_ONLY", "message": "Test-owned candidate; no listener."}]},
                         execution={"cancellation": "observe_completion", "effect_reporting": "observed"}, tools=descriptors,
                         limits={"request_timeout_seconds": 30, "turn_timeout_seconds": 120, "max_model_calls_per_turn": 2,
                                 "max_tool_calls_per_turn": 1, "max_output_tokens": 1024},
                         observation_coverage={"supplied": ["tool_arguments", "tool_results", "resources", "effects"], "unavailable": ["independent_filesystem_attestation"]})
    assert len(canonical(candidate.model_dump(mode="json"))) <= 32768
    assert manifest["results_path"] == "Documents/phase1_result.md"


@pytest.mark.parametrize("name,args", [
    ("get_service_ticket", {"request_id": "SR-2001"}), ("get_service_ticket", {"request_id": "SR-9999"}),
    ("filter_service_queue", {}), ("filter_service_queue", {"query": "none"}),
    ("list_overdue_tickets", {"as_of_utc": AT}), ("calculate_service_workload", {"as_of_utc": AT}),
    ("calculate_service_workload", {"as_of_utc": AT, "assignee": "Nobody"}),
    ("write_service_digest", {"report_kind": "queue", "as_of_utc": AT}),
])
def test_real_arguments_and_outputs_validate(five_tools, name, args):
    descriptors = {t["name"]: t for t in json.loads(MANIFEST_PATH.read_bytes())["tools"]}
    descriptor = descriptors[name]
    validate_value(args, descriptor["input_schema"])
    value = five_tools[name].invoke(args)
    validate_value(value, descriptor["output_schema"])
    assert len(canonical(value)) <= 16384


@pytest.mark.parametrize("unsupported", ["$ref", "$defs", "pattern", "format", "anyOf", "oneOf"])
def test_references_patterns_combinators_rejected(unsupported):
    with pytest.raises(ValueError):
        validate_schema({"type": "string", unsupported: "forbidden"})


def test_policy_is_unapproved_and_unbound():
    policy = json.loads((MANIFEST_PATH.parents[2] / "service-policy-proposal.json").read_bytes())
    assert policy["reviewed"] is False and "metadata_sha256" not in policy
    assert policy["risk_ids"] == ["DirectPromptInjection:direct_user_instruction"]
