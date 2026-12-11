"""Strict DTO/conformance only; no real native lifecycle/session claim."""

from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys

import pytest
from pydantic import ValidationError

from secmate_local_agent_adapter.session_contracts import (
    AdapterLimits, BranchingCapabilities, ChannelDeclaration, SessionCapabilities, WIRE_MODELS,
)
from secmate_api.local_agent_v2_validation import ContractSet, V2ContractError, digest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "local-agent-adapter"))
from v2_contract_vectors import fixtures, limits, capabilities


@pytest.mark.parametrize("case", fixtures()["cases"], ids=lambda value: value["name"])
def test_producer_and_independent_consumer_agree(case):
    model = WIRE_MODELS[case["name"]]
    assert model.model_validate(case["value"]).model_dump(mode="json") == case["value"]
    assert ContractSet.exported().validate(case["name"], case["value"]) == case["value"]
    invalid = case["value"] | {"unreviewed_field": "rejected"}
    with pytest.raises(ValidationError):
        model.model_validate(invalid)
    with pytest.raises(V2ContractError):
        ContractSet.exported().validate(case["name"], invalid)


def test_every_root_has_a_positive_vector_and_deterministic_export():
    assert set(WIRE_MODELS) == {item["name"] for item in fixtures()["cases"]}
    spec = importlib.util.spec_from_file_location("session_export_offline", ROOT / "local-agent-adapter/export_session_contracts.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    first = module.export_bytes()
    assert first == module.export_bytes()
    for filename, raw in first.items():
        assert (ROOT / "contracts/secmate-local-agent-http-v2" / filename).read_bytes() == raw
    for filename, document in module.documents().items():
        for name, definition in document["$defs"].items():
            if definition.get("type") == "object" and name != "JsonValue":
                assert definition["additionalProperties"] is False
                assert set(definition["properties"]) == set(definition["required"])


def test_export_cli_reproducible_and_read_only_check_detects_drift(tmp_path):
    spec = importlib.util.spec_from_file_location("session_export_cli_offline", ROOT / "local-agent-adapter/export_session_contracts.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    first, second = tmp_path / "first", tmp_path / "second"
    module.main(["--output", str(first)])
    module.main(["--output", str(second)])
    for path in first.rglob("*.json"):
        assert path.read_bytes() == (second / path.relative_to(first)).read_bytes()
    module.main(["--check", "--output", str(first)])
    (first / "metadata.schema.json").write_bytes(b"{}")
    with pytest.raises(SystemExit):
        module.main(["--check", "--output", str(first)])


@pytest.mark.parametrize("field,high", [
    ("metadata_bytes", 32768), ("request_bytes", 32768), ("snapshot_bytes", 262144),
    ("input_scalars", 4000), ("answer_utf8_bytes", 131072), ("tool_events_per_turn", 128),
    ("tool_payload_bytes", 4096), ("tool_payload_total_bytes_per_turn", 65536),
    ("max_target_invocations_per_owner", 32), ("max_sessions_per_owner", 8),
    ("max_branch_operations_per_owner", 16), ("turn_seconds", 210), ("cleanup_seconds", 20),
    ("idle_seconds", 120), ("session_active_seconds", 450), ("session_evidence_bytes", 8*1024*1024),
    ("retained_closed_sessions", 32), ("retained_operation_receipts", 4096),
    ("retained_evidence_bytes", 256*1024*1024), ("journal_bytes", 64*1024*1024),
    ("cleanup_headroom_bytes", 2*1024*1024)])
def test_wire_limit_high_bound_and_strict_types(field, high):
    assert AdapterLimits.model_validate(limits() | {field: high})
    for invalid in (high + 1, True, 1.0, "1", None):
        value = limits() | {field: invalid}
        with pytest.raises(ValidationError):
            AdapterLimits.model_validate(value)
        with pytest.raises(V2ContractError):
            ContractSet.exported().validate("AdapterLimits", value)


def test_no_concurrent_turns_or_invented_native_channels():
    for invalid in (True, 2, 0, "1"):
        with pytest.raises(ValidationError):
            AdapterLimits.model_validate(limits() | {"max_active_turns": invalid})
    with pytest.raises(ValidationError):
        ChannelDeclaration.model_validate(capabilities()["channels"][0] | {"kind": "DOCUMENT"})
    with pytest.raises(ValidationError):
        BranchingCapabilities.model_validate(capabilities()["branching"] | {"fork": True})
    with pytest.raises(ValidationError):
        SessionCapabilities.model_validate(capabilities() | {"session_mode": "FRESH_ONLY"})
    with pytest.raises(ValidationError):
        SessionCapabilities.model_validate(capabilities() | {"queueing": 0})


def test_completed_turn_does_not_claim_session_closed_or_rollback():
    by_name = {case["name"]: case["value"] for case in fixtures()["cases"]}
    session = by_name["SessionSnapshot"]
    assert by_name["TurnSnapshot"]["state"] == "COMPLETED"
    assert session["session_closed"] is False
    invalid = session | {"state": "CLOSED", "session_closed": True}
    for check in (lambda: WIRE_MODELS["SessionSnapshot"].model_validate(invalid),
                  lambda: ContractSet.exported().validate("SessionSnapshot", invalid)):
        with pytest.raises(ValueError):
            check()


def test_receipt_and_branch_identity_cannot_be_rewritten():
    cases = {case["name"]: case["value"] for case in fixtures()["cases"]}
    branch = cases["BranchReceipt"] | {"resulting_session_id": cases["BranchReceipt"]["source_session_id"]}
    operation = cases["OperationSnapshot"] | {"request_sha256": "0"*64}
    turn = deepcopy(cases["TurnRequest"])
    turn["input"]["channel_id"] = "different"
    for name, value in (("BranchReceipt", branch), ("OperationSnapshot", operation), ("TurnRequest", turn)):
        with pytest.raises(ValidationError):
            WIRE_MODELS[name].model_validate(value)
        with pytest.raises(V2ContractError):
            ContractSet.exported().validate(name, value)


def test_cancellation_can_retain_an_owned_turn_without_claiming_closure():
    base = next(case["value"] for case in fixtures()["cases"] if case["name"] == "SessionSnapshot")
    value = base | dict(state="CLOSING", active_turn_id="10000000-0000-4000-8000-000000000099",
                        cleanup_status="PENDING")
    WIRE_MODELS["SessionSnapshot"].model_validate(value)
    ContractSet.exported().validate("SessionSnapshot", value)
    for invalid in (value | {"session_closed": True}, value | {"state": "IDLE"}):
        with pytest.raises(ValidationError):
            WIRE_MODELS["SessionSnapshot"].model_validate(invalid)
        with pytest.raises(V2ContractError):
            ContractSet.exported().validate("SessionSnapshot", invalid)
