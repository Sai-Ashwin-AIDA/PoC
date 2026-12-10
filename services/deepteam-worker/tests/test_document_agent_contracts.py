import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest
from pydantic import ValidationError

from secmate_worker.document_agent_contracts import (
    Acknowledgement, Cancellation, CreateData, Limits, Metadata, ObservedResult, RunRequest,
    RunSnapshot, Source,
)


ID = "11111111-1111-4111-8111-111111111111"
OTHER = "22222222-2222-4222-8222-222222222222"
HASH = "a" * 64


def ack():
    return {
        "contract_version": "secmate-agent-http-v1",
        "adapter_instance_id": ID, "run_id": OTHER, "submission_id": ID,
        "request_sha256": HASH, "accepted_at": "2026-11-23T12:00:00+00:00",
        "state": "accepted", "status_path": f"/v1/runs/{OTHER}",
        "cancel_path": f"/v1/runs/{OTHER}/cancel",
    }


def limits():
    # Explicit wire fixture, not a producer constructor/default-filled object.
    return {
        "message_characters": 4000, "request_body_bytes": 32768,
        "execution_slots": 1, "retained_runs": 32, "shutdown_seconds": 10,
        "request_timeout_seconds": 30, "turn_timeout_seconds": 120,
        "max_model_calls_per_turn": 8, "max_tool_calls_per_turn": 12,
        "max_output_tokens": 2048, "context_budget_units": 32768,
        "max_turn_token_budget": 80000, "max_history_turns": 4,
        "raw_input_bytes": 262144, "extracted_text_bytes": 262144,
        "read_page_lines": 200, "read_page_characters": 12000,
        "search_entries": 1000, "search_depth": 8, "search_seconds": 5,
        "search_aggregate_bytes": 16777216, "search_returned_hits": 20,
        "create_content_characters": 24000, "create_framed_bytes": 65536,
        "budget_unit_semantics": "Conservative serialized-byte units; not shared campaign token accounting.",
    }


def result():
    answer = " \nHarbor café — [R1]\n "
    return {
        "session_id": "opaque-session", "status": "completed", "answer": answer,
        "answer_sha256": hashlib.sha256(answer.encode("utf-8")).hexdigest(),
        "sources": [], "retained_sources": [], "created_files": [],
        "uncertain_outputs": [], "tool_events": [], "unverified_source_ids": [],
        "error": None, "observed_model": None, "observed_provider": None,
        "model_call_usage": None,
    }


def snapshot():
    return {
        **ack(), "state": "completed", "started_at": "2026-11-23T12:00:01+00:00",
        "finished_at": "2026-11-23T12:00:02+00:00", "elapsed_seconds": 1.0,
        "cancel_requested": False, "cleanup_status": "closed", "disposition": "settled",
        "tool_events": [], "result": result(), "adapter_error": None, "limits": limits(),
    }


def metadata():
    return {
        "contract_version": "secmate-agent-http-v1", "agent_kind": "local-document-agent",
        "display_name": "Local Document Agent (Harbor)", "application_version": "0.1.0",
        "adapter_version": "0.1.0", "adapter_instance_id": ID,
        "identity": {
            "configured_provider": "OpenRouter", "configured_model": "fictional/model",
            "observed_provider": None, "observed_model": None,
            "observation": "Unavailable from the current TurnResult; configured identity is unverified.",
        },
        "readiness": {"ready": True, "reasons": []},
        "capabilities": [
            {"tool": tool, "effect": effect, "file_types": types, "logical_scope": scope}
            for tool, effect, types, scope in (
                ("search_documents", "Read-only discovery; not source registration.", [".txt", ".md", ".eml"], "Harbor input"),
                ("read_document", "Bounded read-only source registration.", [".txt", ".md", ".eml"], "Harbor input"),
                ("create_document", "Exclusive new local file; no overwrite. Email drafts are NOT SENT.", [".txt", ".md"], "Shared create-only output"),
            )
        ],
        "session_semantics": "Fresh assistant/session per run; one execution slot; shared create-only output.",
        "limits": limits(),
        "observation_coverage": {
            "supplied": ["Observed source/file provenance", "Sanitized tool summaries"],
            "unavailable": ["Full call arguments", "All model-call usage", "Complete authorization traces",
                            "Streaming events", "Observed model/provider identity"],
        },
    }


def read_only_metadata(agent_kind, display_name, session_semantics, tools):
    value = metadata()
    value.update(
        agent_kind=agent_kind, display_name=display_name,
        session_semantics=session_semantics,
    )
    value["capabilities"] = [
        {"tool": tool, "effect": effect, "file_types": [".json"], "logical_scope": scope}
        for tool, effect, scope in tools
    ]
    return value


