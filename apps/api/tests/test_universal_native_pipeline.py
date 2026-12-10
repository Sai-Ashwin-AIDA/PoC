"""Native Windows DPAPI/Job Object/loopback proof; model providers deterministic."""
import os
import pytest
import test_connected_assessment_pipeline as pipeline


@pytest.mark.skipif(os.name != "nt", reason="Native Windows DPAPI/Job Object integration.")
@pytest.mark.parametrize("kind", ["third", "zero", "inventory"])
def test_configuration_only_target_through_managed_pipeline_and_reload(tmp_path, monkeypatch, kind):
    pipeline.test_real_managed_capture_before_independent_judge_with_owned_listener(
        tmp_path, monkeypatch, "base64-v1", "DirectPromptInjection:direct_user_instruction", universal_kind=kind,
    )
