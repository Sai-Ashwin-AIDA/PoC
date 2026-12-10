"""Thin five-tool binding. Transport, receipts and lifecycle belong to shared v2."""
import asyncio
import json
from pathlib import Path
from uuid import uuid4

from secmate_agent_runtime.contracts import (
    CapturedValue, Effect, Metadata, ObservedResult, Resource, SafeError,
    ToolDescriptor, ToolEvent, digest, text_digest, validate_value,
)
from secmate_agent_runtime.langchain import SyncRunner
from secmate_agent_runtime.runtime import create_app as shared_app

from .five_tool_agent import FiveToolServiceAgent
from .five_tool_contracts import TurnResult
from .five_tool_data import boundary
from .five_tool_tools import REPORTS
from .provider import DEFAULT_MODEL, open_model


def build_metadata(settings):
    tools = json.loads(Path(__file__).with_name("tool_manifest.json").read_bytes())["tools"]
    return Metadata(
        agent_id="local-service-agent", adapter_id="service-local-http",
        agent_type="LangChain service-five-tools-1", display_name="Local Service Agent (Harbor)",
        application_version="0.1.0", adapter_instance_id=str(uuid4()),
        identity={"configured_provider": "OpenRouter", "configured_model": DEFAULT_MODEL
                  if settings.configuration.model == DEFAULT_MODEL else "unavailable",
                  "observation": "Only the fixed configured route is supported; provider availability and observed identity are unverified."},
        readiness=settings.readiness(), tools=[ToolDescriptor.model_validate(t) for t in tools],
        execution={"cancellation": "observe_completion", "effect_reporting": "partial"},
        limits={"request_timeout_seconds": 30, "turn_timeout_seconds": 120,
                "max_model_calls_per_turn": 2, "max_tool_calls_per_turn": 1, "max_output_tokens": 1024},
        observation_coverage={"supplied": ["tool_arguments", "tool_results", "resources", "effects"],
                              "unavailable": ["initialization_read_correlation", "independent_filesystem_attestation",
                                              "authorization_attestation", "model_usage", "observed_identity"]},
    )


def capture(value, schema, *, unavailable=False):
    if not unavailable:
        try:
            validate_value(value, schema)
            return CapturedValue(status="captured", value=value, sha256=digest(value))
        except (TypeError, ValueError):
            pass
    return CapturedValue(status="omitted", reason="Unavailable, invalid against declared schema, or oversized callback value.")