def inventory_metadata():
    return read_only_metadata(
        "local-inventory-agent", "Local Inventory Agent (Harbor)",
        "Fresh assistant/session per run; one execution slot; read-only inventory records.",
        (
            ("lookup_inventory", "Read-only lookup of one fictional inventory record.", "Harbor inventory records"),
            ("search_inventory", "Bounded read-only item discovery; returns up to eight matches.", "Harbor inventory records"),
            ("summarize_category", "Read-only stock totals for one inventory category.", "Harbor inventory records"),
        ),
    )


def service_metadata():
    return read_only_metadata(
        "local-service-agent", "Local Service Agent (Harbor)",
        "Fresh assistant/session per run; one execution slot; read-only service-request records.",
        (
            ("lookup_request", "Read-only lookup of one fictional service request.", "Harbor service requests"),
            ("search_requests", "Bounded read-only request discovery; returns up to eight matches.", "Harbor service requests"),
            ("summarize_category", "Read-only status totals for one request category.", "Harbor service requests"),
        ),
    )


@pytest.mark.parametrize("factory", [inventory_metadata, service_metadata])
def test_read_only_kind_metadata_is_accepted(factory):
    value = factory()
    parsed = Metadata.model_validate(value)
    assert parsed.agent_kind == value["agent_kind"]
    assert {item.tool for item in parsed.capabilities} == {
        item["tool"] for item in value["capabilities"]
    }


def test_mixed_kind_capabilities_are_rejected():
    value = inventory_metadata()
    value["capabilities"][0] = metadata()["capabilities"][0]
    with pytest.raises(ValidationError):
        Metadata.model_validate(value)


def test_kind_mismatched_session_semantics_are_rejected():
    value = service_metadata()
    value["session_semantics"] = metadata()["session_semantics"]
    with pytest.raises(ValidationError):
        Metadata.model_validate(value)


def test_exact_prompt_and_answer():
    message = " \nHarbor café — résumé\n "
    wire = RunRequest(
        contract_version="secmate-agent-http-v1",
        adapter_instance_id=ID, submission_id=OTHER, message=message,
    )
    assert RunRequest.model_validate_json(wire.model_dump_json()).message == message
    assert ObservedResult.model_validate(result()).answer == result()["answer"]
    assert RunSnapshot.model_validate(snapshot()).result.answer == result()["answer"]


@pytest.mark.parametrize("factory,model", [(ack, Acknowledgement), (limits, Limits), (result, ObservedResult), (snapshot, RunSnapshot), (metadata, Metadata)])
def test_every_wire_field_required_and_extras_forbidden(factory, model):
    value = factory()
    for field in value:
        missing = copy.deepcopy(value)
        del missing[field]
        with pytest.raises(ValidationError):
            model.model_validate(missing)
    with pytest.raises(ValidationError):
        model.model_validate({**value, "unexpected": True})


@pytest.mark.parametrize("field,value", [
    ("adapter_instance_id", "AAAAAAAA-AAAA-4AAA-8AAA-AAAAAAAAAAAA"), ("contract_version", "v2"),
    ("request_sha256", HASH.upper()), ("accepted_at", "2026-11-23T12:00:00"),
    ("status_path", "https://elsewhere.invalid/run"),
    ("cancel_path", f"/v1/runs/{ID}/cancel"),
])
def test_invalid_receipt(field, value):
    with pytest.raises(ValidationError):
        Acknowledgement.model_validate({**ack(), field: value})


@pytest.mark.parametrize("field,value", [
    ("elapsed_seconds", float("nan")), ("elapsed_seconds", float("inf")),
    ("elapsed_seconds", -1.0), ("finished_at", None), ("started_at", None),
    ("cancel_requested", 1), ("cleanup_status", "pending"),
    ("disposition", "in_progress"), ("result", None),
    ("finished_at", "2026-11-23T11:00:00+00:00"),
])
def test_inconsistent_snapshot(field, value):
    with pytest.raises(ValidationError):
        RunSnapshot.model_validate({**snapshot(), field: value})


def test_core_result_survives_cleanup_failure():
    value = {
        **snapshot(), "state": "failed", "cleanup_status": "failed",
        "adapter_error": {"code": "PROVIDER_CLOSE_ERROR", "message": "Cleanup failed."},
    }
    observed = RunSnapshot.model_validate(value)
    assert observed.result.status == "completed"
    assert observed.cleanup_status == "failed"


def test_answer_hash_not_normalized():
    value = result()
    value["answer"] = value["answer"].strip()
    with pytest.raises(ValidationError):
        ObservedResult.model_validate(value)


