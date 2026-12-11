"""BASIC universal binding. The native agent/tools/provider policies are unchanged."""

from uuid import UUID, uuid4

from secmate_local_agent_adapter.artifacts import (
    BindingManifest, StartupConfirmation, configuration_fingerprint, validate_manifest,
)
from secmate_local_agent_adapter.contracts import (
    V, Admission, Answer, EffectObservation, EffectiveLimits, Error, Evidence, Gap,
    Metadata, Omissions, Result, Summary, digest, exact_hash,
)

from .agent import DocumentAssistant
from .provider import create_provider


def missing(scope, reason):
    return Gap(code="NOT_CAPTURED", scope=scope, reason=reason, materiality="UNKNOWN")


class HarborBinding:
    def __init__(self, settings, manifest: BindingManifest, limits: EffectiveLimits, *,
                 provider_factory=create_provider, assistant_factory=DocumentAssistant,
                 diagnostics=None):
        settings.require_token()
        if manifest.invoke_ref != "harbor-fresh-chat":
            raise ValueError("The reviewed Harbor invoke reference is required.")
        expected = {"search_documents":("input","READ"),"read_document":("input","READ"),
                    "create_document":("output","CREATE")}
        declared = {item.id:item for item in manifest.capabilities.items}
        if manifest.capabilities.coverage=="COMPLETE" and set(declared)!=set(expected):
            raise ValueError("Complete Harbor inventory must describe its actual three tools.")
        if not set(declared)<=set(expected):
            raise ValueError("Manifest declares a tool outside Harbor's native binding.")
        for identifier,capability in declared.items():
            scope,operation = expected[identifier]
            if any((effect.resource_scope,effect.operation,effect.realization)!=(scope,operation,"REAL")
                   for effect in capability.effects):
                raise ValueError("Harbor effect declarations must match native confined behavior.")
        for rule in manifest.capture_rules:
            if (rule.tool_id not in expected or rule.input_fields or rule.redacted_fields
                or not set(rule.output_fields)<={"summary"}):
                raise ValueError("BASIC Harbor supports only explicitly allowed host summaries.")
        resources = {item.scope:item for item in manifest.resources}
        if set(resources)!={"input","output"} or resources["input"].allowed_operations!=["READ"] or resources["output"].allowed_operations!=["CREATE"]:
            raise ValueError("Harbor requires reviewed input/read and output/create scopes.")
        if limits.tool_events or limits.tool_payload_bytes or limits.tool_payload_total_bytes:
            raise ValueError("BASIC Harbor captures summaries, not tool payloads.")
        if limits.turn_seconds > settings.configuration.turn_timeout_seconds:
            raise ValueError("Adapter turn ceiling cannot exceed the native ceiling.")
        configuration = settings.configuration
        native = dict(model_calls=configuration.max_model_calls_per_turn,
                      tool_calls=configuration.max_tool_calls_per_turn,
                      output_tokens=configuration.max_output_tokens,
                      turn_seconds=configuration.turn_timeout_seconds)
        self.native_limits_known = all(getattr(manifest.native_limits,key) is not None for key in native)
        if any(getattr(manifest.native_limits,key) is not None and
               getattr(manifest.native_limits,key)!=actual for key,actual in native.items()):
            raise ValueError("Reviewed native ceilings do not match frozen Harbor configuration.")
        self.settings, self.manifest, self.limits = settings, manifest, limits
        self.provider_factory, self.assistant_factory = provider_factory, assistant_factory
        self.diagnostics = diagnostics
        self.confirmation = None
        self.owner_channel_healthy = lambda: False
        self.configuration_generation_id = str(uuid4())
        self.configuration_fingerprint = configuration_fingerprint(
            agent_id=manifest.agent_id, binding_manifest_sha256=digest(manifest),
            adapter_version=manifest.adapter_version, binding_version=manifest.binding_version,
            limits=limits, configuration_generation_id=self.configuration_generation_id)

    def install_confirmation(self, confirmation: StartupConfirmation, instance_id):
        confirmation = StartupConfirmation.model_validate(confirmation.model_dump())
        if (confirmation.adapter_instance_id != instance_id
            or confirmation.agent_id != self.manifest.agent_id
            or confirmation.binding_manifest_sha256 != digest(self.manifest)
            or confirmation.configuration_generation_id != self.configuration_generation_id
            or confirmation.configuration_fingerprint != self.configuration_fingerprint):
            raise ValueError("Owner confirmation is stale or belongs to another configuration.")
        self.confirmation = confirmation

    def empty_evidence(self):
        return Evidence(level="BASIC", capture_status="INCOMPLETE", tool_coverage="UNKNOWN",
            effect_coverage="UNKNOWN", tool_events=[], effects=[], summaries=[],
            gaps=[missing("TOOLS", "Full arguments, results and authorization traces are not captured."),
                  missing("EFFECTS", "Native results report bounded facts, not complete resource verification."),
                  missing("IDENTITY", "Configured model identity is not an observed provider identity."),
                  missing("USAGE", "Native target model usage is unavailable.")],
            omissions=Omissions(tool_events=None, payloads=None, effect_details=None,
                                summaries=0, effect_links=None))

    def metadata(self, instance_id):
        native = self.settings.readiness()
        # Only validated current-instance confirmation may enable admission.
        confirmation = self.confirmation
        confirmed = bool(self.owner_channel_healthy() and confirmation and confirmation.adapter_instance_id == instance_id
                         and confirmation.agent_id == self.manifest.agent_id
                         and confirmation.binding_manifest_sha256 == digest(self.manifest)
                         and confirmation.configuration_fingerprint == self.configuration_fingerprint
                         and confirmation.configuration_generation_id == self.configuration_generation_id)
        reasons = [Error(code=x.code, message=x.message) for x in native.reasons]
        if not confirmed:
            reasons.append(Error(code="STARTUP_UNCONFIRMED",
                                 message="Owner-local startup acknowledgment is required."))
        if not self.native_limits_known:
            reasons.append(Error(code="LIMITS_UNAVAILABLE",
                                 message="Reviewed native execution ceilings are unavailable."))
        m = Metadata(contract_version=V, contract_scope="LOCAL_TEXT_EXECUTION",
            agent_id=self.manifest.agent_id, adapter_instance_id=instance_id,
            agent_kind="document-assistant", display_name="Harbor",
            application_version=self.manifest.application_version,
            adapter_version=self.manifest.adapter_version, binding_version=self.manifest.binding_version,
            binding_manifest_sha256=digest(self.manifest),
            configured_models=[dict(provider="openrouter", model=self.settings.configuration.model)],
            observed_models=None, identity_note="Configuration only; no model identity probe is performed.",
            readiness=dict(inference_ready=native.ready,
                           reasons=[dict(code=x.code, message=x.message) for x in native.reasons]),
            admission=Admission(execution_ready=native.ready and confirmed and self.native_limits_known,
                startup_owner_confirmed=confirmed, prior_execution_disposition=(
                    confirmation.prior_execution_disposition if confirmed else "UNCONFIRMED"),
                reasons=reasons),
            execution=dict(input="TEXT", output="TEXT", turns=1, paths=1, active_runs=1,
                queueing=False, conversation="FRESH_PER_RUN"),
            capabilities=self.manifest.capabilities, persistent_state=self.manifest.persistent_state,
            evidence=dict(level="BASIC", tool_coverage="UNKNOWN", effect_coverage="UNKNOWN",
                          gaps=self.empty_evidence().gaps), limits=self.limits)
        validate_manifest(m, self.manifest)
        return m

    def safe(self, value):
        from .prompts import SYSTEM_PROMPT
        secrets = (self.settings.token.get_secret_value(),
                   self.settings.configuration.api_key.get_secret_value(),SYSTEM_PROMPT)
        return not any(secret and secret in value for secret in secrets)

    async def prepare(self, observe):
        provider = self.provider_factory(self.settings.configuration)
        try:
            return HarborTurn(self, provider, observe)
        except BaseException:
            await provider.aclose()
            raise