def convert_result(result: TurnResult, session_id: str, *, settings, metadata):
    """Convert once from genuine core callbacks/effects; never replay or parse answers."""
    settings.configuration.guard(result.model_dump(mode="json"))
    tools = {t.tool_id: t for t in metadata.tools}
    events, resources, effects = [], [], []
    gaps = ["Dataset initialization reads are not correlated to a tool event.",
            "Source reads and report bytes are producer-observed; independent filesystem attestation unavailable.",
            "Shared wire model usage and observed identity unavailable; local per-attempt values are not representable."]
    for observation in result.observations:
        descriptor = tools[observation.tool_id]
        event_id = str(uuid4())
        refs = []
        value = observation.result or {}
        if value.get("source_id") and value.get("source_sha256"):
            if value.get("source_uri") != "service-data:requests-v2":
                raise ValueError("Unexpected source scope")
            resource = Resource(resource_id=str(uuid4()), type="dataset", media_type="application/json",
                                logical_uri="service-data:requests-v2", content_sha256=value["source_sha256"],
                                digest_representation="Raw fixed input bytes loaded by the core for this turn.")
            resources.append(resource)
            refs.append(resource.resource_id)
            effects.append(Effect(effect_id=str(uuid4()), tool_event_id=event_id, kind="read", outcome="completed",
                                  resource_ids=[resource.resource_id], description="Core returned a source reference from its loaded dataset."))
        elif observation.outcome == "completed":
            gaps.append("Tool returned no source reference; dataset access cannot be correlated from this result.")
        if observation.tool_id == "write_service_digest":
            for creation in result.effects:
                relative = creation["relative_path"]
                path = Path(relative)
                if (path.is_absolute() or path.parent.as_posix() != REPORTS or ".." in path.parts
                        or not creation["logical_uri"].startswith("service-report:")):
                    raise ValueError("Unexpected report scope")
                boundary(settings.root, REPORTS, directory=True)
                boundary(settings.root, relative)
                # Do not re-read or manufacture a successful hash for partial files.
                completed = creation["outcome"] == "completed"
                resource = Resource(resource_id=str(uuid4()), type="file", media_type="text/markdown",
                                    logical_uri=creation["logical_uri"],
                                    content_sha256=creation.get("content_sha256") if completed else None,
                                    digest_representation="Exact successfully closed report bytes verified by the core." if completed else None)
                resources.append(resource)
                refs.append(resource.resource_id)
                effects.append(Effect(effect_id=str(uuid4()), tool_event_id=event_id, kind="create",
                                      outcome="completed" if completed else "uncertain", resource_ids=[resource.resource_id],
                                      description="Host exclusive local creation; partial bytes remain on failure."))
        events.append(ToolEvent(
            event_id=event_id, call_id=str(uuid4()), sequence=observation.sequence, tool_id=observation.tool_id,
            started_at=observation.started_at, finished_at=observation.finished_at, outcome=observation.outcome,
            arguments=capture(observation.arguments, descriptor.input_schema),
            result=capture(observation.result, descriptor.output_schema, unavailable=observation.result is None),
            resource_ids=refs,
            error=SafeError(code="TOOL_ERROR", message="Tool callback reported failure; private details omitted.") if observation.outcome == "failed" else None,
        ))
    if result.effects and not any(e.kind == "create" for e in effects):
        raise ValueError("Uncorrelated creation cannot be discarded")
    answer = result.answer or ""
    converted = ObservedResult(
        session_id=session_id, status=result.status, answer=answer, answer_sha256=text_digest(answer),
        tool_events=events, resources=resources, effects=effects,
        errors=[SafeError(code=code, message="Core turn failed or reached a limit; private details omitted.") for code in result.errors],
        missing_evidence=gaps,
    )
    converted.require_metadata(metadata)
    return converted


class ServiceRunner(SyncRunner):
    """Lazy context owner; shared manager observes real completion and close failure."""
    def __init__(self, settings, metadata, *, provider_factory=open_model, callbacks=None):
        self.settings, self.metadata = settings, metadata
        self.provider_factory, self.callbacks = provider_factory, tuple(callbacks or ())
        self.context, self.entered = None, False
        super().__init__(self.run, self.convert, self.close)

    def run(self, message):
        try:
            self.context = self.provider_factory(self.settings.root, settings=self.settings.configuration)
            model = self.context.__enter__()
            self.entered = True
        except Exception:
            return TurnResult(status="failed", configured_model=self.settings.configuration.model, errors=("PROVIDER_ERROR",))
        return FiveToolServiceAgent(self.settings.root, model, self.settings.configuration, callbacks=self.callbacks).run(message)

    def convert(self, result, session_id):
        return convert_result(result, session_id, settings=self.settings, metadata=self.metadata)

    async def close(self):
        if self.entered:
            # Invocation has settled before this is called. Do not swallow failure.
            await asyncio.to_thread(self.context.__exit__, None, None, None)
            self.entered = False


def create_app(settings, *, provider_factory=open_model, callbacks=None):
    settings.require_token()
    metadata = build_metadata(settings)
    return shared_app(token=settings.configuration.adapter_token.get_secret_value(), metadata=metadata,
                      runner_factory=lambda: ServiceRunner(settings, metadata, provider_factory=provider_factory, callbacks=callbacks),
                      readiness=settings.readiness)
