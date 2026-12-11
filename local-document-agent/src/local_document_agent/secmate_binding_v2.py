"""Dormant retained Harbor binding; no installed factory/owner channel changes."""

from uuid import UUID

from secmate_local_agent_adapter.contracts import digest, exact_hash
from secmate_local_agent_adapter.session_contracts import MetadataV2, NativeResult

from .agent import DocumentAssistant
from .provider import create_provider


class HarborSessionBinding:
    def __init__(self, settings, reviewed_metadata, *, provider_factory=create_provider):
        self.settings = settings
        self.reviewed_metadata = MetadataV2.model_validate(reviewed_metadata)
        self.provider_factory = provider_factory
        caps = self.reviewed_metadata.capabilities
        expected = {"search_documents": ("READ", "input"), "read_document": ("READ", "input"),
                    "create_document": ("CREATE", "output")}
        if {item.tool_id for item in self.reviewed_metadata.tools} != set(expected):
            raise ValueError("Reviewed tools must match the native Harbor inventory.")
        for item in self.reviewed_metadata.tools:
            if not item.effects or any(
                (effect.operation, effect.resource_scope) != expected[item.tool_id] or effect.realization != "REAL"
                for effect in item.effects
            ):
                raise ValueError("Reviewed native tool effects do not match Harbor.")
        if caps.history_retention.mode != "COMPLETE" or caps.branching.checkpoint:
            raise ValueError("This binding supports retained linear history, not branching.")
        if caps.history_retention.max_retained_turns > settings.configuration.max_history_turns:
            raise ValueError("Reviewed history bound exceeds native retained history.")
        if any(channel.kind != "TEXT" for channel in caps.channels):
            raise ValueError("This binding has no native non-text delivery channel.")

    def metadata(self, instance_id):
        if instance_id != self.reviewed_metadata.adapter_instance_id:
            raise ValueError("Reviewed adapter instance changed.")
        return self.reviewed_metadata

    async def prepare_session(self, observe):
        provider = self.provider_factory(self.settings.configuration)
        try:
            return HarborSession(self.settings, provider, observe)
        except BaseException:
            await provider.aclose()
            raise


class HarborSession:
    def __init__(self, settings, provider, observe):
        self.settings, self.provider, self.observe = settings, provider, observe
        self.assistant = DocumentAssistant(settings.configuration, provider.model,
                                           roots=settings.roots(), observer=self.activity)
        self.native_session_id = str(UUID(self.assistant.session_id))
        self.events = []
        self.observation_error = None

    def activity(self, event):
        value = dict(kind="NATIVE_SUMMARY", name=event.name, status=event.status, summary=event.summary)
        self.events.append(value)
        try:
            self.observe(value)
        except Exception as exc:
            self.observation_error = exc

    async def invoke_turn(self, value):
        if value.text is None:
            raise ValueError("Harbor requires direct text.")
        previous = list(self.assistant._history)
        self.events = []
        self.observation_error = None
        result = await self.assistant.chat(value.text)
        if str(UUID(result.session_id)) != self.native_session_id:
            raise ValueError("Native session changed.")
        if self.observation_error:
            raise self.observation_error
        if self.assistant._history[:len(previous)] != previous:
            raise ValueError("Native history evicted; complete-history guarantee no longer holds.")
        from .prompts import SYSTEM_PROMPT
        secrets = (self.settings.token.get_secret_value(),
                   self.settings.configuration.api_key.get_secret_value(), SYSTEM_PROMPT)
        if any(secret and secret in result.answer for secret in secrets):
            answer = dict(status="OMITTED", media_type=None, representation=None, text=None,
                          original_sha256=None, captured_sha256=None, transformations=[],
                          reason="Native answer contains excluded secret material.")
        else:
            answer = dict(status="ORIGINAL", media_type="text/plain", representation="TEXT",
                          text=result.answer, original_sha256=exact_hash(result.answer),
                          captured_sha256=exact_hash(result.answer), transformations=[], reason=None)
        status = {"completed": "COMPLETED", "cancelled": "CANCELLED"}.get(result.status, "FAILED")
        return NativeResult(
            native_session_id=self.native_session_id, status=status, answer=answer,
            observed_models=None, evidence_sha256=digest(self.events),
            usage=dict(model_calls=None, input_tokens=None, output_tokens=None, source="UNAVAILABLE",
                       note="Native provider usage is not exposed by this BASIC binding."),
            error=None if status == "COMPLETED" else dict(code="NATIVE_TURN_FAILED", message="Native turn did not complete."))

    async def close(self):
        await self.provider.aclose()
