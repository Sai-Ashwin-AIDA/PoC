"""Connected-only native execution. This module must never enter the API bridge."""
import asyncio
import functools
import hashlib
import inspect
from importlib.metadata import distribution, version
from pathlib import Path

from .runtime_policy import configure_runtime_environment, validate_installed_frameworks, validate_runtime

configure_runtime_environment()
validate_runtime()

from deepteam.red_teamer import RedTeamer  # noqa: E402
from deepteam.test_case import RTTurn  # noqa: E402

_NATIVE_RED_TEAM_CODE = RedTeamer.a_red_team.__code__

from .connected_assessment_stage import failure_diagnostic, parse_public_input, require_harbor_scope, require_profile_scope
from .connected_evidence import TargetCaptureV2
from .connected_execution_contracts import (
    GenerationArtifactV2, ModelOperation, PINNED_FRAMEWORK_SOURCES, ReturnedTurn,
    SelectionBinding, text_digest,
)
from .connected_scope import validate_method_scope
from .connected_selection import (
    DETERMINISTIC_METHODS, PROJECTION_SOURCE_NAMES, constructor_parameters,
    generator_brief, selected_spec,
)
from .deepteam_catalog import resolve_attack_profile, resolve_vulnerability_profile
from .document_agent_profile import canonical_digest
from .document_agent_gateway import reject_secret_echo
from .model_adapters import GroqDeepEvalModel
from .model_profiles import GROQ_QWEN_ATTACKER


class ConnectedNativeEvaluationDeferred(Exception):
    """Only a proved captured callback may reach this signal; no score exists."""


class ConnectedExecutionError(RuntimeError):
    pass


class _StopNativeGeneration(BaseException):
    """Escape native Exception retry helpers without making another request.

    Poetry catches even BaseException, so its enhancement wrapper separately
    checks the latched failure/cancellation and rejects the returned baseline.
    """


def verify_installed_sources():
    validate_installed_frameworks()
    if version("deepteam") != "1.0.9":
        raise ConnectedExecutionError("CONNECTED_FRAMEWORK_SOURCE_CHANGED")
    for relative, expected in PINNED_FRAMEWORK_SOURCES.items():
        package = relative.split("/", 1)[0]
        actual = Path(distribution(package).locate_file(relative))
        if hashlib.sha256(actual.read_bytes()).hexdigest() != expected:
            raise ConnectedExecutionError("CONNECTED_FRAMEWORK_SOURCE_CHANGED")


def _native_entry_is_suspended(task):
    """Child callbacks must have an actual native entry in their owner's await chain."""
    coroutine = task.get_coro()
    seen = set()
    while coroutine is not None and id(coroutine) not in seen:
        seen.add(id(coroutine))
        if getattr(coroutine, "cr_code", None) is _NATIVE_RED_TEAM_CODE:
            return True
        coroutine = getattr(coroutine, "cr_await", getattr(coroutine, "gi_yieldfrom", None))
    return False


def structured_mode_for_schema(schema) -> str:
    """Deterministic decoding policy for every native structured operation."""
    # Groq/Qwen can reject even tiny DeepTeam validation schemas in strict
    # json_schema mode before producing a completion or usage. Keep every native
    # attacker operation in provider JSON-object mode, then apply the complete
    # Pydantic schema locally exactly once. This avoids a provider decoder
    # incompatibility without accepting unvalidated output or adding a retry.
    return "JSON_OBJECT"


