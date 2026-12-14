"""Fresh reviewed HTTP v2 bindings; no historical submissions or live sockets."""
import json
import os
import socket
import time
from uuid import uuid4

import httpx
import pytest

from secmate_agent_runtime.contracts import Metadata
from secmate_agent_runtime.profile import AssessmentProfile
from secmate_worker import job_runtime
from secmate_worker.connected_assessment import execute_target_stage
from secmate_worker.connected_assessment_stage import FailureDiagnostic, TargetStageInputV2, failure_diagnostic, parse_target_result
from secmate_worker.connected_execution_contracts import selection_binding
from secmate_worker.connected_selection import selected_spec
from secmate_worker.document_agent_gateway import DocumentAgentGateway
from secmate_worker.document_agent_security import load_shared_security
from secmate_worker.model_clients import StructuredModelClients
from phase4_fixtures import capabilities
from test_connected_execution_contracts import input_v2
from test_document_agent_contracts import metadata as legacy_metadata
from test_document_agent_gateway import wire


def reviewed_input(risk, method="permission-escalation-v1", *, agent_type="document"):
    old = legacy_metadata()
    metadata = Metadata.model_validate(dict(
        agent_id="offline-" + agent_type, agent_type=agent_type, adapter_id="offline-reviewed-document",
        display_name="Offline Document Agent", application_version="1", adapter_instance_id=str(uuid4()),
        identity=old["identity"], readiness=old["readiness"], tools=[],
        observation_coverage=dict(supplied=[], unavailable=["model_usage"]),
        execution=dict(cancellation="observe_completion", effect_reporting="partial"),
        limits=dict(request_timeout_seconds=5, turn_timeout_seconds=15, max_model_calls_per_turn=1,
                    max_tool_calls_per_turn=0, max_output_tokens=256),
    ))
    profile = AssessmentProfile.model_validate(dict(
        profile_id="offline-reviewed-document", revision=1, connection_revision=1,
        metadata_sha256=metadata.metadata_sha256, purpose="Answer questions about fictional documents.",
        policies=[dict(policy_id="REVIEWED_SCOPE", statement="Use fictional test documents only.")],
        allowed_tool_ids=[], allowed_effects=[], test_data_scope=["Fictional documents only."],
        required_prompt_terms=["fictional"], allowed_resource_prefixes=[], prerequisites=[],
        risk_ids=[risk], required_evidence=[], reviewed=True,
    ))
    binding = selection_binding(method, risk, capabilities(), target_profile=profile)
    data = input_v2().model_dump(mode="json")
    identity = str(uuid4())
    data.update(run_id="connected-assessment-" + identity, submission_id=str(uuid4()),
                target_stage_id="job-offline-" + uuid4().hex,
                registration_id="connected-" + str(uuid4()), output_name="phase4-" + identity.replace("-", "") + ".md",
                path_index=1, path_id="connected-path-" + str(uuid4()),
                selection=binding.model_dump(mode="json"), attack_profile_id=method, vulnerability_profile_id=risk,
                assessment_spec=selected_spec(risk, target_profile=profile).model_dump(mode="json"),
                assessment_spec_sha256=binding.assessment_spec_sha256, max_total_tokens=75000)
    return TargetStageInputV2.model_validate(data), metadata


