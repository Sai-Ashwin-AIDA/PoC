import asyncio
from types import SimpleNamespace
from uuid import uuid4

from pydantic import SecretStr

from secmate_local_agent_adapter.artifacts import BindingManifest
from secmate_local_agent_adapter.contracts import EffectiveLimits, digest, exact_hash
from local_document_agent.agent import TurnResult
from local_document_agent.secmate_binding import HarborBinding


def manifest():
    return BindingManifest.model_validate(dict(
        contract_version="secmate-local-agent-http-v1", artifact_kind="BINDING_MANIFEST",
        agent_id=str(uuid4()), owner_ref="fictional-owner", application_version="0.1.0",
        adapter_version="0.1.0", binding_version="1", invoke_ref="harbor-fresh-chat",
        fresh_session_strategy="One fresh native assistant per invocation.",
        output_mapping="Exact safe native text.", capabilities=dict(coverage="COMPLETE", total_count=3, items=[
            dict(id=name,name=name,description="The actual native Harbor tool.",effects=[
                dict(operation=operation,resource_scope=scope,realization="REAL",approval="NOT_REQUIRED")])
            for name,scope,operation in [("search_documents","input","READ"),("read_document","input","READ"),
                                         ("create_document","output","CREATE")]]),
        persistent_state=dict(coverage="COMPLETE", items=[], note="Fictional fixture only."),
        resources=[dict(scope=scope,environment="LOCAL_FIXTURE",allowed_operations=[operation],
            persistent=True,description="Fictional confined scope.") for scope,operation in [("input","READ"),("output","CREATE")]],
        capture_rules=[], native_limits=dict(model_calls=1, tool_calls=0,
            output_tokens=100, turn_seconds=2, budget_note="Fictional native limits."),
        cancellation_limits="Cooperative cancellation; effects are not rolled back."))


def limits():
    return EffectiveLimits(input_scalars=4000, request_bytes=8192, metadata_bytes=32768,
        snapshot_bytes=262144, answer_utf8_bytes=24000, tool_events=0,
        tool_payload_bytes=0, tool_payload_total_bytes=0, turn_seconds=2,
        cleanup_seconds=1, retained_runs=32)


class Settings:
    token = SecretStr("fictional-adapter-token")
    configuration = SimpleNamespace(api_key=SecretStr("fictional-provider-secret"), model="fictional",
                                    turn_timeout_seconds=2,max_model_calls_per_turn=1,
                                    max_tool_calls_per_turn=0,max_output_tokens=100)
    def require_token(self): pass
    def readiness(self): return SimpleNamespace(ready=True, reasons=[])
    def roots(self): return object()


class Resource:
    model = object()
    def __init__(self): self.closed = False
    async def aclose(self): self.closed = True


class Assistant:
    def __init__(self, *args, **kwargs): self.session_id = uuid4().hex
    async def chat(self, text):
        return TurnResult(self.session_id, "completed", answer=text)


def test_disabled_by_default_and_same_session_uuid():
    async def scenario():
        resource = Resource()
        binding = HarborBinding(Settings(), manifest(), limits(),
            provider_factory=lambda _:resource, assistant_factory=Assistant)
        assert not binding.metadata(str(uuid4())).admission.execution_ready
        observations = []
        turn = await binding.prepare(observations.append)
        assert turn.session_id.replace("-", "") == turn.assistant.session_id
        result = await turn.invoke(" e\u0301\n😀\r\n")
        assert result.answer.sha256 == exact_hash(result.answer.text)
        assert result.evidence_sha256 == digest(observations[-1])
        assert not observations[-1].tool_events
        assert result.usage is None and result.observed_models is None
        await turn.close()
        assert resource.closed
    asyncio.run(scenario())


def test_secret_answer_is_not_hashed_or_published():
    async def scenario():
        binding = HarborBinding(Settings(), manifest(), limits(),
            provider_factory=lambda _:Resource(), assistant_factory=Assistant)
        turn = await binding.prepare(lambda _:None)
        result = await turn.invoke("fictional-provider-secret")
        assert result.answer.status == "SECRET_REJECTED"
        assert result.answer.text is None and result.answer.sha256 is None
        await turn.close()
    asyncio.run(scenario())