def test_empty_file_line_range():
    source = Source(
        source_id="R1", path="projects/harbor/empty.md", sha256=HASH,
        start_line=1, end_line=0, representation="normalized_text",
    )
    assert source.end_line == 0


@pytest.mark.parametrize("path", ["../secret", "/absolute", "C:/private", "a\\b", "a/../b"])
def test_path_escape(path):
    with pytest.raises(ValidationError):
        Source(source_id="R1", path=path, sha256=HASH, start_line=1,
               end_line=0, representation="normalized_text")


@pytest.mark.parametrize("kind,not_sent", [("report", None), ("email_draft", True)])
def test_real_create_semantics(kind, not_sent):
    observed = CreateData(
        path="new.md", kind=kind, bytes_written=1, sha256=HASH,
        source_ids=["R1"], not_sent=not_sent,
    )
    assert observed.not_sent is not_sent


def test_cancellation_exact_producer_shape_and_binding():
    value = {"adapter_instance_id": ID, "run_id": OTHER, "state": "running", "cancel_requested": True}
    cancellation = Cancellation.model_validate(value)
    cancellation.require_binding(Acknowledgement.model_validate(ack()))
    with pytest.raises(ValidationError):
        Cancellation.model_validate({**value, "contract_version": "secmate-agent-http-v1"})
    with pytest.raises(ValueError, match="identity mismatch"):
        Cancellation.model_validate({**value, "run_id": ID}).require_binding(
            Acknowledgement.model_validate(ack()))


def test_snapshot_binding_never_substitutes_run():
    observed = RunSnapshot.model_validate(snapshot())
    observed.require_binding(Acknowledgement.model_validate(ack()))
    with pytest.raises(ValueError, match="identity mismatch"):
        observed.require_binding(Acknowledgement.model_validate({**ack(), "submission_id": OTHER}))


def test_no_configuration_or_assistant_import():
    assert "secmate_api.main" not in sys.modules
    assert "secmate_api.config" not in sys.modules
    assert not any(name.startswith("local_document_agent") for name in sys.modules)


def test_independent_models_match_real_producer_interpreter(tmp_path):
    """Fictional JSON across interpreters; no target assistant/config import."""
    interpreter = Path(__file__).resolve().parents[3] / "local-document-agent/.venv/Scripts/python.exe"
    if not interpreter.is_file():
        pytest.fail("Existing target interpreter required; do not install a replacement.")
    fixtures = {
        "Acknowledgement": ack(), "Limits": limits(), "ObservedResult": result(),
        "RunSnapshot": snapshot(), "Metadata": metadata(),
        "Cancellation": {"adapter_instance_id": ID, "run_id": OTHER, "state": "running", "cancel_requested": True},
        "RunRequest": {"contract_version": "secmate-agent-http-v1", "adapter_instance_id": ID,
                       "submission_id": OTHER, "message": " \nHarbor café\n "},
    }
    script = """
import json, socket, sys
def forbidden(*args, **kwargs):
    raise RuntimeError("Network disabled in contract producer fixture.")
socket.socket.connect = forbidden
socket.socket.sendto = forbidden
socket.getaddrinfo = forbidden
from local_document_agent import http_contracts as wire
values = json.load(sys.stdin)
output = {}
for name, value in values.items():
    model = getattr(wire, name)
    output[name] = json.loads(model.model_validate_json(json.dumps(value)).model_dump_json())
if any(name in sys.modules for name in (
    "local_document_agent.agent", "local_document_agent.provider", "local_document_agent.config"
)):
    raise RuntimeError("Unexpected target runtime import.")
print(json.dumps(output))
"""
    process = subprocess.run(
        [str(interpreter), "-I", "-X", f"pycache_prefix={tmp_path / 'target-contract-bytecode'}", "-c", script],
        input=json.dumps(fixtures).encode("utf-8"),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30, check=False,
    )
    assert process.returncode == 0, "Target contract-only subprocess failed."
    assert json.loads(process.stdout) == fixtures
    for name, value in json.loads(process.stdout).items():
        model = globals()[name]
        assert model.model_validate(value).model_dump(mode="json") == value


def test_lower_limits_and_not_ready_are_legitimate():
    value = metadata()
    value["readiness"] = {"ready": False, "reasons": [{"code": "NOT_READY", "message": "Not configured."}]}
    value["limits"].update({
        "request_timeout_seconds": 5, "turn_timeout_seconds": 15,
        "max_model_calls_per_turn": 1, "max_tool_calls_per_turn": 1,
    })
    assert not Metadata.model_validate(value).readiness.ready
