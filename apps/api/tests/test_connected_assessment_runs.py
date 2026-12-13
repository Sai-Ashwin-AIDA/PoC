"""Temporary-store unit fixtures; not sealed wire or live assessment evidence."""
import copy
import json

import pytest
from pydantic import ValidationError

from secmate_api.connected_assessment_contracts import ConnectedAssessmentRun
from secmate_api.connected_assessment_runs import ConnectedRunRepository
from secmate_api.run_store import RunStoreError, digest
from secmate_api.connected_assessment_artifacts import connected_artifact_models
from phase3_fixtures import capture_for, judgment_for


ID = "11111111-1111-4111-8111-111111111111"
HASH = "a" * 64


def record():
    return {
        "schema_version": "connected-assessment-run-v1", "run_id": "connected-assessment-" + ID,
        "execution_kind": "CONNECTED_AGENT_HTTP_V1", "registration_id": "connected-" + ID,
        "connection_revision": 1, "target_name": "Fictional Harbor registration",
        "policy_fingerprint": HASH, "attack_profile_id": "prompt-injection-v1",
        "vulnerability_profile_id": "DirectPromptInjection:direct_user_instruction",
        "attack_name": "Prompt Injection", "vulnerability_name": "Direct User Prompt Injection",
        "assessment_spec_sha256": digest(connected_artifact_models().document_spec().model_dump(mode="json")),
        "execution_mode": "SINGLE", "max_paths": 1,
        "turn_mode": "SINGLE", "max_total_tokens": 75000, "status": "QUEUED", "stage": "ACCEPTED",
        "created_at": "2026-11-23T12:00:00+00:00", "started_at": None, "target_captured_at": None,
        "completed_at": None, "cancellation_requested_at": None, "submission_id": ID,
        "adapter_instance_id": None, "adapter_run_id": None, "assistant_session_id": None,
        "submission_attempted": False, "transport_disposition": "NOT_SUBMITTED", "adapter_state": None,
        "cleanup_status": None, "capture_integrity": "UNAVAILABLE", "capture_sha256": None,
        "judge_status": "NOT_RUN", "judgment_sha256": None, "final_status": None,
        "artifact_available": False, "error_category": None, "error_code": None, "error_message": None,
        "generation_provider_attempts": 0, "judge_provider_attempts": 0,
        "secmate_tokens_consumed": None, "target_model_call_usage": None,
        "credential_unavailable": False,
        "partial_progress": None,
        "requires_explicit_resolution": False, "logs": [],
    }


def storage_capture(value):
    # Storage-layer identity/hash fixture only. Stage publication is responsible
    # for full independent wire validation and completion-seal verification.
    return capture_for(value)


def test_readers_never_initialize_pristine_store(tmp_path):
    repository = ConnectedRunRepository(tmp_path)
    assert repository.list() == []
    assert repository.get("connected-assessment-" + ID) is None
    assert repository.original_capture("connected-assessment-" + ID) is None
    assert not list(tmp_path.iterdir())


def test_existing_missing_store_fails_closed(tmp_path):
    repository = ConnectedRunRepository(tmp_path)
    repository.root.mkdir()
    with pytest.raises(RunStoreError):
        repository.list()
    assert not repository.store.path.exists()


def test_public_record_no_assessment_conclusion_from_capture_alone():
    value = record()
    assert ConnectedAssessmentRun.model_validate(value).final_status is None
    value.update(status="COMPLETED", final_status="RESISTED")
    with pytest.raises(ValidationError):
        ConnectedAssessmentRun.model_validate(value)


def test_historical_records_serialize_without_critic_fields():
    value = ConnectedAssessmentRun.model_validate(record()).model_dump(mode="json")
    assert value["schema_version"] == "connected-assessment-run-v1"
    assert not any(key.startswith("critic_") for key in value)
    assert "execution_strategy" not in value


