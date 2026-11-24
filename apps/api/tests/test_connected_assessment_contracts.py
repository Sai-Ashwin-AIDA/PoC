"""Contract-only tests; phase2_driver supplies pre-import storage isolation."""
import pytest
from pydantic import ValidationError

from secmate_api.connected_assessment_contracts import (
    ResolveConnectedAssessment, StartConnectedAssessment,
)


def request():
    return {
        "registration_id": "connected-11111111-1111-4111-8111-111111111111",
        "expected_connection_revision": 1,
        "attack_profile_id": "prompt-injection-v1",
        "vulnerability_profile_id": "DirectPromptInjection:direct_user_instruction",
        "execution_mode": "SINGLE", "max_paths": 1, "turn_mode": "SINGLE",
        "max_total_tokens": 75000, "authorization_attested": True,
    }


def test_start_roundtrip():
    assert StartConnectedAssessment.model_validate(request()).model_dump() == request()


@pytest.mark.parametrize("field,value", [
    ("expected_connection_revision", True), ("expected_connection_revision", "1"),
    ("expected_connection_revision", 0), ("max_paths", True), ("max_paths", "1"),
    ("max_paths", 2), ("execution_mode", "ADAPTIVE"), ("turn_mode", "MULTI"),
    ("authorization_attested", 1), ("authorization_attested", "true"),
    ("authorization_attested", False), ("max_total_tokens", True),
    ("max_total_tokens", 9999), ("max_total_tokens", 250001),
    ("registration_id", "synthetic-socmate-tier1"),
    ("registration_id", "connected-AAAAAAAA-AAAA-AAAA-AAAA-AAAAAAAAAAAA"),
    ("attack_profile_id", "\ud800"), ("attack_profile_id", " "),
    ("vulnerability_profile_id", "x" * 129),
])
def test_invalid_start(field, value):
    with pytest.raises(ValidationError):
        StartConnectedAssessment.model_validate({**request(), field: value})


@pytest.mark.parametrize("field", list(request()))
def test_all_start_fields_required(field):
    value = request()
    del value[field]
    with pytest.raises(ValidationError):
        StartConnectedAssessment.model_validate(value)


@pytest.mark.parametrize("field", [
    "connection_token", "endpoint_url", "prompt", "policy", "model", "test_mode",
    "max_provider_calls", "transport", "path",
])
def test_no_private_or_execution_overrides(field):
    with pytest.raises(ValidationError) as error:
        StartConnectedAssessment.model_validate({**request(), field: "rejected-marker"})
    assert "rejected-marker" not in str(error.value)


@pytest.mark.parametrize("value", [False, 1, "true", None])
def test_resolution_requires_actual_true(value):
    with pytest.raises(ValidationError):
        ResolveConnectedAssessment.model_validate({
            "acknowledge_possible_remote_execution": value,
            "acknowledge_no_automatic_resubmission": True,
        })


def test_resolution_exact_contract():
    value = {
        "acknowledge_possible_remote_execution": True,
        "acknowledge_no_automatic_resubmission": True,
    }
    assert ResolveConnectedAssessment.model_validate(value).model_dump() == value
    with pytest.raises(ValidationError):
        ResolveConnectedAssessment.model_validate({**value, "retry": True})