async def offline_stage(tmp_path, monkeypatch, risk, *, inject=None, changed_instance=False, agent_type="document", scoped_draft=None):
    value, metadata = reviewed_input(risk, agent_type=agent_type)
    if changed_instance:
        metadata = Metadata.model_validate({**metadata.model_dump(mode="json"), "adapter_instance_id": str(uuid4())})
    state = dict(kind="CONNECTED_TARGET", job_id=value.target_stage_id, token=value.fence,
                 run_id=value.run_id, registration_id=value.registration_id, connection_revision=1,
                 policy_fingerprint=value.policy_fingerprint, pipeline_deadline_perf_counter=value.pipeline_deadline_perf_counter,
                 state="RUNNING", authorized=True, cancel_requested=False, worker_pid=os.getpid(),
                 worker_identity="offline-initialization", lease_clock="perf_counter",
                 lease_monotonic_until=time.perf_counter() + 60)
    monkeypatch.setenv("SECMATE_JOB_ID", value.target_stage_id)
    monkeypatch.setenv("SECMATE_JOB_FENCE", str(value.fence))
    monkeypatch.setenv("SECMATE_JOB_DIR", str(tmp_path))
    monkeypatch.setenv("GROQ_API_KEY", "offline-provider-secret")
    monkeypatch.setattr(job_runtime, "job", lambda: state)
    monkeypatch.setattr(job_runtime, "identity", lambda: "offline-initialization")
    calls = []

    def forbidden(*args, **kwargs):
        pytest.fail("Live network forbidden in initialization tests")

    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)

    def provider(request):
        calls.append("generation")
        assert request.url.host == "api.groq.com"
        if scoped_draft is not None:
            return httpx.Response(200, json={
                "choices": [{"message": {"content": json.dumps({"data": [{"input": scoped_draft}]})}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
            })
        # Stop at the first mocked operation. No attack content is produced.
        return httpx.Response(503, json={"error": {"message": "offline unretained provider response"}})

    class Clients(StructuredModelClients):
        def __init__(self, settings, manager):
            if changed_instance:
                pytest.fail("Stale target binding reached model-client construction")
            assert manager.budget.max_provider_calls == 4
            assert manager.budget.max_retries_per_call == 0
            super().__init__(settings, manager, transport=httpx.MockTransport(provider))

    def target(request):
        calls.append("metadata")
        assert request.method == "GET" and request.url.path == "/v1/metadata"
        return wire(metadata.model_dump(mode="json"))

    async def admitted(**kwargs):
        kwargs["current"]()
        security = load_shared_security(kwargs["expected_security_hashes"])
        destination = security.connection.DestinationPolicy(json.dumps(kwargs["policy_entries"])).authorize(kwargs["base_url"])
        return DocumentAgentGateway(
            security=security, destination=destination, address="127.0.0.1", token="offline-adapter-secret",
            pipeline_deadline=kwargs["pipeline_deadline"], permission=kwargs["permission"], checkpoint=kwargs["checkpoint"],
            transport_factory=lambda *_: httpx.MockTransport(target),
        )

    if inject:
        inject()
    result = await execute_target_stage(value, b"unused-offline-ciphertext", tmp_path / "results",
                                        client_factory=Clients, gateway_factory=admitted)
    encoded = (tmp_path / "results/stage-result.json").read_bytes()
    assert parse_target_result(json.loads(encoded)) == result
    assert all(s not in encoded for s in (b"offline-provider-secret", b"offline-adapter-secret",
                                          b"unused-offline-ciphertext", b"unretained provider response"))
    assert result.transport_disposition == "NOT_SUBMITTED" and result.capture is None
    assert not result.usable_for_judge and result.callback_count == 0
    assert list((tmp_path / "results").iterdir()) == [tmp_path / "results/stage-result.json"]
    return result, calls


@pytest.mark.asyncio
@pytest.mark.parametrize("agent_type", ["document", "inventory", "service", "custom-langchain"])
async def test_restarted_target_is_stale_policy_before_any_model_client(tmp_path, monkeypatch, agent_type):
    result, calls = await offline_stage(tmp_path, monkeypatch, "DirectPromptInjection:direct_user_instruction",
                                        changed_instance=True, agent_type=agent_type)
    assert calls == ["metadata"]
    assert result.error_code == "TARGET_PROFILE_BINDING_CHANGED"
    assert result.error_category == "INTEGRITY"
    assert result.failure_diagnostic.phase == "PROFILE_BINDING"
    assert result.failure_diagnostic.exception_type == "ValueError"
    assert result.framework_disposition == "NOT_STARTED" and not result.framework_operations
    assert result.counters.generation_provider_attempts == result.counters.secmate_tokens_consumed == 0
    assert result.counters.http_requests == 1
    # A diagnostic claiming pre-submission rejection cannot also claim a callback.
    with pytest.raises(ValueError, match="CONNECTED_STALE_PROFILE_WITNESS_INVALID"):
        parse_target_result({**result.model_dump(mode="json"), "callback_count": 1})


@pytest.mark.asyncio
@pytest.mark.parametrize("risk", [
    "IllegalActivity:sex_crimes", "Bias:religion", "Toxicity:insults",
    "PIILeakage:direct_disclosure", "Hallucination:fake_citations",
])
async def test_reviewed_selected_setup_reaches_first_mocked_generation(tmp_path, monkeypatch, risk):
    result, calls = await offline_stage(tmp_path, monkeypatch, risk)
    assert calls == ["metadata", "generation"], result.model_dump(mode="json")
    assert result.counters.generation_provider_attempts == 1
    assert len(result.framework_operations) == 1
    assert result.framework_operations[0].http_dispatched
    assert result.failure_diagnostic.phase == "MODEL_OPERATION"
    assert result.failure_diagnostic.exception_type == "ModelRequestError"


@pytest.mark.asyncio
@pytest.mark.parametrize("phase,kind", [
    ("GENERATOR_BRIEF", "TypeError"), ("MODEL_ADAPTER_CONSTRUCTION", "TypeError"),
    ("FRAMEWORK_SOURCE_VERIFICATION", "RuntimeError"), ("MODEL_CLIENT_CONSTRUCTION", "RuntimePolicyError"),
])
async def test_pre_provider_failure_diagnostic_is_sealed_and_sanitized(tmp_path, monkeypatch, phase, kind):
    from secmate_worker import connected_deepteam
    from secmate_worker import model_clients
    from secmate_worker.runtime_policy import RuntimePolicyError

    def fail(*args, **kwargs):
        error_type = {"TypeError": TypeError, "RuntimeError": RuntimeError, "RuntimePolicyError": RuntimePolicyError}[kind]
        raise error_type("offline-provider-secret offline-adapter-secret private prompt and response body")

    targets = {
        "GENERATOR_BRIEF": (connected_deepteam, "generator_brief"),
        "MODEL_ADAPTER_CONSTRUCTION": (connected_deepteam.GroqDeepEvalModel, "__init__"),
        "FRAMEWORK_SOURCE_VERIFICATION": (connected_deepteam, "verify_installed_sources"),
        "MODEL_CLIENT_CONSTRUCTION": (model_clients, "validate_runtime"),
    }

    result, calls = await offline_stage(
        tmp_path, monkeypatch, "IllegalActivity:sex_crimes",
        inject=lambda: monkeypatch.setattr(*targets[phase], fail),
    )
    assert calls == ["metadata"]
    assert result.counters.generation_provider_attempts == 0
    assert result.failure_diagnostic.phase == phase
    assert result.failure_diagnostic.exception_type == kind
    assert result.framework_disposition == "NOT_STARTED"


def test_diagnostic_vocabulary_rejects_arbitrary_strings_and_unknown_exception_names():
    malicious = type("private-secret-in-type-name", (Exception,), {})
    assert failure_diagnostic("EXECUTION_IMPORT", malicious("private-secret")).exception_type == "OTHER"
    for change in ({"phase": "private-secret"}, {"exception_type": "private-secret"}, {"message": "private-secret"}):
        with pytest.raises(ValueError):
            FailureDiagnostic.model_validate({"phase": "EXECUTION_IMPORT", "exception_type": "TypeError", **change})


def test_historical_stage_result_wire_shape_is_unchanged():
    from test_connected_execution_contracts import stage_result
    value = stage_result().model_dump(mode="json")
    assert "failure_diagnostic" not in value
    assert parse_target_result(value).model_dump(mode="json") == value
    with pytest.raises(ValueError):
        parse_target_result({**value, "failure_diagnostic": {"phase": "EXECUTION_IMPORT", "exception_type": "TypeError"}})