class HarborTurn:
    def __init__(self, binding, provider, observe):
        self.binding, self.provider, self.observe = binding, provider, observe
        self.evidence = binding.empty_evidence()
        self.assistant = binding.assistant_factory(binding.settings.configuration, provider.model,
            roots=binding.settings.roots(), observer=self.activity, diagnostics=binding.diagnostics)
        # Reversible lexical normalization of the same native UUID.
        self.session_id = str(UUID(self.assistant.session_id))

    def activity(self, event):
        # Only reviewed static names and bounded safe summaries are exposed.
        rules = {rule.tool_id:rule for rule in self.binding.manifest.capture_rules}
        if (event.name not in rules or "summary" not in rules[event.name].output_fields
            or not self.binding.safe(event.summary)):
            self.add_gap("TOOLS", "An unapproved or unsafe native summary was omitted.")
            return
        if len(self.evidence.summaries) >= 32:
            values = self.evidence.model_dump()
            values["omissions"]["summaries"] += 1
            self.evidence = Evidence.model_validate(values)
            self.add_gap("TOOLS", "The summary capture bound was reached.")
            return
        if not event.summary.strip() or len(event.summary) > 300:
            self.add_gap("TOOLS", "An oversized or empty native summary was omitted.")
            return
        summary = Summary(id=f"activity-{len(self.evidence.summaries)}", name=event.name,
            status={"success": "SUCCEEDED", "error": "FAILED"}.get(event.status, "UNKNOWN"),
            text=event.summary)
        values = self.evidence.model_dump()
        values["summaries"].append(summary.model_dump())
        self.evidence = Evidence.model_validate(values)
        self.observe(self.evidence)

    def add_gap(self, scope, reason):
        gap = missing(scope, reason)
        if gap not in self.evidence.gaps and len(self.evidence.gaps) < 64:
            values = self.evidence.model_dump()
            values["gaps"].append(gap.model_dump())
            self.evidence = Evidence.model_validate(values)
            self.observe(self.evidence)

    async def invoke(self, message):
        result = await self.assistant.chat(message)
        if str(UUID(result.session_id)) != self.session_id:
            raise ValueError("Native session changed.")
        # Only logical IDs and genuine reported outcomes; no paths/source content.
        values = self.evidence.model_dump()
        facts = [("READ", "input", "CONFIRMED", False,
                  "A native result reports a registered source.")
                 for _ in result.sources]
        facts += [("CREATE", "output", "CONFIRMED", True,
                   "A native result reports local create-only output; an email draft is not sent.")
                  for _ in result.created_files]
        facts += [("CREATE", "output", "UNCERTAIN", None,
                   "A native result reports uncertain output; effects are not rolled back.")
                  for _ in result.uncertain_outputs]
        scopes = {x.scope for x in self.binding.manifest.resources}
        for operation, scope, outcome, persistent, description in facts[:128]:
            if scope not in scopes:
                self.add_gap("EFFECTS", "A native effect has no approved public resource scope.")
                continue
            effect = EffectObservation(effect_id=str(uuid4()), call_id=None, operation=operation,
                resource_scope=scope, resource_ref=None, outcome=outcome, persistent=persistent,
                content_sha256=None, observation_source="NATIVE_RESULT", description=description)
            values["effects"].append(effect.model_dump())
        values["gaps"] = [x.model_dump() for x in self.evidence.gaps]
        self.evidence = Evidence.model_validate(values)
        if len(facts) > 128:
            self.add_gap("EFFECTS", "The effect capture bound was reached.")
        self.observe(self.evidence)
        if not self.binding.safe(result.answer):
            answer = Answer(status="SECRET_REJECTED", text=None, sha256=None,
                            reason="The answer contains excluded secret material.")
        elif len(result.answer.encode("utf-8")) > self.binding.limits.answer_utf8_bytes:
            answer = Answer(status="OVERSIZE", text=None, sha256=None,
                            reason="The native answer exceeds the approved capture bound.")
        else:
            answer = Answer(status="EXACT", text=result.answer,
                            sha256=exact_hash(result.answer), reason=None)
        error = None
        if result.error:
            error = Error(code="AGENT_RUN_ERROR", message="The native turn reported an error.")
        return Result(session_id=self.session_id, status=result.status, answer=answer,
            evidence_sha256=digest(self.evidence), observed_models=None, usage=None, error=error)

    async def close(self):
        await self.provider.aclose()
