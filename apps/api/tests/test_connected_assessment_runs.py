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


def v4_record(max_paths=4):
    value = record()
    value.update(
        schema_version="connected-assessment-run-v4", execution_mode="ADAPTIVE",
        max_paths=max_paths, execution_strategy="CRITIC_GUIDED_DISTINCT_PATHS_V2",
        paths=[{
            "schema_version": "connected-assessment-path-v1", "campaign_id": value["run_id"],
            "path_index": index, "path_id": f"connected-path-11111111-1111-4111-8111-{index:012d}",
            "execution_mode": "ADAPTIVE", "declared_path_count": max_paths,
            "attack_profile_id": ["base64-v1", "rot13-v1", "leetspeak-v1", "math-problem-v1"][index - 1],
            "vulnerability_profile_id": value["vulnerability_profile_id"],
            "strategy": "PRIMARY_SELECTION" if index == 1 else "CRITIC_RECOMMENDED_METHOD",
            "submission_id": f"11111111-1111-4111-8111-{index:012d}",
            "status": "PENDING", "stage": "RESERVED", "transport_disposition": "NOT_SUBMITTED",
            "created_at": value["created_at"],
        } for index in range(1, max_paths + 1)],
        aggregate_path_ids=[],
        critic_transitions=[{
            "schema_version": "connected-critic-transition-v1", "transition_index": index,
            "source_path_index": index, "destination_path_index": index + 1, "status": "PENDING",
        } for index in range(1, max_paths)],
        aggregate_counts={"requested": max_paths, "completed": 0, "failed": 0, "unstarted": max_paths},
    )
    return value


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


def test_existing_empty_directory_is_treated_as_fresh_storage(tmp_path):
    repository = ConnectedRunRepository(tmp_path)
    repository.root.mkdir()
    assert repository.list() == []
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


@pytest.mark.parametrize("paths", [2, 3, 4])
def test_v4_accepts_complete_ordered_fresh_path_and_critic_plans(paths):
    value = ConnectedAssessmentRun.model_validate(v4_record(paths)).model_dump(mode="json")
    assert len(value["paths"]) == paths
    assert len(value["critic_transitions"]) == paths - 1
    assert value["aggregate_counts"] == {
        "requested": paths, "completed": 0, "failed": 0, "unstarted": paths,
    }
    assert "critic_status" not in value


def test_v4_rejects_reused_started_method_and_partial_resistance():
    value = v4_record(3)
    value["paths"][0].update(status="RUNNING", stage="PREFLIGHT")
    value["paths"][1]["attack_profile_id"] = value["paths"][0]["attack_profile_id"]
    value["paths"][1].update(status="RUNNING", stage="PREFLIGHT")
    value["critic_transitions"][0].update(
        status="COMPLETED", critic_review_id="connected-critic-11111111-1111-4111-8111-111111111111",
        input_reference="critics/1/critic-input.json", input_sha256=HASH,
        review_reference="critics/1/critic-review.json", review_sha256=HASH,
        selected_attack_profile_id=value["paths"][0]["attack_profile_id"], provider_attempts=1,
    )
    value["aggregate_counts"] = {"requested": 3, "completed": 0, "failed": 0, "unstarted": 1}
    with pytest.raises(ValidationError):
        ConnectedAssessmentRun.model_validate(value)
    value = v4_record(3)
    value.update(status="FAILED", stage="FINISHED", final_status="RESISTED", completed_at=value["created_at"])
    with pytest.raises(ValidationError):
        ConnectedAssessmentRun.model_validate(value)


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


def test_precreated_empty_repository_is_a_fresh_store(tmp_path):
    repository = ConnectedRunRepository(tmp_path)
    repository.root.mkdir(parents=True)
    assert repository.list() == []
    repository.save(record())
    assert repository.list()[0].run_id == record()["run_id"]


def test_nonempty_repository_without_database_fails_closed(tmp_path):
    repository = ConnectedRunRepository(tmp_path)
    repository.root.mkdir(parents=True)
    (repository.root / "orphan").mkdir()
    with pytest.raises(RunStoreError, match="storage is unavailable"):
        repository.list()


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
