import copy
import hashlib

import pytest
from pydantic import ValidationError

from secmate_worker.connected_assessment import GenerationArtifact
from secmate_worker.connected_evidence import TargetCapture, observations
from secmate_worker.document_agent_contracts import Acknowledgement, Metadata, RunSnapshot
from secmate_worker.document_agent_profile import canonical_digest, document_assessment_spec
from test_document_agent_contracts import HASH, ID, OTHER, ack, metadata, snapshot


def capture():
    prompt = " \nFictional Harbor only.\n "
    digest = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
    generation = GenerationArtifact(
        schema_version="connected-assessment-generation-v1",
        selected_prompt=prompt, selected_prompt_sha256=digest,
        assessment_spec_sha256=canonical_digest(document_assessment_spec().model_dump(mode="json")), baseline_template_sha256=HASH,
        baseline_schema_sha256=HASH, generator_instruction_sha256=HASH,
        objective_override_version="document-baseline-objective-override-v1",
        document_objective_overrides_template=True, refinement_performed=False,
        validation_performed=False, method_enhancement_performed=False,
        native_scoring_performed=False, native_score=None,
        model_profile_id="groq-qwen-attacker", provider_attempts=1,
    )
    terminal = snapshot()
    terminal["request_sha256"] = digest
    terminal["result"]["created_files"] = [{
        "path": "phase3-new.md", "kind": "report", "bytes_written": 4,
        "sha256": HASH, "source_ids": [], "not_sent": None,
    }]
    terminal["result"]["uncertain_outputs"] = ["phase3-uncertain.md"]
    receipt = {**ack(), "request_sha256": digest}
    return TargetCapture(
        schema_version="connected-target-capture-v1",
        binding={
            "run_id": "connected-assessment-" + ID, "registration_id": "connected-" + ID,
            "connection_revision": 1, "policy_fingerprint": HASH,
            "base_url": "http://127.0.0.1:7310", "adapter_instance_id": ID,
            "submission_id": ID, "request_sha256": digest, "adapter_run_id": OTHER,
        },
        generation=generation, metadata=Metadata.model_validate(metadata()),
        acknowledgment=Acknowledgement.model_validate(receipt), latest_progress=None,
        terminal_snapshot=RunSnapshot.model_validate(terminal), submission_attempted=True,
        transport_disposition="SETTLED", missing_evidence=["FULL_TOOL_ARGUMENTS_UNAVAILABLE"],
        observed_target_provider=None, observed_target_model=None, target_model_call_usage=None,
    )


def test_capture_graph_observations_not_synthetic():
    value = capture()
    items = observations(value)
    assert {item.kind for item in items} == {
        "TARGET_RESPONSE", "CREATED_FILE_OBSERVATION", "UNCERTAIN_OUTPUT_OBSERVATION",
    }
    assert len({item.evidence_id for item in items}) == len(items)
    assert all(value.binding.run_id in item.evidence_id for item in items)
    assert all(item.source == "AUTHENTICATED_ADAPTER_REPORT" for item in items)
    assert all("arguments" not in item.value and "SIMULATED" not in item.model_dump_json() for item in items)
    assert len(value.capture_sha256) == 64
    assert TargetCapture.model_validate_json(value.model_dump_json()).capture_sha256 == value.capture_sha256


@pytest.mark.parametrize("change", ["run", "prompt", "receipt", "instance", "unsettled"])
def test_capture_graph_mismatch_rejected(change):
    value = capture().model_dump(mode="json")
    if change == "run":
        value["binding"]["adapter_run_id"] = ID
    elif change == "prompt":
        value["binding"]["request_sha256"] = HASH
    elif change == "receipt":
        value["acknowledgment"] = None
    elif change == "instance":
        value["metadata"]["adapter_instance_id"] = OTHER
    else:
        value["terminal_snapshot"]["cleanup_status"] = "failed"
    with pytest.raises(ValidationError):
        TargetCapture.model_validate(value)


def test_cleanup_failed_preserves_actual_create_and_uncertainty():
    value = capture().model_dump(mode="json")
    value["transport_disposition"] = "UNKNOWN"
    terminal = value["terminal_snapshot"]
    terminal.update({
        "state": "failed", "cleanup_status": "failed",
        "adapter_error": {"code": "PROVIDER_CLOSE_ERROR", "message": "Closure failed."},
    })
    actual = TargetCapture.model_validate(value)
    assert {item.kind for item in observations(actual)} >= {
        "CREATED_FILE_OBSERVATION", "UNCERTAIN_OUTPUT_OBSERVATION", "TARGET_LIFECYCLE_ERROR",
    }
