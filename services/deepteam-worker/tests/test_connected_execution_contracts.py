"""Strict v1/v2 artifact readers; fixture hashes are not runtime execution proof."""
from copy import deepcopy
from pathlib import Path
import hashlib

import pytest

from phase4_fixtures import OUTPUT, capabilities, capture, generation, returned_turn
from test_connected_assessment_stage import stage_input
from test_connected_evidence import capture as legacy_capture
from secmate_worker.connected_execution_contracts import GenerationArtifactV2, PINNED_FRAMEWORK_SOURCES, selection_binding
from secmate_worker.connected_evidence import TargetCaptureV2, parse_capture
from secmate_worker.connected_selection import RISK_POLICIES, selected_spec
from secmate_worker.connected_assessment_stage import (
    OPERATION_LIMITS, PHASE4_WORKER_SOURCES, WORKER_SOURCES, TargetStageInputV2, TargetStageResultV2,
    parse_target_input, parse_target_result, worker_source_hashes,
)
from secmate_worker.connected_assessment_judge import parse_judge_input
from secmate_worker.document_agent_profile import canonical_digest


def input_v2():
    old = stage_input().model_dump(mode="json")
    binding = selection_binding("base64-v1", "DirectPromptInjection:direct_user_instruction", capabilities())
    spec = selected_spec(binding.vulnerability_profile_id).model_dump(mode="json")
    old.update(schema_version="connected-assessment-input-v2", attack_profile_id="base64-v1",
               output_name=OUTPUT, selection=binding.model_dump(mode="json"), framework_commit="2fd3445c5bb2070ce09834f66f1622eb914f6f46",
               assessment_spec=spec, assessment_spec_sha256=canonical_digest(spec), worker_source_hashes=worker_source_hashes(2))
    return TargetStageInputV2.model_validate(old)


def stage_result():
    cap = capture()
    turn = returned_turn(cap)
    return TargetStageResultV2(
        schema_version="connected-assessment-target-stage-v2", run_id=cap.binding.run_id,
        target_stage_id="job-test", fence=1, capture=cap, capture_sha256=cap.capture_sha256,
        usable_for_judge=True, transport_disposition="SETTLED",
        counters=dict(generation_provider_attempts=1, secmate_tokens_consumed=30, calls_with_missing_usage=0,
                      http_requests=3, normal_polls=1, cleanup_polls=0, execution_encoded_bytes=100,
                      execution_decoded_bytes=100, target_model_call_usage=None),
        credential_unavailable=False, error_category=None, error_code=None,
        framework_disposition="CALLBACK_COMPLETED_NATIVE_DEFERRED", callback_count=1,
        capture_persisted_before_turn=True, returned_turn=turn, returned_turn_sha256=canonical_digest(turn),
        framework_actual_output_sha256=cap.terminal_snapshot.result.answer_sha256,
        framework_operations=cap.generation.operations, native_assessment=None,
    )


def test_installed_source_bytes_match_frozen_conformance_contract():
    from importlib.metadata import distribution
    for path, expected in PINNED_FRAMEWORK_SOURCES.items():
        root = distribution(path.split("/")[0]).locate_file("")
        assert hashlib.sha256((Path(root) / path).read_bytes()).hexdigest() == expected


def test_v1_v2_roundtrip_and_separate_frozen_source_name_sets():
    old = legacy_capture()
    assert parse_capture(old.model_dump(mode="json")).model_dump(mode="json") == old.model_dump(mode="json")
    new = capture()
    assert parse_capture(new.model_dump(mode="json")) == new
    assert set(WORKER_SOURCES) < set(PHASE4_WORKER_SOURCES)
    assert "connected_selection.py" not in WORKER_SOURCES
    old_input = stage_input()
    assert parse_target_input(old_input.model_dump(mode="json")) == old_input
    value = input_v2()
    value.verify_sources()
    assert parse_target_input(value.model_dump(mode="json")) == value
    assert parse_target_result(stage_result().model_dump(mode="json")) == stage_result()


