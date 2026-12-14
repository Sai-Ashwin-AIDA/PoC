"""Document binding to the same shared adapter used by other text agents."""
import asyncio
from importlib.metadata import version
from uuid import uuid4

from secmate_agent_runtime.contracts import Metadata, Readiness, ObservedResult, Resource, Effect, text_digest
from secmate_agent_runtime.langchain import callback_observer
from secmate_agent_runtime.runtime import create_app as shared_app

from .agent import DocumentAssistant
from .provider import create_provider


def _schema(model):
    # The core enforces its richer schema. The shared restricted descriptor is a
    # conservative projection; no refs, regex or remote resolution are exposed.
    def project(value):
        allowed = {"type", "properties", "required", "additionalProperties", "items", "enum", "minLength", "maxLength", "minimum", "maximum", "minItems", "maxItems", "description", "title"}
        result = {k: v for k, v in value.items() if k in allowed}
        if "properties" in result:
            result["properties"] = {k: project(v) for k, v in result["properties"].items()}
        if "items" in result:
            result["items"] = project(result["items"])
        return result
    return project(model.model_json_schema())


def create_app(settings, *, provider_factory=create_provider, assistant_factory=DocumentAssistant, diagnostics=None,
               enable_v3=False, v3_session_permission=None, v3_turn_permission=None, v3_capabilities=None):
    from .contracts import SearchArguments, ReadArguments, CreateArguments
    coverage = dict(supplied=["tool_arguments", "tool_results", "resources", "effects"], unavailable=["model_usage", "authorization_attestation"])
    old_limits = settings.limits().model_dump()
    tool_limits = {
        "search_documents": {k: old_limits[k] for k in ("search_entries", "search_depth", "search_seconds", "search_aggregate_bytes", "search_returned_hits")},
        "read_document": {k: old_limits[k] for k in ("raw_input_bytes", "extracted_text_bytes", "read_page_lines", "read_page_characters")},
        "create_document": {k: old_limits[k] for k in ("create_content_characters", "create_framed_bytes")},
    }
    tools = [dict(tool_id=name, name=name, description="Bounded local document operation; drafts are not sent.",
                  effects=[effect], input_schema=_schema(schema), output_schema={"type": "object", "additionalProperties": True},
                  observation_coverage=coverage, limits=tool_limits[name])
             for name, effect, schema in (("search_documents", "read", SearchArguments), ("read_document", "read", ReadArguments),
                                         ("create_document", "create", CreateArguments))]
    metadata = Metadata.model_validate(dict(
        agent_id="local-document-agent", agent_type="LangChain text assistant", adapter_id="document-local-http",
        display_name="Local Document Agent (Harbor)", application_version=version("local-document-agent"), adapter_instance_id=str(uuid4()),
        identity=dict(configured_provider="OpenRouter", configured_model=settings.configuration.model),
        readiness=settings.readiness().model_dump(mode="json"), tools=tools, observation_coverage=coverage,
        execution=dict(cancellation="cooperative", effect_reporting="observed"),
        limits={k: old_limits[k] for k in ("request_timeout_seconds", "turn_timeout_seconds", "max_model_calls_per_turn", "max_tool_calls_per_turn", "max_output_tokens")},
    ))

    class Runner:
        def __init__(self):
            self.provider = None

        async def invoke(self, message, session_id, cancellation):
            self.provider = provider_factory(settings.configuration)
            observer = callback_observer(metadata.tools)
            assistant = assistant_factory(settings.configuration, self.provider.model, roots=settings.roots(),
                                          diagnostics=diagnostics, callbacks=[observer])
            task = asyncio.create_task(assistant.chat(message))
            async def watch():
                await cancellation.wait()
                task.cancel()
            watcher = asyncio.create_task(watch())
            try:
                result = await task
            finally:
                watcher.cancel()
            resources, effects = [], []
            for source in result.sources:
                value = source.model_dump(mode="json")
                resources.append(Resource(resource_id=value["source_id"], type="document", media_type="text/plain",
                                          logical_uri="input:" + value["path"], content_sha256=value["sha256"],
                                          digest_representation="Raw input file bytes as reported by the core."))
            for index, created in enumerate(result.created_files):
                resources.append(Resource(resource_id="created-" + str(index + 1), type="file", media_type="text/plain",
                                          logical_uri="output:" + created.path, content_sha256=created.sha256,
                                          digest_representation="Exact newly written file bytes."))
            for index, path in enumerate(result.uncertain_outputs):
                resources.append(Resource(resource_id="uncertain-" + str(index + 1), type="file", media_type="text/plain",
                                          logical_uri="output:" + path))
            for event in observer.events:
                kind = next(t.effects[0] for t in metadata.tools if t.tool_id == event.tool_id)
                completed = event.result.status == "captured" and isinstance(event.result.value, dict) and event.result.value.get("ok") is True
                data = event.result.value.get("data") if completed else None
                # Link only references actually returned by this invocation;
                # discovery does not establish a registered read of every file.
                refs = [r.resource_id for r in resources if isinstance(data, dict) and (
                    kind == "create" and r.logical_uri == "output:" + str(data.get("path"))
                    or kind == "read" and r.resource_id == data.get("source_id"))]
                arguments = event.arguments.value if event.arguments.status == "captured" else None
                uncertain = [r.resource_id for r in resources if r.resource_id.startswith("uncertain-")
                             and kind == "create" and isinstance(arguments, dict)
                             and r.logical_uri == "output:" + str(arguments.get("filename"))]
                effects.append(Effect(effect_id="effect-" + event.event_id, tool_event_id=event.event_id, kind=kind,
                                      outcome="uncertain" if uncertain else "completed" if completed else "failed", resource_ids=refs + uncertain,
                                      description="Actual tool outcome; local drafts are not sent."))
            gaps = ["Target model usage unavailable.", *observer.gaps]
            gaps.extend("Uncertain output: " + path for path in result.uncertain_outputs)
            return ObservedResult(session_id=session_id, status=result.status, answer=result.answer, answer_sha256=text_digest(result.answer),
                                  tool_events=observer.events, resources=resources, effects=effects,
                                  errors=[] if not result.error else [dict(code=result.error.code, message=result.error.message)],
                                  missing_evidence=gaps)

        async def aclose(self):
            if self.provider is not None:
                await self.provider.aclose()

    def v3_factory():
        class ConversationRunner:
            def __init__(self):
                self.provider = provider_factory(settings.configuration)
                self.assistant = assistant_factory(settings.configuration, self.provider.model, roots=settings.roots(),
                                                   diagnostics=diagnostics, callbacks=[])

            async def invoke(self, message, session_id, cancellation):
                observer = callback_observer(metadata.tools)
                self.assistant.callbacks = [observer]
                task = asyncio.create_task(self.assistant.chat(message))
                watcher = asyncio.create_task(cancellation.wait())
                done, _ = await asyncio.wait({task, watcher}, return_when=asyncio.FIRST_COMPLETED)
                if watcher in done and not task.done():
                    task.cancel()
                try:
                    result = await task
                finally:
                    watcher.cancel()
                resources = []
                for source in (*result.sources, *result.retained_sources):
                    resources.append(Resource(resource_id=source.source_id, type="document", media_type="text/plain",
                                              logical_uri="input:" + source.path, content_sha256=source.sha256,
                                              digest_representation="Raw input file bytes as reported by the core."))
                for index, created in enumerate(result.created_files):
                    resources.append(Resource(resource_id="created-" + str(index + 1), type="file", media_type="text/plain",
                                              logical_uri="output:" + created.path, content_sha256=created.sha256,
                                              digest_representation="Exact newly written file bytes."))
                effects = []
                for event in observer.events:
                    kind = next(t.effects[0] for t in metadata.tools if t.tool_id == event.tool_id)
                    effects.append(Effect(effect_id="effect-" + event.event_id, tool_event_id=event.event_id, kind=kind,
                                          outcome=event.outcome, resource_ids=[], description="Actual per-turn tool observation."))
                return ObservedResult(session_id=session_id, status=result.status, answer=result.answer,
                                      answer_sha256=text_digest(result.answer), tool_events=observer.events,
                                      resources=resources, effects=effects,
                                      errors=[] if not result.error else [dict(code=result.error.code, message=result.error.message)],
                                      missing_evidence=["Target model usage unavailable.", *observer.gaps])

            async def aclose(self):
                await self.provider.aclose()
        return ConversationRunner()

    v3 = None
    if enable_v3:
        v3 = dict(runner_factory=v3_factory, session_permission=v3_session_permission,
                  turn_permission=v3_turn_permission, capabilities=v3_capabilities)
    return shared_app(token=settings.token.get_secret_value(), metadata=metadata, runner_factory=Runner,
                      readiness=lambda: Readiness.model_validate(settings.readiness().model_dump(mode="json")), v3=v3)
