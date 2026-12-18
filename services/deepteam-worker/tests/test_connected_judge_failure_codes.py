import pytest

from secmate_worker.connected_assessment_judge import judge_failure_code
from secmate_worker.contracts import ProviderName
from secmate_worker.model_clients import ModelErrorCode, ModelRequestError


@pytest.mark.parametrize("code", list(ModelErrorCode))
def test_judge_preserves_only_bounded_model_error_classification(code):
    error = ModelRequestError(
        "private provider body must not be persisted",
        provider=ProviderName.OPENROUTER, code=code, retryable=False,
    )
    assert judge_failure_code(error) == "JUDGE_" + code.value
    assert "private" not in judge_failure_code(error)


def test_judge_deadline_and_unknown_errors_are_sanitized():
    assert judge_failure_code(TimeoutError()) == "JUDGE_DEADLINE_EXCEEDED"
    assert judge_failure_code(ValueError("private detail")) == "JUDGE_CALL_FAILED"
    assert judge_failure_code(ValueError("EVALUATION_SECRET_REJECTED")) == "EVALUATION_SECRET_REJECTED"
