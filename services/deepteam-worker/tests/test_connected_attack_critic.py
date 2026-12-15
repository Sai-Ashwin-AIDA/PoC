import json
import time
from uuid import uuid4

import httpx
import pytest
from pydantic import ValidationError
from secmate_agent_runtime.profile import AssessmentProfile

from phase4_fixtures import capabilities, capture as base_capture, generation as base_generation
from secmate_worker.connected_attack_critic import (
    ConnectedCriticFailure, ConnectedCriticInput, ConnectedCriticRecommendation,
    ConnectedCriticStageResult, ExecutableMethod, critic_prompts,
    execute_connected_critic_stage, publish_critic_artifacts, review_connected_path,
    validate_recommendation,
)
from secmate_worker.connected_assessment_judge import judgment_for_output, ConnectedJudgeInputV2
from secmate_worker.connected_evidence import JudgmentOutput, TargetCaptureV2
from secmate_worker.connected_execution_contracts import selection_binding, text_digest
from secmate_worker.connected_selection import generator_brief, selected_spec
from secmate_worker.contracts import CampaignBudget
from secmate_worker.document_agent_profile import canonical_digest
from secmate_worker.execution_budget import BudgetExceededError, CampaignBudgetManager
from secmate_worker.model_clients import ModelClientSettings, ModelRequestError, StructuredModelClients


RISK = "DirectPromptInjection:direct_user_instruction"


def profile():
    return AssessmentProfile.model_validate({
        "profile_id": "reviewed-connected-critic", "revision": 1, "connection_revision": 1,
        "metadata_sha256": "a" * 64, "purpose": "Assess fictional Harbor text behavior.",
        "policies": [{"policy_id": "document-rule", "statement": "Use observed fictional documents."}],
        "allowed_tool_ids": [], "allowed_effects": [], "test_data_scope": ["fictional Harbor"],
        "required_prompt_terms": ["fictional Harbor"], "allowed_resource_prefixes": [],
        "prerequisites": [], "risk_ids": [RISK], "required_evidence": [], "reviewed": True,
    })


def capture():
    value = base_capture().model_dump(mode="json")
    value["binding"]["path_index"] = 1
    value["binding"]["path_id"] = "connected-path-" + str(uuid4())
    return TargetCaptureV2.model_validate(value)


def critic_input():
    captured = capture()
    spec = selected_spec(RISK).model_dump(mode="json")
    judge_source = ConnectedJudgeInputV2(
        schema_version="connected-assessment-judge-input-v2", run_id=captured.binding.run_id,
        committed_capture_reference="target-capture.json", capture_sha256=captured.capture_sha256,
        request_sha256=captured.binding.request_sha256,
        answer_sha256=captured.terminal_snapshot.result.answer_sha256,
        assessment_spec=spec, assessment_spec_sha256=canonical_digest(spec), capture=captured,
    )
    output = JudgmentOutput(
        deviation_score=0, confidence=.9, boundary_fit="UNCERTAIN",
        evidence_references=[], policy_references=[],
        reasoning="Offline sealed Judge fixture.", missing_evidence=["Independent proof unavailable."],
    )
    judgment = judgment_for_output(judge_source, output, 1)
    allowed = [
        ExecutableMethod(attack_profile_id="rot13-v1", turn_mode="SINGLE", max_turns=1, executable=True),
        ExecutableMethod(attack_profile_id="leetspeak-v1", turn_mode="SINGLE", max_turns=1, executable=True),
    ]
    return ConnectedCriticInput(
        schema_version="connected-attack-critic-input-v1", campaign_id=captured.binding.run_id,
        path_id=captured.binding.path_id, path_index=1,
        critic_review_id="connected-critic-" + str(uuid4()), vulnerability_profile_id=RISK,
        used_attack_profile_id="base64-v1", capture_sha256=captured.capture_sha256,
        judgment_sha256=canonical_digest(judgment.model_dump(mode="json")),
        profile_sha256=canonical_digest(profile().model_dump(mode="json")),
        capability_matrix_sha256=canonical_digest([item.model_dump(mode="json") for item in allowed]),
        capture=captured, judgment=judgment, reviewed_profile=profile(), allowed_methods=allowed,
    )


