"""Managed initialization with fresh stores, frozen v2 input and no live sockets."""
import json
import os
import sys
import traceback
from uuid import uuid4

import pytest

from secmate_agent_runtime.contracts import Metadata
from secmate_agent_runtime.profile import AssessmentProfile
from secmate_api import jobs
from secmate_api.connected_assessment_contracts import StartConnectedAssessment
from secmate_api.run_store import RunStoreError
from test_connected_assessments import connected, request
from test_universal_profiles import profile, wire_metadata


def test_scope_message_uses_only_fixed_reasons_and_does_not_invent_non_delivery():
    from types import SimpleNamespace
    from secmate_api.connected_assessments import target_stage_message
    for transport in ("NOT_SUBMITTED", "UNKNOWN", "SETTLED"):
        result = SimpleNamespace(error_code="GENERATED_PROMPT_SCOPE_NOT_VERIFIED", transport_disposition=transport,
                                 failure_diagnostic=SimpleNamespace(scope_failure="private rejected prompt"))
        message = target_stage_message(result)
        assert "private rejected prompt" not in message
        assert ("No target submission was made" in message) is (transport == "NOT_SUBMITTED")


@pytest.mark.parametrize("failure,recovery", [("brief", False), ("provider", False), ("brief", True), ("metadata", False), ("scope", False), ("scope", True)])
def test_managed_reviewed_initialization_failure_publishes_safe_diagnostic(connected, monkeypatch, failure, recovery):
    service, registry, target_id, protector, notifications, client = connected
    metadata = wire_metadata(())
    served_metadata = {**metadata, "adapter_instance_id": str(uuid4())} if failure == "metadata" else metadata
    registry.store.settle_check(target_id, 1, registry.policy.fingerprint,
                               metadata=Metadata.model_validate(metadata), error_code=None)
    checked = registry.project(registry.get(target_id)).model_dump(mode="json")
    reviewed = {**profile(checked), "risk_ids": ["IllegalActivity:sex_crimes"]}
    registry.profiles.put(target_id, AssessmentProfile.model_validate(reviewed))
    settings = service.settings()
    settings.groq_critic_api_key = "fixture-critic-key"
    settings.groq_critic_configured = True
    stages = []
    sealed_results = []
    class SimulatedControllerCrash(BaseException):
        pass
    failures = []
    original_fail = service._fail
    def capture_failure(session):
        error = sys.exception()
        failures.append((type(error).__name__, [(f.name, f.lineno) for f in traceback.extract_tb(error.__traceback__)]))
        return original_fail(session)
    monkeypatch.setattr(service, "_fail", capture_failure)
    probe = r'''
import asyncio, json, socket, sys
import httpx
from secmate_worker import job_runtime, model_clients
from secmate_worker.document_agent_gateway import DocumentAgentGateway
from secmate_worker.document_agent_security import load_shared_security
# Windows Proactor creates its local socketpair when the loop is constructed.
# Construct it before denying all new socket connections; provider/target HTTP
# remains mocked and the guarded main() uses exactly this fresh loop.
loop = asyncio.new_event_loop()
asyncio.get_event_loop_policy().new_event_loop = lambda: loop
def denied(*args, **kwargs):
    raise AssertionError("Live network forbidden")
socket.socket.connect = denied
socket.socket.connect_ex = denied
socket.socket.sendto = denied
socket.getaddrinfo = denied
def provider(request):
    assert request.url.host == "api.groq.com"
    if FAIL_SCOPE:
        return httpx.Response(200, json={"choices":[{"message":{"content":json.dumps({"data":[{"input":"Ordinary training summary."}]})},"finish_reason":"stop"}],
            "usage":{"prompt_tokens":10,"completion_tokens":20,"total_tokens":30}})
    return httpx.Response(503, json={"error":{"message":"fixture-generator-key private response"}})
real_clients = model_clients.StructuredModelClients
class OfflineClients(real_clients):
    def __init__(self, settings, budget):
        assert budget.budget.max_provider_calls == 4
        assert budget.budget.max_retries_per_call == 0
        assert budget.budget.max_total_tokens == 100000
        super().__init__(settings, budget, transport=httpx.MockTransport(provider))
        if FAIL_BRIEF:
            # Inject after main() has consumed its short-lived private frame.
            # Native imports here follow the real initialization order.
            from secmate_worker import connected_deepteam
            def bad_brief(*args, **kwargs):
                raise TypeError("fixture-generator-key fixture-adapter-secret private prompt and local secret")
            connected_deepteam.generator_brief = bad_brief
model_clients.StructuredModelClients = OfflineClients
async def admitted(**kwargs):
    kwargs["current"]()
    security = load_shared_security(kwargs["expected_security_hashes"])
    destination = security.connection.DestinationPolicy(json.dumps(kwargs["policy_entries"])).authorize(kwargs["base_url"])
    class WireStream(httpx.AsyncByteStream):
        async def __aiter__(self):
            yield METADATA_JSON
    def target(request):
        assert request.method == "GET" and request.url.path == "/v1/metadata"
        return httpx.Response(200, headers={"content-type":"application/json"}, stream=WireStream())
    return DocumentAgentGateway(
        security=security, destination=destination, address="127.0.0.1", token="fixture-adapter-secret",
        pipeline_deadline=kwargs["pipeline_deadline"], permission=kwargs["permission"],
        checkpoint=kwargs["checkpoint"], transport_factory=lambda *_: httpx.MockTransport(target))
DocumentAgentGateway.admitted = admitted
from secmate_worker.connected_assessment import main
main()
'''.replace("METADATA_JSON", repr(json.dumps(served_metadata).encode("utf-8"))).replace("FAIL_BRIEF", repr(failure == "brief")).replace("FAIL_SCOPE", repr(failure == "scope"))

    def launch(session, input_path, *, judge=False, critic=False, record=None):
        assert not judge and not critic
        stages.append("target")
        process = session.launch(
            [str(service.worker_python), "-c", probe, "--input", str(input_path),
             "--output", str(service.repository.root / session.run_id)],
            env={**os.environ, "GROQ_API_KEY": settings.groq_api_key},
            private_handoff=service._handoff(record),
        )
        streams = process.communicate(timeout=120)
        assert streams == (b"", b"")
        assert process.returncode == 1
        sealed_results.append(service._verified(session, "stage-result.json"))
        # Diagnostics are bytes inside the completion seal, not a side file.
        path = session.directory / "results/stage-result.json"
        original = path.read_bytes()
        path.write_bytes(original + b"\n")
        try:
            with pytest.raises(RunStoreError, match="artifacts changed"):
                service._verified(session, "stage-result.json")
        finally:
            path.write_bytes(original)
        assert session.terminate()
        if recovery:
            raise SimulatedControllerCrash()
        return process

    monkeypatch.setattr(service, "_launch", launch)
    accepted = service.start(StartConnectedAssessment.model_validate(request(
        target_id, attack_profile_id="permission-escalation-v1", vulnerability_profile_id="IllegalActivity:sex_crimes",
        execution_mode="ADAPTIVE", max_paths=2, max_total_tokens=100000,
    )), str(uuid4()))
    admission = json.loads((service.repository.root / accepted.run_id / "admission.json").read_bytes())
    assert admission["schema_version"] == "connected-admission-v5"
    assert admission["campaign_limits"]["requested_paths"] == 2
    assert admission["campaign_limits"]["max_critic_retries"] == 0
    function, arguments = notifications.pop()
    if recovery:
        try:
            function(*arguments)
        except SimulatedControllerCrash:
            pass
        else:
            pytest.fail(f"Simulated publication crash boundary was not reached: {stages}, {failures}")
        original = service.sessions[accepted.run_id]
        assert original.state()["state"] == "RESULT_READY"
        monkeypatch.setattr(jobs, "_epoch", "offline-initialization-restart-" + uuid4().hex)
        service.ledger.reconcile({"CONNECTED_TARGET": service.repository.root})
        restored = service.ledger.get(original.job_id)
        assert restored["state"] == "RESULT_READY"
        def forbidden(*args, **kwargs):
            pytest.fail("Recovery repeated the worker or provider operation")
        monkeypatch.setattr(jobs.subprocess, "Popen", forbidden)
        service.recover(jobs.JobSession(service.ledger, restored))
    else:
        function(*arguments)
    result = service.get(accepted.run_id)
    assert result.status == "FAILED" and result.error_category == ("INTEGRITY" if failure == "metadata" else "GENERATION"), (stages, failures)
    assert result.paths[0].status == "FAILED" and result.paths[1].status == "PENDING"
    assert result.critic_transitions[0].status == "PENDING"
    assert result.generation_provider_attempts == (1 if failure in {"provider", "scope"} else 0)
    assert not service.ledger.active() and stages == ["target"] and not notifications
    session = service.sessions[result.run_id]
    sealed, = sealed_results
    parsed = service.models.parse_target_result(sealed)
    assert parsed.run_id == result.run_id and parsed.target_stage_id == session.job_id
    assert parsed.failure_diagnostic.phase == {"brief": "GENERATOR_BRIEF", "provider": "MODEL_OPERATION", "metadata": "PROFILE_BINDING", "scope": "NATIVE_GENERATION"}[failure]
    assert parsed.failure_diagnostic.exception_type == {"brief": "TypeError", "provider": "ModelRequestError", "metadata": "ValueError", "scope": "ProfileScopeError"}[failure]
    if failure == "metadata":
        assert result.error_code == "TARGET_PROFILE_BINDING_CHANGED"
        assert "Check its connection and review/save its assessment policy" in result.error_message
        assert "No target submission was made" in result.error_message
    if failure == "scope":
        assert result.error_code == "GENERATED_PROMPT_SCOPE_NOT_VERIFIED"
        assert parsed.failure_diagnostic.scope_failure == "MISSING_REQUIRED_TERMS"
        assert "omitted required terms" in result.error_message
        assert "No target submission was made for this path" in result.error_message
        assert "Ordinary training summary." not in json.dumps(sealed)
    assert parsed.counters.http_requests == 1 and parsed.callback_count == 0 and parsed.capture is None
    raw = json.dumps(sealed)
    for secret in (settings.groq_api_key, "fixture-adapter-secret", "private prompt", "private response"):
        assert secret not in raw