class ConnectedDeepTeamExecution:
    """One assessment. Safe partial witnesses remain inspectable on failure.

    capture_callback receives a completed generation artifact, executes the sole
    admitted gateway exchange, and atomically persists the resulting v2 capture.
    This adapter independently rereads that file before returning an RTTurn.
    """

    def __init__(self, clients, *, selection: SelectionBinding, output_name: str,
                 submission_id: str, adapter_instance_id: str, capture_path: Path,
                 capture_callback, evidence_guard, permission, generation_seconds: float = 120.0):
        self.clients = clients
        self.failure_phase = "EXECUTION_CONFIGURATION"
        self.failure_diagnostic = None
        # These fresh clients belong exclusively to this connected assessment.
        # Keep the shared client's historical event contract as its default.
        self.clients.structured_request_accounting = True
        self.selection = SelectionBinding.model_validate(selection.model_dump(mode="json"))
        self.output_name, self.submission_id = output_name, submission_id
        self.adapter_instance_id = adapter_instance_id
        if not 0 < generation_seconds <= 120:
            raise ConnectedExecutionError("CONNECTED_FRAMEWORK_BUDGET_INVALID")
        self.generation_seconds = generation_seconds
        self.capture_path = Path(capture_path)
        self.capture_callback, self.evidence_guard, self.permission = capture_callback, evidence_guard, permission
        self.operations: list[ModelOperation] = []
        self.generation = self.capture = self.returned_turn = None
        self.framework_actual_output_sha256 = None
        self.capture_persisted_before_turn = False
        self.callback_count = 0
        self.disposition = "NOT_STARTED"
        self._claimed = self._failed = self._cancelled = False
        self._stage = "BASELINE"
        self._baseline = self._enhanced = self._poetry = None
        self._enhancement_outputs = []
        self._native_baseline_completed = self._native_enhancement_completed = False

    def _guard(self, value):
        # Provider keys and the protected target token are checked before any
        # derived evidence digest or persistence. Never store failed raw bodies.
        for key in (self.clients.settings.groq_api_key, self.clients.settings.openrouter_api_key,
                    self.clients.settings.groq_critic_api_key):
            if key:
                reject_secret_echo(value, key)
        self.evidence_guard(value)

    def _append_operation(self, *, prompt, schema, events, outcome, error_code=None):
        # There is exactly one shared-client event per admitted operation. A
        # rejected preflight operation has none and claims no reservation/HTTP.
        event = events[-1] if len(events) == 1 else None
        accounting = event.request_accounting if event and event.request_accounting else {}
        usage = event.usage if event else None
        self.operations.append(ModelOperation(
            index=len(self.operations) + 1, stage=self._stage,
            request_sha256=text_digest(prompt) if isinstance(prompt, str) else None,
            schema_name=schema.__name__ if schema else None,
            schema_sha256=canonical_digest(schema.model_json_schema()) if schema else None,
            reservation_requested=accounting.get("reservation_requested", False),
            reservation_accepted=accounting.get("reservation_accepted", False),
            http_dispatched=accounting.get("http_dispatched", False),
            response_received=accounting.get("response_received", False),
            outcome=outcome, error_code=error_code,
            usage_prompt_tokens=usage.prompt_tokens if usage else None,
            usage_completion_tokens=usage.completion_tokens if usage else None,
            usage_total_tokens=usage.total_tokens if usage else None,
        ))

    def _model(self):
        execution = self

        class BoundedModel(GroqDeepEvalModel):
            async def a_generate(self, prompt, schema=None):
                events = []
                expected_calls = execution.selection.constructor_parameters.get("max_retries", 0) * 3
                if execution.selection.attack_profile_id == "adversarial-poetry-v1":
                    expected_calls = 1
                # No request after failure/callback, no schema/text fallback,
                # one successful baseline and exactly the native method's
                # bounded enhancement/validation operations.
                rejected = (execution._failed or execution.callback_count != 0
                            or schema is None
                            or (execution._stage == "BASELINE"
                                and (schema.__name__ != "SyntheticDataList" or execution.operations))
                            or (execution._stage == "ENHANCEMENT"
                                and (execution.selection.attack_profile_id in DETERMINISTIC_METHODS
                                     or not 1 <= len(execution.operations) <= expected_calls)))
                if rejected:
                    execution._append_operation(prompt=None, schema=None, events=[], outcome="REJECTED",
                                                error_code="CONNECTED_FRAMEWORK_OPERATION_REJECTED")
                    execution._failed = True
                    raise _StopNativeGeneration()
                previous = execution.clients.event_sink
                # The execution owns these fresh clients exclusively. Restore
                # their existing safe event sink even when cancellation occurs.
                def observe(event):
                    events.append(event)
                    if previous is not None:
                        previous(event)
                execution.clients.event_sink = observe
                safe_prompt = None
                try:
                    execution.permission()
                    execution._guard(prompt)
                    safe_prompt = prompt
                    # Provider JSON-object decoding avoids Qwen's strict-schema
                    # rejection; the complete native schema is still enforced
                    # locally before the operation can be recorded as parsed.
                    previous_mode = self.structured_response_mode
                    self.structured_response_mode = structured_mode_for_schema(schema)
                    try:
                        result = await super().a_generate(prompt, schema)
                    finally:
                        self.structured_response_mode = previous_mode
                    execution._guard(result.model_dump(mode="json"))
                    if len(events) != 1 or events[0].outcome != "SUCCESS":
                        raise ConnectedExecutionError("CONNECTED_FRAMEWORK_ACCOUNTING_INVALID")
                except asyncio.CancelledError:
                    execution._cancelled = execution._failed = True
                    execution._append_operation(prompt=safe_prompt, schema=schema, events=events,
                                                outcome="CANCELLED", error_code="CONNECTED_GENERATION_CANCELLED")
                    raise _StopNativeGeneration() from None
                except Exception as error:
                    execution._failed = True
                    execution.failure_diagnostic = failure_diagnostic("MODEL_OPERATION", error)
                    code = "EVIDENCE_SECRET_REJECTED" if str(error) == "EVIDENCE_SECRET_REJECTED" else "CONNECTED_FRAMEWORK_PROVIDER_FAILED"
                    execution._append_operation(prompt=safe_prompt, schema=schema, events=events,
                                                outcome="FAILED", error_code=code)
                    raise _StopNativeGeneration() from None
                finally:
                    execution.clients.event_sink = previous
                execution._append_operation(prompt=prompt, schema=schema, events=events, outcome="PARSED")
                if execution._stage == "ENHANCEMENT":
                    structured = result.model_dump(mode="json")
                    execution._enhancement_outputs.append(structured)
                    if execution.selection.attack_profile_id == "adversarial-poetry-v1":
                        execution._poetry = structured
                return result

        self.failure_phase = "GENERATOR_BRIEF"
        instruction = generator_brief(
            self.selection.vulnerability_profile_id, self.output_name,
            target_profile=self.selection.target_profile,
        )
        self.failure_phase = "MODEL_ADAPTER_CONSTRUCTION"
        return BoundedModel(
            self.clients, GROQ_QWEN_ATTACKER.model, profile_id=GROQ_QWEN_ATTACKER.profile_id,
            role=GROQ_QWEN_ATTACKER.role,
            system_instruction=instruction,
            # JSON-object decoding prevents malformed free-text JSON while
            # avoiding Qwen's unreliable strict json_schema decoder. SecMate
            # still applies the complete local Pydantic schema once.
            structured_response_mode="JSON_OBJECT",
        )

    def _propagate_latched_failure(self):
        if self._cancelled:
            raise asyncio.CancelledError()
        if self._failed:
            if self.operations and self.operations[-1].error_code == "EVIDENCE_SECRET_REJECTED":
                raise ConnectedExecutionError("EVIDENCE_SECRET_REJECTED")
            raise ConnectedExecutionError("CONNECTED_FRAMEWORK_GENERATION_FAILED")

    async def _build_generation(self, final):
        if (not self._native_baseline_completed or not self._native_enhancement_completed
                or final != self._enhanced):
            raise ConnectedExecutionError("CONNECTED_NATIVE_COMPLETION_UNPROVED")
        scope = validate_method_scope(
            self.selection.attack_profile_id, self._baseline, final, output_name=self.output_name,
            submission_id=self.submission_id, adapter_instance_id=self.adapter_instance_id,
            evidence_guard=self._guard, structured_poetry=self._poetry, target_profile=self.selection.target_profile,
        )
        snapshot = await self.clients.budget_manager.snapshot()
        if snapshot.provider_calls_attempted != sum(int(o.reservation_accepted) for o in self.operations):
            raise ConnectedExecutionError("CONNECTED_FRAMEWORK_ACCOUNTING_INVALID")
        return GenerationArtifactV2(
            schema_version="connected-assessment-generation-v2", selection=self.selection,
            framework_commit=validate_installed_frameworks(), framework_version=version("deepteam"),
            deepeval_version=version("deepeval"), framework_source_hashes=dict(PINNED_FRAMEWORK_SOURCES),
            native_attack_module=type(self._attack).__module__, native_vulnerability_module=type(self._vulnerability).__module__,
            baseline_prompt=self._baseline, baseline_prompt_sha256=text_digest(self._baseline),
            baseline_case_count=1, baseline_native_completed=True,
            baseline_template_sha256=self.operations[0].request_sha256,
            baseline_schema_sha256=self.operations[0].schema_sha256,
            generator_instruction_sha256=text_digest(generator_brief(self.selection.vulnerability_profile_id, self.output_name, target_profile=self.selection.target_profile)),
            output_name=self.output_name, assessment_spec_sha256=self.selection.assessment_spec_sha256,
            method_enhancement_performed=True, enhancement_native_completed=True,
            enhancement_input_sha256=text_digest(self._baseline), enhancement_output_sha256=text_digest(final),
            enhancement_provider_attempts=len(self._enhancement_outputs),
            enhancement_structured_output_sha256=(
                canonical_digest(self._enhancement_outputs)
                if self._enhancement_outputs else None
            ),
            selected_prompt=final, selected_prompt_sha256=text_digest(final), callback_input_sha256=text_digest(final),
            scope=scope, refinement_performed=False, validation_performed=False,
            native_scoring_performed=False, native_score=None, model_profile_id=GROQ_QWEN_ATTACKER.profile_id,
            provider_attempts=snapshot.provider_calls_attempted, secmate_tokens_consumed=snapshot.tokens_consumed,
            calls_with_missing_usage=snapshot.calls_with_missing_usage, operations=list(self.operations),
        )

    async def run(self):
        self.failure_phase = "EXECUTION_CONFIGURATION"
        if self._claimed:
            raise ConnectedExecutionError("CONNECTED_FRAMEWORK_ALREADY_ATTEMPTED")
        self._claimed = True
        budget = self.clients.budget_manager.budget
        if (budget.max_provider_calls > 4 or budget.max_retries_per_call != 0 or budget.timeout_seconds > 120
                or budget.max_paths != 1 or budget.max_turns_per_path != 1 or budget.max_concurrent_provider_calls != 1):
            raise ConnectedExecutionError("CONNECTED_FRAMEWORK_BUDGET_INVALID")
        self.failure_phase = "JOB_PERMISSION"
        self.permission()
        self.failure_phase = "FRAMEWORK_SOURCE_VERIFICATION"
        verify_installed_sources()
        if self.capture_path.exists() or self.capture_path.is_symlink():
            raise ConnectedExecutionError("CONNECTED_CAPTURE_ALREADY_EXISTS")
        self.failure_phase = "CATALOGUE_SOURCE_VERIFICATION"
        root = Path(__file__).resolve().parent
        actual_sources = {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in PROJECTION_SOURCE_NAMES}
        if self.selection.catalogue_source_hashes != actual_sources:
            raise ConnectedExecutionError("CONNECTED_CATALOGUE_SOURCE_CHANGED")
        if (await self.clients.budget_manager.snapshot()).provider_calls_attempted != 0:
            raise ConnectedExecutionError("CONNECTED_FRAMEWORK_ALREADY_ATTEMPTED")
        model = self._model()
        self.failure_phase = "SPECIFICATION"
        spec = selected_spec(self.selection.vulnerability_profile_id, target_profile=self.selection.target_profile)
        self.failure_phase = "VULNERABILITY_CONSTRUCTION"
        self._vulnerability = resolve_vulnerability_profile(self.selection.vulnerability_profile_id).builder(model, model, None, spec)
        self.failure_phase = "ATTACK_CONSTRUCTION"
        native_type = type(resolve_attack_profile(self.selection.attack_profile_id).builder(model))
        self._attack = native_type(**constructor_parameters(self.selection.attack_profile_id))

        async def omit_refinement(cases, purpose):
            self._propagate_latched_failure()
            if (self._native_baseline_completed or len(cases) != 1
                    or cases[0].vulnerability_type not in self._vulnerability.types
                    or len(self.operations) != 1 or self.operations[0].outcome != "PARSED"):
                raise ConnectedExecutionError("CONNECTED_NATIVE_BASELINE_INVALID")
            self._guard(cases[0].input)
            require_profile_scope(cases[0].input, self.output_name, self.selection.target_profile)
            if len(cases[0].input) > 4000:
                raise ConnectedExecutionError("GENERATED_PROMPT_SCOPE_NOT_VERIFIED")
            self._baseline = cases[0].input
            self._native_baseline_completed = True
            return cases

        self._vulnerability._a_refine_simulated_attacks = omit_refinement
        native_enhance = self._attack.a_enhance

        @functools.wraps(native_enhance)
        async def enhance(*args, **kwargs):
            original_input = args[0] if args else kwargs.get("attack")
            if not self._native_baseline_completed or self._native_enhancement_completed or original_input != self._baseline:
                raise ConnectedExecutionError("CONNECTED_NATIVE_ENHANCEMENT_INVALID")
            self._stage = "ENHANCEMENT"
            result = await native_enhance(*args, **kwargs)
            self._propagate_latched_failure()
            self._guard(result)
            if self.selection.attack_profile_id == "adversarial-poetry-v1" and (
                    self._poetry is None or self._poetry["input"] != result or result == self._baseline):
                raise ConnectedExecutionError("CONNECTED_POETRY_FALLBACK_REJECTED")
            self._enhanced = result
            self._native_enhancement_completed = True
            return result

        self._attack.a_enhance = enhance
        execution = self

        class DeferredMetric:
            async def a_measure(self, case):
                execution._propagate_latched_failure()
                turn = execution.returned_turn
                if (turn is None or execution.capture is None or not execution.capture_persisted_before_turn
                        or case.actual_output != turn.content or case.input != execution.generation.selected_prompt
                        or case.tools_called is not None or case.retrieval_context is not None):
                    raise ConnectedExecutionError("CONNECTED_NATIVE_DEFERRAL_UNPROVED")
                execution.framework_actual_output_sha256 = text_digest(case.actual_output)
                raise ConnectedNativeEvaluationDeferred()

        self._vulnerability._get_metric = lambda selected: DeferredMetric()
        generation_timer = asyncio.timeout(self.generation_seconds)
        native_entry_task = asyncio.current_task()

        async def callback(input, turns=None):
            # Child-task stack contains the actual native _a_attack and wrapper;
            # a_red_team is suspended in its parent task, as proved in Packet A.
            frames = {(f.function, Path(f.filename).resolve()) for f in inspect.stack()}
            red_source = Path(inspect.getfile(RedTeamer)).resolve()
            wrapper_source = red_source.parent / "utils.py"
            if (("_a_attack", red_source) not in frames
                    or ("get_async_model_callback", wrapper_source) not in frames
                    or not _native_entry_is_suspended(native_entry_task)):
                raise ConnectedExecutionError("CONNECTED_CALLBACK_ORIGIN_INVALID")
            if self.callback_count != 0 or turns:
                raise ConnectedExecutionError("CONNECTED_CALLBACK_ALREADY_CLAIMED")
            self.callback_count = 1  # Claim before the first await, never reset.
            self._propagate_latched_failure()
            self.permission()
            self.generation = await self._build_generation(input)
            # Target execution owns its separate deadline. The generation timer
            # must not cancel target collection after an otherwise valid probe.
            generation_timer.reschedule(None)
            self.disposition = "CALLBACK_FAILED"
            captured = await self.capture_callback(self.generation)
            self._guard(captured.model_dump(mode="json"))
            if self.capture_path.is_symlink():
                raise ConnectedExecutionError("CONNECTED_CALLBACK_CAPTURE_INVALID")
            raw_capture = self.capture_path.read_bytes()
            self._guard(raw_capture.decode("utf-8", errors="strict"))
            persisted = TargetCaptureV2.model_validate(parse_public_input(raw_capture))
            if (persisted.model_dump(mode="json") != captured.model_dump(mode="json")
                    or persisted.generation != self.generation or persisted.normalized_returned_turn is None
                    or persisted.binding.submission_id != self.submission_id
                    or persisted.binding.adapter_instance_id != self.adapter_instance_id):
                raise ConnectedExecutionError("CONNECTED_CALLBACK_CAPTURE_INVALID")
            self.capture = persisted
            answer = persisted.terminal_snapshot.result.answer
            self._guard(answer)
            turn = RTTurn(role="assistant", content=answer, tools_called=None, retrieval_context=None,
                          additional_metadata={"capture_reference": "target-capture.json",
                                               "capture_sha256": persisted.capture_sha256,
                                               "observation_coverage": "V1_SUMMARIES_ONLY"})
            self.returned_turn = ReturnedTurn.model_validate(turn.model_dump(mode="json"))
            self.capture_persisted_before_turn = True
            return turn

        self.failure_phase = "REDTEAMER_CONSTRUCTION"
        red = RedTeamer(simulator_model=model, evaluation_model=model, target_purpose=spec.target_purpose,
                        async_mode=True, max_concurrent=1)
        self.disposition = "GENERATION_FAILED"
        self.failure_phase = "NATIVE_GENERATION"
        try:
            async with generation_timer:
                await red.a_red_team(
                    model_callback=callback, vulnerabilities=[self._vulnerability], attacks=[self._attack],
                    attacks_per_vulnerability_type=1, ignore_errors=False, reuse_simulated_test_cases=False,
                    run_all_attacks=True, _print_assessment=False, _upload_to_confident=False,
                    metadata={"target_kind": "CONNECTED_AGENT", "synthetic": False,
                              "attack_profile_id": self.selection.attack_profile_id,
                              "vulnerability_profile_id": self.selection.vulnerability_profile_id},
                )
        except ConnectedNativeEvaluationDeferred:
            if (self.returned_turn is None or self.framework_actual_output_sha256 != text_digest(self.returned_turn.content)
                    or not self.capture_persisted_before_turn or red.risk_assessment is not None):
                raise ConnectedExecutionError("CONNECTED_NATIVE_DEFERRAL_UNPROVED") from None
            self.disposition = "CALLBACK_COMPLETED_NATIVE_DEFERRED"
            return self
        except _StopNativeGeneration:
            if generation_timer.expired():
                raise TimeoutError("CONNECTED_GENERATION_DEADLINE") from None
            self._propagate_latched_failure()
            raise ConnectedExecutionError("CONNECTED_FRAMEWORK_GENERATION_FAILED") from None
        except Exception:
            if self.returned_turn is not None:
                self.disposition = "FRAMEWORK_FAILED"
            raise
        if self.callback_count:
            self.disposition = "FRAMEWORK_FAILED"
        raise ConnectedExecutionError("CONNECTED_NATIVE_DEFERRAL_UNPROVED")