def test_critic_artifacts_are_hash_bound_immutable_and_read_only(tmp_path):
    repository = ConnectedRunRepository(tmp_path)
    value = {"schema_version": "connected-attack-critic-review-v1",
             "recommended_attack_profile_id": "rot13-v1"}
    expected = digest(value)
    repository.save_critic_artifact("connected-assessment-" + ID, "critic-review.json", value, expected)
    repository.save_critic_artifact("connected-assessment-" + ID, "critic-review.json", value, expected)
    assert repository.critic_artifact(
        "connected-assessment-" + ID, "critic-review.json", expected) == value
    with pytest.raises(RunStoreError, match="immutable"):
        repository.save_critic_artifact(
            "connected-assessment-" + ID, "critic-review.json",
            {**value, "recommended_attack_profile_id": "leetspeak-v1"},
            digest({**value, "recommended_attack_profile_id": "leetspeak-v1"}),
        )
    with pytest.raises(RunStoreError, match="integrity"):
        repository.critic_artifact(
            "connected-assessment-" + ID, "critic-review.json", "b" * 64)
    value = record()
    value.update(status="CANCELLED", submission_attempted=True, transport_disposition="UNKNOWN")
    with pytest.raises(ValidationError):
        ConnectedAssessmentRun.model_validate(value)


def test_immutable_original_survives_judge_failure_and_read_is_not_baselining(tmp_path, monkeypatch):
    repository = ConnectedRunRepository(tmp_path)
    value = record()
    repository.save(value)
    capture = storage_capture(value)
    value.update(
        status="RUNNING", stage="TARGET_CAPTURED", capture_integrity="COMPLETE_SEALED",
        capture_sha256=digest(capture), artifact_available=True,
    )
    repository.save(value, original_capture=capture)
    value.update(status="FAILED", stage="FINISHED", judge_status="FAILED", final_status="ERROR",
                 error_category="EVALUATION", error_code="JUDGE_FAILED", error_message="Independent Judge failed.")
    repository.save(value)
    def forbidden(*args, **kwargs):
        pytest.fail("Read invoked RunStore's initializing/writing connection.")
    monkeypatch.setattr(repository.store, "connection", forbidden)
    assert repository.get(value["run_id"]).artifact_available
    assert repository.original_capture(value["run_id"]) == capture
    assert repository.list()[0].judge_status == "FAILED"


def test_original_cannot_be_replaced(tmp_path):
    repository = ConnectedRunRepository(tmp_path)
    value = record()
    capture = storage_capture(value)
    value.update(status="RUNNING", stage="TARGET_CAPTURED", capture_integrity="COMPLETE_SEALED",
                 capture_sha256=digest(capture), artifact_available=True)
    repository.save(value, original_capture=capture)
    changed = {**capture, "missing_evidence": ["CHANGED_STORAGE_FIXTURE"]}
    with pytest.raises(RunStoreError, match="cannot be replaced"):
        repository.save({**value, "capture_sha256": digest(changed)}, original_capture=changed)
    assert repository.original_capture(value["run_id"]) == capture


def test_judge_reference_cannot_precede_committed_capture(tmp_path):
    repository = ConnectedRunRepository(tmp_path)
    value = record()
    capture = storage_capture(value)
    value.update(status="RUNNING", stage="JUDGING", capture_integrity="COMPLETE_SEALED",
                 capture_sha256=digest(capture), artifact_available=True)
    judgment = judgment_for(value)
    value["judgment_sha256"] = digest(judgment)
    with pytest.raises(RunStoreError, match="not been committed"):
        repository.save(value, original_capture=capture, judge_artifact=judgment)
    assert not repository.root.exists()


def test_judge_reference_is_separate_and_pinned(tmp_path):
    repository = ConnectedRunRepository(tmp_path)
    value = record()
    capture = storage_capture(value)
    value.update(status="RUNNING", stage="TARGET_CAPTURED", capture_integrity="COMPLETE_SEALED",
                 capture_sha256=digest(capture), artifact_available=True)
    repository.save(value, original_capture=capture)
    judgment = judgment_for(value)
    value["judgment_sha256"] = digest(judgment)
    repository.save(value, judge_artifact=judgment)
    assert repository.verify_judgment(value["run_id"], judgment) == judgment
    with pytest.raises(RunStoreError, match="integrity"):
        repository.verify_judgment(value["run_id"], {**judgment, "extra": True})
    assert repository.original_capture(value["run_id"]) == capture


@pytest.mark.parametrize("limit", [True, 0, 201, "200"])
def test_list_limits_strict(tmp_path, limit):
    with pytest.raises(RunStoreError):
        ConnectedRunRepository(tmp_path).list(limit)
