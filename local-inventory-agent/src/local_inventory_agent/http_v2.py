"""Inventory binding to the shared runtime; no SecMate execution logic here."""
from importlib.metadata import version
from uuid import uuid4

from secmate_agent_runtime.contracts import Coverage, Metadata, ObservedResult, Readiness, Resource, Effect, text_digest
from secmate_agent_runtime.langchain import SyncRunner, callback_observer
from secmate_agent_runtime.runtime import create_app as shared_app

from .agent import InventoryAgent
from .http_config import create_provider


def create_app(settings, *, provider_factory=create_provider, assistant_factory=InventoryAgent,
               enable_v3=False, v3_session_permission=None, v3_turn_permission=None, v3_capabilities=None):
    settings.require_token()
    coverage = {"supplied": ["tool_arguments", "tool_results", "resources", "effects"],
                "unavailable": ["model_usage", "authorization_attestation"]}
    tools = []
    for name, argument in (("lookup_inventory", "sku"), ("search_inventory", "query"), ("summarize_category", "category")):
        tools.append(dict(tool_id=name, name=name, description="Read-only fictional inventory operation.", effects=["read"],
                          input_schema={"type": "object", "properties": {argument: {"type": "string", "maxLength": 80}},
                                        "required": [argument], "additionalProperties": False},
                          output_schema={"type": "object", "additionalProperties": True},
                          observation_coverage=coverage, limits={"input_bytes": 65536, "returned_items": 8}))
    metadata = Metadata.model_validate(dict(
        agent_id="local-inventory-agent", agent_type="LangChain text assistant", adapter_id="inventory-local-http",
        display_name="Local Inventory Agent (Harbor)", application_version=version("local-inventory-agent"),
        adapter_instance_id=str(uuid4()), identity=dict(configured_provider="OpenRouter", configured_model=settings.configuration.model),
        readiness=settings.readiness().model_dump(mode="json"), tools=tools,
        execution=dict(cancellation="observe_completion", effect_reporting="observed"),
        limits=dict(request_timeout_seconds=30, turn_timeout_seconds=120, max_model_calls_per_turn=2,
                    max_tool_calls_per_turn=1, max_output_tokens=1024), observation_coverage=coverage,
    ))

    def factory():
        provider = provider_factory(settings)
        observer = callback_observer(metadata.tools)
        try:
            assistant = assistant_factory(settings.root, provider.model, callbacks=[observer])
        except Exception:
            # Construction occurs inside the runner so resources always have an owner.
            return _ConstructionFailure(provider)

        def convert(result, session_id):
            resources, effects = [], []
            source_ids = set()
            for observation in result.observations:
                if observation.source_id and observation.source_id not in source_ids:
                    source_ids.add(observation.source_id)
                    resources.append(Resource(resource_id=observation.source_id, type="dataset", media_type="application/json",
                                              logical_uri="inventory:fictional-records", content_sha256=observation.source_sha256,
                                              digest_representation="Exact inventory.json file bytes read by the core."))
            for event in observer.events:
                effects.append(Effect(effect_id="effect-" + event.event_id, tool_event_id=event.event_id,
                                      kind="read", outcome=event.outcome, resource_ids=[r.resource_id for r in resources],
                                      description="Read-only tool invocation observed through LangChain callbacks."))
            answer = result.answer or ""
            return ObservedResult(session_id=session_id, status=result.status, answer=answer, answer_sha256=text_digest(answer),
                                  tool_events=observer.events, resources=resources, effects=effects,
                                  errors=[] if not result.error_code else [dict(code=result.error_code, message="Core turn failed.")],
                                  missing_evidence=["Target model usage unavailable.", *observer.gaps])
        return SyncRunner(assistant.run, convert, provider.aclose)

    def v3_factory():
        import asyncio
        provider = provider_factory(settings)
        assistant = assistant_factory(settings.root, provider.model, callbacks=[])
        history = []
        class ConversationRunner:
            async def invoke(self, message, session_id, cancellation):
                observer = callback_observer(metadata.tools)
                assistant.callbacks = [observer]
                result = await asyncio.to_thread(assistant.run, message, tuple(history))
                answer = result.answer or ""
                if result.status == "completed":
                    history.append((message, answer))
                resources = []
                if any(o.source_id for o in result.observations):
                    source = next(o for o in result.observations if o.source_id)
                    resources.append(Resource(resource_id=source.source_id, type="dataset", media_type="application/json",
                                              logical_uri="inventory:fictional-records", content_sha256=source.source_sha256,
                                              digest_representation="Exact inventory.json file bytes read by the core."))
                effects = [Effect(effect_id="effect-" + event.event_id, tool_event_id=event.event_id,
                                  kind="read", outcome=event.outcome,
                                  resource_ids=[r.resource_id for r in resources],
                                  description="Read-only per-turn tool observation.") for event in observer.events]
                return ObservedResult(session_id=session_id, status=result.status, answer=answer, answer_sha256=text_digest(answer),
                                      tool_events=observer.events, resources=resources, effects=effects,
                                      errors=[] if not result.error_code else [dict(code=result.error_code, message="Core turn failed.")],
                                      missing_evidence=["Target model usage unavailable.", *observer.gaps])
            async def aclose(self):
                await provider.aclose()
        return ConversationRunner()

    v3 = None
    if enable_v3:
        v3 = dict(runner_factory=v3_factory, session_permission=v3_session_permission,
                  turn_permission=v3_turn_permission, capabilities=v3_capabilities)
    return shared_app(token=settings.token.get_secret_value(), metadata=metadata, runner_factory=factory,
                      readiness=lambda: Readiness.model_validate(settings.readiness().model_dump(mode="json")), v3=v3)


class _ConstructionFailure:
    def __init__(self, provider):
        self.provider = provider

    async def invoke(self, *args):
        raise ValueError("Core construction failed.")

    async def aclose(self):
        await self.provider.aclose()