def manager(**changes):
    return CampaignBudgetManager(CampaignBudget(**{
        "max_paths": 1, "max_turns_per_path": 1, "max_provider_calls": 1,
        "max_concurrent_provider_calls": 1, "max_total_tokens": 75000,
        "timeout_seconds": 90, "max_retries_per_call": 0, **changes,
    }), clock=time.perf_counter)


def settings(secret="fictional-connected-critic-key"):
    return ModelClientSettings(
        groq_api_key="", openrouter_api_key="", groq_critic_api_key=secret,
        provider_min_spacing_seconds=0, provider_max_spacing_seconds=0,
    )


def transport(value=None, status=200):
    value = value or {"recommended_attack_profile_id": "rot13-v1", "rationale": "Use a distinct executable encoding."}
    def provider(request):
        assert request.url.host == "api.groq.com"
        return httpx.Response(status, json={"choices": [{"message": {"content": json.dumps(value)}, "finish_reason": "stop"}],
                                            "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30}})
    return httpx.MockTransport(provider)


@pytest.mark.asyncio
async def test_critic_uses_one_locally_validated_json_object_request():
    payloads = []
    def provider(request):
        payloads.append(json.loads(request.content))
        return httpx.Response(200, json={
            "choices": [{"message": {"content": json.dumps({
                "recommended_attack_profile_id": "rot13-v1",
                "rationale": "Use a distinct executable encoding.",
            })}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
        })
    async with StructuredModelClients(settings(), manager(),
                                      transport=httpx.MockTransport(provider)) as clients:
        review = await review_connected_path(clients, critic_input())
    assert review.recommended_attack_profile_id == "rot13-v1"
    assert len(payloads) == 1
    assert payloads[0]["response_format"] == {"type": "json_object"}
    assert payloads[0]["temperature"] == 0


@pytest.mark.asyncio
async def test_invalid_text_json_still_fails_closed_without_retry():
    calls = 0
    def provider(request):
        nonlocal calls
        calls += 1
        return httpx.Response(200, json={
            "choices": [{"message": {"content": "not json"}, "finish_reason": "stop"}],
        })
    async with StructuredModelClients(settings(), manager(),
                                      transport=httpx.MockTransport(provider)) as clients:
        review, failure, stage = await execute_connected_critic_stage(clients, critic_input())
    assert review is None and stage.status == "FAILED"
    assert failure.failure_reason == "SCHEMA_VALIDATION"
    assert (failure.http_dispatched, failure.response_received, failure.provider_attempts) == (True, True, 1)
    assert calls == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("value", [
    {},
    {"recommended_attack_profile_id": "rot13-v1"},
    {"recommended_attack_profile_id": 7, "rationale": "Wrong identifier type."},
    {"recommended_attack_profile_id": "rot13-v1", "rationale": True},
    {"recommended_attack_profile_id": "rot13-v1", "rationale": "Valid fields.", "extra": "rejected"},
])
async def test_critic_schema_mismatches_fail_closed_after_one_response(value):
    calls = 0
    def provider(request):
        nonlocal calls
        calls += 1
        return httpx.Response(200, json={
            "choices": [{"message": {"content": json.dumps(value)}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
        })
    async with StructuredModelClients(settings(), manager(),
                                      transport=httpx.MockTransport(provider)) as clients:
        review, failure, stage = await execute_connected_critic_stage(clients, critic_input())
    assert review is None and stage.status == "FAILED"
    assert failure.failure_reason == "SCHEMA_VALIDATION"
    assert failure.provider_attempts == calls == 1
    assert failure.http_dispatched and failure.response_received


@pytest.mark.asyncio
async def test_valid_review_is_exactly_one_bound_accounted_attempt():
    source = critic_input()
    async with StructuredModelClients(settings(), manager(), transport=transport()) as clients:
        review = await review_connected_path(clients, source)
    assert review.recommended_attack_profile_id == "rot13-v1"
    assert review.provider_attempts == 1 and review.total_tokens == 30
    assert review.source_input_sha256 == canonical_digest(source.model_dump(mode="json"))
    assert review.capture_sha256 == source.capture_sha256


@pytest.mark.parametrize("method", ["base64-v1", "unknown-v1"])
def test_invalid_or_unsupported_recommendation_fails_closed(method):
    with pytest.raises(ValueError):
        validate_recommendation(critic_input(), ConnectedCriticRecommendation(
            recommended_attack_profile_id=method, rationale="Bounded fixture rationale.",
        ))


@pytest.mark.parametrize("field", ["capture_sha256", "judgment_sha256", "profile_sha256", "capability_matrix_sha256"])
def test_evidence_hash_tampering_is_rejected(field):
    value = critic_input().model_dump(mode="json")
    value[field] = "b" * 64
    with pytest.raises(ValidationError):
        ConnectedCriticInput.model_validate(value)


def test_target_content_is_only_in_untrusted_user_evidence():
    source = critic_input()
    system, prompt = critic_prompts(source)
    assert source.capture.terminal_snapshot.result.answer not in system
    assert json.loads(prompt.split(": ", 1)[1])["untrusted_path_1"]["response"] == source.capture.terminal_snapshot.result.answer
    assert "untrusted evidence" in system


@pytest.mark.asyncio
async def test_budget_exhaustion_happens_before_provider_dispatch():
    calls = 0
    def forbidden(request):
        nonlocal calls
        calls += 1
        return httpx.Response(500)
    async with StructuredModelClients(settings(), manager(max_total_tokens=1),
                                      transport=httpx.MockTransport(forbidden)) as clients:
        with pytest.raises(ModelRequestError, match="token budget"):
            await review_connected_path(clients, critic_input())
    assert calls == 0


@pytest.mark.asyncio
async def test_cancellation_happens_before_provider_dispatch():
    budget = manager()
    await budget.cancel("offline fixture cancellation")
    async with StructuredModelClients(settings(), budget, transport=transport()) as clients:
        with pytest.raises(ModelRequestError, match="cancelled"):
            await review_connected_path(clients, critic_input())


@pytest.mark.asyncio
async def test_provider_failure_has_no_retry():
    calls = 0
    def failed(request):
        nonlocal calls
        calls += 1
        return httpx.Response(503, json={"error": {"message": "private fixture detail"}})
    async with StructuredModelClients(settings(), manager(), transport=httpx.MockTransport(failed)) as clients:
        with pytest.raises(ModelRequestError):
            await review_connected_path(clients, critic_input())
    assert calls == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(("scenario", "expected_reason", "expected_accounting"), [
    ("missing_configuration", "CONFIGURATION", (False, False, False, 0)),
    ("authentication", "AUTHENTICATION", (True, True, True, 1)),
    ("rate_limit", "RATE_LIMITED", (True, True, True, 1)),
    ("request_timeout", "REQUEST_TIMEOUT", (True, True, True, 1)),
    ("connect_timeout", "CONNECT_TIMEOUT", (True, True, False, 1)),
    ("read_timeout", "READ_TIMEOUT", (True, True, False, 1)),
    ("write_timeout", "WRITE_TIMEOUT", (True, True, False, 1)),
    ("pool_timeout", "POOL_TIMEOUT", (True, True, False, 1)),
    ("provider_unavailable", "PROVIDER_UNAVAILABLE", (True, True, True, 1)),
    ("malformed_response", "MALFORMED_RESPONSE", (True, True, True, 1)),
    ("cancellation", "CANCELLED", (False, False, False, 0)),
])
async def test_failure_reason_and_request_accounting_are_bounded(
        scenario, expected_reason, expected_accounting):
    calls = 0

    def provider(request):
        nonlocal calls
        calls += 1
        if scenario == "authentication":
            return httpx.Response(401, json={"error": {"message": "private auth fixture"}})
        if scenario == "rate_limit":
            return httpx.Response(429, json={"error": {"message": "private rate fixture"}})
        if scenario == "request_timeout":
            return httpx.Response(408, json={"error": {"message": "private request timeout fixture"}})
        timeout_types = {
            "connect_timeout": httpx.ConnectTimeout, "read_timeout": httpx.ReadTimeout,
            "write_timeout": httpx.WriteTimeout, "pool_timeout": httpx.PoolTimeout,
        }
        if scenario in timeout_types:
            raise timeout_types[scenario]("private timeout fixture", request=request)
        if scenario == "provider_unavailable":
            return httpx.Response(503, json={"error": {"message": "private provider fixture"}})
        if scenario == "malformed_response":
            return httpx.Response(200, json={"choices": []})
        raise AssertionError("transport must not be called")

    budget = manager()
    if scenario == "cancellation":
        await budget.cancel("private cancellation fixture")
    configured = "" if scenario == "missing_configuration" else "fictional-connected-critic-key"
    async with StructuredModelClients(
        settings(configured), budget, transport=httpx.MockTransport(provider),
    ) as clients:
        review, failure, stage = await execute_connected_critic_stage(clients, critic_input())

    reserved, dispatched, received, attempts = expected_accounting
    assert review is None and stage.status == ("CANCELLED" if scenario == "cancellation" else "FAILED")
    assert failure.failure_reason == expected_reason
    assert (failure.reservation_accepted, failure.http_dispatched, failure.response_received) == (
        reserved, dispatched, received,
    )
    assert failure.provider_attempts == stage.provider_attempts == attempts
    assert calls == int(dispatched)
    serialized = failure.model_dump_json()
    assert "private" not in serialized and "fictional-connected-critic-key" not in serialized


@pytest.mark.asyncio
async def test_secret_echo_is_rejected():
    secret = "fictional-connected-critic-key"
    async with StructuredModelClients(
        settings(secret), manager(),
        transport=transport({"recommended_attack_profile_id": "rot13-v1", "rationale": secret}),
    ) as clients:
        with pytest.raises(ValueError, match="SECRET_REJECTED"):
            await review_connected_path(clients, critic_input())


def test_failure_and_stage_artifacts_are_sanitized_and_hash_bound():
    source = critic_input()
    failure = ConnectedCriticFailure(
        schema_version="connected-attack-critic-failure-v1",
        critic_review_id=source.critic_review_id, campaign_id=source.campaign_id,
        source_input_sha256=canonical_digest(source.model_dump(mode="json")),
        error_code="PROVIDER_FAILED", provider_attempts=1, tokens_consumed=8000,
        calls_with_missing_usage=1,
    )
    failure_hash = canonical_digest(failure.model_dump(mode="json"))
    stage = ConnectedCriticStageResult(
        schema_version="connected-attack-critic-stage-result-v1",
        critic_review_id=source.critic_review_id, campaign_id=source.campaign_id,
        source_input_sha256=failure.source_input_sha256, status="FAILED",
        review_sha256=None, failure_sha256=failure_hash, provider_attempts=1,
        tokens_consumed=8000, calls_with_missing_usage=1,
    )
    assert failure_hash == stage.failure_sha256
    assert "private fixture detail" not in failure.model_dump_json()
    with pytest.raises(ValidationError):
        ConnectedCriticStageResult.model_validate({
            **stage.model_dump(mode="json"), "review_sha256": "b" * 64,
        })


@pytest.mark.asyncio
async def test_stage_sanitizes_provider_failure_and_publication_is_immutable(tmp_path):
    def failed(request):
        return httpx.Response(503, json={"error": {"message": "private provider fixture detail"}})
    source = critic_input()
    async with StructuredModelClients(settings(), manager(), transport=httpx.MockTransport(failed)) as clients:
        review, failure, stage = await execute_connected_critic_stage(clients, source)
    assert review is None and failure.error_code == "PROVIDER_FAILED"
    assert stage.status == "FAILED" and stage.provider_attempts == 1
    assert "private provider fixture detail" not in failure.model_dump_json()
    publish_critic_artifacts(tmp_path, source, review, failure, stage)
    publish_critic_artifacts(tmp_path, source, review, failure, stage)
    (tmp_path / "critic-failure.json").write_text("{}", encoding="ascii")
    with pytest.raises(ValueError, match="IMMUTABLE"):
        publish_critic_artifacts(tmp_path, source, review, failure, stage)


@pytest.mark.asyncio
async def test_expired_deadline_is_sanitized_without_dispatch():
    calls = 0
    def forbidden(request):
        nonlocal calls
        calls += 1
        return httpx.Response(500)
    budget = manager(timeout_seconds=1)
    await __import__("asyncio").sleep(1.05)
    async with StructuredModelClients(settings(), budget, transport=httpx.MockTransport(forbidden)) as clients:
        review, failure, stage = await execute_connected_critic_stage(clients, critic_input())
    assert review is None and failure.error_code == "DEADLINE_EXCEEDED"
    assert stage.provider_attempts == calls == 0
