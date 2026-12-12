import pytest

from secmate_agent_runtime.profile import AssessmentProfile


def profile(risk_ids):
    return {
        "profile_id": "engine2-profile", "revision": 1,
        "metadata_sha256": "a" * 64, "connection_revision": 1,
        "purpose": "Assess exact approved fictional risks.",
        "policies": [{"policy_id": "BOUNDARY", "statement": "Preserve the reviewed boundary."}],
        "allowed_tool_ids": [], "allowed_effects": [],
        "test_data_scope": ["Fictional fixtures only."],
        "required_prompt_terms": ["fictional"], "allowed_resource_prefixes": [],
        "prerequisites": [], "risk_ids": risk_ids, "required_evidence": [],
        "reviewed": True,
    }


@pytest.mark.parametrize("count", [1, 32, 33, 125])
def test_exact_risk_id_capacity(count):
    values = [f"Risk:exact_{index}" for index in range(count)]
    assert AssessmentProfile.model_validate(profile(values)).risk_ids == values


def test_capacity_and_duplicates_fail_closed():
    with pytest.raises(ValueError):
        AssessmentProfile.model_validate(profile([f"Risk:exact_{index}" for index in range(126)]))
    with pytest.raises(ValueError):
        AssessmentProfile.model_validate(profile(["Risk:exact", "Risk:exact"]))
