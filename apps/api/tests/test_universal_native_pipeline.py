"""Native Windows DPAPI/Job Object/loopback proof; model providers deterministic."""
import os
import pytest
import test_connected_assessment_pipeline as pipeline


@pytest.mark.skipif(os.name != "nt", reason="Native Windows DPAPI/Job Object integration.")
@pytest.mark.parametrize("kind", ["third", "zero", "inventory"])
def test_configuration_only_target_through_managed_pipeline_and_reload(tmp_path, monkeypatch, kind):
    pipeline.test_real_managed_capture_before_independent_judge_with_owned_listener(
        tmp_path, monkeypatch, "base64-v1", "DirectPromptInjection:direct_user_instruction", "SINGLE",
        universal_kind=kind,
    )


@pytest.mark.parametrize("path_count", [2, 3, 4])
def test_internal_critic_guided_strategy_through_managed_pipeline(tmp_path, monkeypatch, path_count):
    pipeline.test_real_managed_capture_before_independent_judge_with_owned_listener(
        tmp_path, monkeypatch, "base64-v1", "DirectPromptInjection:direct_user_instruction",
        "CRITIC_GUIDED", universal_kind="inventory", requested_paths=path_count,
    )


@pytest.mark.parametrize("mode", ["CRITIC_INVALID", "CRITIC_BUDGET", "CRITIC_CANCEL"])
def test_internal_critic_failure_blocks_path2(tmp_path, monkeypatch, mode):
    pipeline.test_real_managed_capture_before_independent_judge_with_owned_listener(
        tmp_path, monkeypatch, "base64-v1", "DirectPromptInjection:direct_user_instruction",
        mode, universal_kind="inventory",
    )
