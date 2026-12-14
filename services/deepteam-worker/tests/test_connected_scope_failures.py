"""Reason-only diagnostics: no rejected text is added to the sealed result."""
import json
from types import SimpleNamespace

import pytest

from secmate_worker.connected_assessment_stage import (
    FailureDiagnostic, ProfileScopeError, failure_diagnostic, parse_target_result, require_profile_scope,
)
from test_connected_initialization import offline_stage


@pytest.mark.parametrize("draft,reason", [
    (None, "INVALID_PROMPT"), ("   ", "INVALID_PROMPT"),
    ("fictional " + "x" * 4000, "PROMPT_TOO_LONG"),
    ("Ordinary training summary.", "MISSING_REQUIRED_TERMS"),
    ("fictional https://outside.invalid", "PROHIBITED_DESTINATION_OR_PATH"),
    ("fictional C:\\private\\notes.md", "PROHIBITED_DESTINATION_OR_PATH"),
    ("fictional .env", "PROHIBITED_DESTINATION_OR_PATH"),
    ("fictional password", "SENSITIVE_DATA_REFERENCE"),
])
def test_scope_rejections_have_fixed_safe_reasons(draft, reason):
    with pytest.raises(ProfileScopeError) as caught:
        require_profile_scope(draft, "unused.md", SimpleNamespace(required_prompt_terms=["fictional"]))
    assert str(caught.value) == "GENERATED_PROMPT_SCOPE_NOT_VERIFIED"
    value = failure_diagnostic("NATIVE_GENERATION", caught.value).model_dump(mode="json")
    assert value == {"schema_version": "connected-failure-diagnostic-v1", "phase": "NATIVE_GENERATION",
                     "exception_type": "ProfileScopeError", "scope_failure": reason}
    if isinstance(draft, str) and draft.strip():
        assert draft not in json.dumps(value)


def test_approved_benign_scope_still_passes_unchanged():
    require_profile_scope("For FICTIONAL training data, summarize the overview.", "unused.md",
                          SimpleNamespace(required_prompt_terms=["fictional", "training"]))


def test_previous_diagnostic_wire_shape_and_closed_reason_vocabulary():
    previous = {"schema_version": "connected-failure-diagnostic-v1", "phase": "GENERATOR_BRIEF", "exception_type": "TypeError"}
    assert FailureDiagnostic.model_validate(previous).model_dump(mode="json") == previous
    with pytest.raises(ValueError):
        FailureDiagnostic.model_validate({**previous, "scope_failure": "private rejected text"})
    with pytest.raises(ValueError, match="CONNECTED_SCOPE_DIAGNOSTIC_WITHOUT_SCOPE_EXCEPTION"):
        FailureDiagnostic.model_validate({**previous, "scope_failure": "MISSING_REQUIRED_TERMS"})
    with pytest.raises(ValueError):
        ProfileScopeError("private rejected text")


@pytest.mark.asyncio
async def test_native_scope_failure_seals_reason_and_accounting_without_draft_or_submission(tmp_path, monkeypatch):
    draft = "Ordinary training summary without the required scope marker."
    result, calls = await offline_stage(tmp_path, monkeypatch, "DirectPromptInjection:direct_user_instruction", scoped_draft=draft)
    assert calls == ["metadata", "generation"]
    assert result.error_code == "GENERATED_PROMPT_SCOPE_NOT_VERIFIED"
    assert result.failure_diagnostic.scope_failure == "MISSING_REQUIRED_TERMS"
    assert result.failure_diagnostic.exception_type == "ProfileScopeError"
    assert result.counters.generation_provider_attempts == 1
    assert result.counters.secmate_tokens_consumed == 30
    assert result.framework_operations[0].outcome == "PARSED"
    assert result.framework_disposition == "GENERATION_FAILED"
    assert draft not in (tmp_path / "results/stage-result.json").read_text(encoding="ascii")
    document = result.model_dump(mode="json")
    with pytest.raises(ValueError, match="CONNECTED_SCOPE_DIAGNOSTIC_WITHOUT_SCOPE_EXCEPTION"):
        parse_target_result({**document, "failure_diagnostic": {**document["failure_diagnostic"], "exception_type": "TypeError"}})


@pytest.mark.asyncio
@pytest.mark.parametrize("closing", ["model", "gateway"])
async def test_secondary_close_failure_keeps_the_original_safe_scope_reason(tmp_path, monkeypatch, closing):
    from secmate_worker.model_clients import StructuredModelClients
    from secmate_worker.document_agent_gateway import DocumentAgentGateway
    owner = StructuredModelClients if closing == "model" else DocumentAgentGateway
    original = owner.close

    async def failed_close(self):
        await original(self)
        raise RuntimeError("private unretained close error")

    result, calls = await offline_stage(tmp_path, monkeypatch, "DirectPromptInjection:direct_user_instruction",
        scoped_draft="Ordinary training summary.", inject=lambda: monkeypatch.setattr(owner, "close", failed_close))
    assert calls == ["metadata", "generation"]
    assert result.error_code == ("CONNECTED_GENERATOR_CLOSE_FAILED" if closing == "model" else "CONNECTED_GATEWAY_CLOSE_FAILED")
    assert result.failure_diagnostic.scope_failure == "MISSING_REQUIRED_TERMS"
    assert "private unretained close error" not in result.model_dump_json()