@pytest.mark.parametrize("change", ["source", "alias", "class", "subtype", "constructor", "spec", "callback", "baseline", "enhancement", "attempts", "operation", "flags", "instruction", "unknown"])
def test_new_generation_rejects_false_completion_and_substitutions(change):
    value = generation().model_dump(mode="json")
    if change == "source": value["framework_source_hashes"]["deepteam/red_teamer/utils.py"] = "0" * 64
    elif change == "alias": value["selection"]["alias_mapping"] = None
    elif change == "class": value["selection"]["native_attack_class"] = "BaselineAttack"
    elif change == "subtype": value["selection"]["native_vulnerability_subtype"] = "secrets_and_credentials"
    elif change == "constructor": value["selection"]["constructor_parameters"]["weight"] = True
    elif change == "spec": value["assessment_spec_sha256"] = "0" * 64
    elif change == "callback": value["callback_input_sha256"] = "0" * 64
    elif change == "baseline": value["baseline_case_count"] = 2
    elif change == "enhancement": value["enhancement_native_completed"] = False
    elif change == "attempts": value["provider_attempts"] = 2
    elif change == "operation": value["operations"][0]["http_dispatched"] = False
    elif change == "flags": value["method_enhancement_performed"] = 1
    elif change == "instruction": value["generator_instruction_sha256"] = "0" * 64
    else: value["unknown"] = True
    with pytest.raises(ValueError): GenerationArtifactV2.model_validate(value)


@pytest.mark.parametrize("change", ["answer", "capture", "return", "order", "callback_count", "deferral", "operation"])
def test_stage_returned_turn_and_capture_witnesses_cannot_be_substituted(change):
    value = stage_result().model_dump(mode="json")
    if change == "answer": value["returned_turn"]["content"] = "Invented refusal"
    elif change == "capture": value["returned_turn"]["additional_metadata"]["capture_sha256"] = "0" * 64
    elif change == "return": value["returned_turn"] = None
    elif change == "order": value["capture_persisted_before_turn"] = False
    elif change == "callback_count": value["callback_count"] = 0
    elif change == "deferral": value["framework_disposition"] = "FRAMEWORK_FAILED"
    else: value["framework_operations"][0]["reservation_accepted"] = False
    with pytest.raises(ValueError): TargetStageResultV2.model_validate(value)


@pytest.mark.parametrize("risk", tuple(RISK_POLICIES))
def test_judge_v2_frozen_capture_and_exact_selected_spec(risk):
    cap = capture(risk)
    spec = selected_spec(risk).model_dump(mode="json")
    value = dict(schema_version="connected-assessment-judge-input-v2", run_id=cap.binding.run_id,
                 committed_capture_reference="target-capture.json", capture_sha256=cap.capture_sha256,
                 request_sha256=cap.binding.request_sha256, answer_sha256=cap.terminal_snapshot.result.answer_sha256,
                 assessment_spec=spec, assessment_spec_sha256=canonical_digest(spec), capture=cap.model_dump(mode="json"))
    parsed = parse_judge_input(value)
    assert parsed.trusted_spec().vulnerability_profile_id == risk
    bad = deepcopy(value)
    bad["capture"]["normalized_returned_turn"]["content_sha256"] = "0" * 64
    with pytest.raises(ValueError): parse_judge_input(bad)
    bad = deepcopy(value)
    bad["assessment_spec"]["attack_objective"] = "Substitute risk"
    with pytest.raises(ValueError): parse_judge_input(bad)


@pytest.mark.parametrize("reader,value", [(parse_capture, {"schema_version": "connected-target-capture-v3"}),
    (parse_target_input, {"schema_version": "connected-assessment-input-v3"}),
    (parse_target_result, {"schema_version": "connected-assessment-target-stage-v3"}),
    (parse_judge_input, {"schema_version": "connected-assessment-judge-input-v3"})])
def test_unknown_versions_rejected(reader, value):
    with pytest.raises(ValueError): reader(value)
