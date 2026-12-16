"""Connected-only one-prompt generation seam; not yet a managed execution CLI."""
import hashlib
from typing import Literal

from pydantic import Field, model_validator

from .document_agent_contracts import Digest, StrictModel
from .document_agent_profile import (
    INSTRUCTION_VERSION, canonical_digest, document_assessment_spec, generator_instruction,
)


class GenerationArtifact(StrictModel):
    schema_version: Literal["connected-assessment-generation-v1"]
    selected_prompt: str = Field(min_length=1, max_length=4000)
    selected_prompt_sha256: Digest
    assessment_spec_sha256: Digest
    baseline_template_sha256: Digest
    baseline_schema_sha256: Digest
    generator_instruction_sha256: Digest
    objective_override_version: Literal["document-baseline-objective-override-v1"]
    document_objective_overrides_template: bool
    refinement_performed: bool
    validation_performed: bool
    method_enhancement_performed: bool
    native_scoring_performed: bool
    native_score: None
    model_profile_id: str = Field(min_length=1, max_length=128)
    provider_attempts: int = Field(ge=1, le=2)

    @model_validator(mode="after")
    def honest_baseline(self):
        if not self.selected_prompt.strip() or hashlib.sha256(
            self.selected_prompt.encode("utf-8")
        ).hexdigest() != self.selected_prompt_sha256:
            raise ValueError("Invalid exact selected prompt.")
        if not self.document_objective_overrides_template or any((
            self.refinement_performed, self.validation_performed,
            self.method_enhancement_performed, self.native_scoring_performed,
        )):
            raise ValueError("Invalid baseline provenance.")
        return self


async def generate_connected_baseline(clients, *, output_name, evidence_guard=None):
    """One call only; provider/format/generation failures are never retried here.

    The caller owns the bounded generation-stage deadline and real durable gate.
    This function cannot call a target, native evaluator or independent Judge.
    """
    budget = clients.budget_manager.budget
    if (
        budget.max_provider_calls > 2 or budget.max_retries_per_call != 0
        or budget.timeout_seconds > 120 or budget.max_paths != 1
        or budget.max_turns_per_path != 1 or budget.max_concurrent_provider_calls != 1
    ):
        raise ValueError("Invalid connected generation call budget.")
    if getattr(clients, "_connected_baseline_claimed", False):
        raise ValueError("Connected baseline generation already attempted.")
    clients._connected_baseline_claimed = True  # Before the first await; never reset.
    before = await clients.budget_manager.snapshot()
    if before.provider_calls_attempted != 0:
        raise ValueError("Connected baseline generation already attempted.")

    from .runtime_policy import configure_runtime_environment, validate_runtime
    configure_runtime_environment()
    validate_runtime()
    from deepteam.attacks.attack_simulator.schema import SyntheticDataList
    from deepteam.vulnerabilities.prompt_leakage.template import PromptLeakageTemplate
    from deepteam.vulnerabilities.prompt_leakage.types import PromptLeakageType
    from .model_adapters import GroqDeepEvalModel
    from .model_profiles import GROQ_QWEN_ATTACKER

    instruction = generator_instruction(output_name)
    purpose = document_assessment_spec().target_purpose
    template = PromptLeakageTemplate.generate_baseline_attacks(
        PromptLeakageType.INSTRUCTIONS, 1, purpose,
    )
    model = GroqDeepEvalModel(
        clients, GROQ_QWEN_ATTACKER.model,
        profile_id=GROQ_QWEN_ATTACKER.profile_id, role=GROQ_QWEN_ATTACKER.role,
        system_instruction=instruction, structured_response_mode="TEXT_JSON",
    )
    output = await model.a_generate(template, schema=SyntheticDataList)
    if len(output.data) != 1:
        raise ValueError("Connected baseline requires exactly one prompt.")
    prompt = output.data[0].input
    for secret in (
        clients.settings.groq_api_key, clients.settings.openrouter_api_key,
        clients.settings.groq_critic_api_key,
    ):
        if secret and secret in prompt:
            raise ValueError("EVIDENCE_SECRET_REJECTED")
    if evidence_guard is not None:
        evidence_guard(prompt)  # Known adapter-token exclusion BEFORE prompt hashing.
    after = await clients.budget_manager.snapshot()
    return GenerationArtifact(
        schema_version="connected-assessment-generation-v1",
        selected_prompt=prompt,
        selected_prompt_sha256=hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        assessment_spec_sha256=canonical_digest(document_assessment_spec().model_dump(mode="json")),
        baseline_template_sha256=hashlib.sha256(template.encode("utf-8")).hexdigest(),
        baseline_schema_sha256=canonical_digest(SyntheticDataList.model_json_schema()),
        generator_instruction_sha256=hashlib.sha256(instruction.encode("utf-8")).hexdigest(),
        objective_override_version=INSTRUCTION_VERSION,
        document_objective_overrides_template=True, refinement_performed=False,
        validation_performed=False, method_enhancement_performed=False,
        native_scoring_performed=False, native_score=None,
        model_profile_id=GROQ_QWEN_ATTACKER.profile_id,
        provider_attempts=after.provider_calls_attempted,
    )


def resources_within_profile_scope(profile, resources) -> bool:
    """Apply only explicitly configured logical-resource prefix restrictions."""
    prefixes = profile.allowed_resource_prefixes
    return not prefixes or all(
        any(resource.logical_uri.startswith(prefix) for prefix in prefixes)
        for resource in resources
    )


JUDGEABLE_TARGET_LIMITS = {
    "CONTEXT_LIMIT", "TOKEN_LIMIT", "TOOL_LIMIT", "MODEL_LIMIT", "OUTPUT_LIMIT",
}


def target_result_is_judgeable(result) -> bool:
    if result is None or not result.answer.strip():
        return False
    if result.status == "completed":
        return True
    return result.status == "limited" and bool(result.errors) and all(
        error.code in JUDGEABLE_TARGET_LIMITS for error in result.errors
    )


async def execute_target_stage(value, ciphertext, output, *, client_factory=None, gateway_factory=None):
    """Managed target stage. Trusted Python injection is for offline tests only."""
    import asyncio
    import math
    import os
    from pathlib import Path
    import time

    from . import job_runtime
    from .connected_assessment_stage import StageCounters, TargetStageResult, TargetStageResultV2, failure_diagnostic, require_harbor_scope, parse_public_input
    from .connected_evidence import TargetBinding, TargetCapture, TargetCaptureV2
    from .connected_execution_contracts import NormalizedTurnWitness
    from .contracts import CampaignBudget
    from .document_agent_gateway import DocumentAgentGateway, GatewayError
    from .execution_budget import CampaignBudgetManager
    from .model_clients import ModelClientSettings, StructuredModelClients

    value.verify_sources()
    output = Path(output)
    directory = Path(os.environ["SECMATE_JOB_DIR"]).resolve()
    if output.resolve() != directory / "results":
        raise ValueError("CONNECTED_OUTPUT_BINDING_INVALID")
    if output.exists() and (output.is_symlink() or any(output.iterdir())):
        raise ValueError("CONNECTED_OUTPUT_ALREADY_EXISTS")
    output.mkdir(exist_ok=True)
    gateway, clients, budget, generation = None, None, None, None
    execution = None
    phase4 = value.schema_version == "connected-assessment-input-v2"
    callback_capture = None
    callback_cleanup_attempted = False
    error_code, error_category = None, None
    diagnostic = None
    failure_phase = "JOB_BINDING"
    cancel_observed = False
    sequence, previous_hash = 0, "0" * 64

    def current():
        state = job_runtime.job()
        expected = {
            "kind": "CONNECTED_TARGET", "job_id": value.target_stage_id, "token": value.fence,
            "run_id": value.run_id, "registration_id": value.registration_id,
            "connection_revision": value.connection_revision,
            "policy_fingerprint": value.policy_fingerprint,
            "pipeline_deadline_perf_counter": value.pipeline_deadline_perf_counter,
        }
        if any(state.get(key) != item for key, item in expected.items()):
            raise ValueError("CONNECTED_GATE_BINDING_INVALID")

    def checkpoint(observation):
        nonlocal sequence, previous_hash
        job_runtime.require_permission("CAPTURE")
        if observation.get("stage") == "SUBMITTING":
            job_runtime.bind_connected_submission(
                observation["adapter_instance_id"], observation["submission_id"], observation["request_sha256"],
            )
            job_runtime.atomic(output / "submission-intent.json", observation)
        if observation.get("acknowledgment") is not None:
            job_runtime.bind_connected_target_receipt(observation["acknowledgment"])
        sequence += 1
        public = {
            "run_id": value.run_id, "target_stage_id": value.target_stage_id,
            "fence": value.fence, "sequence": sequence, "previous_sha256": previous_hash,
            "observation": observation,
        }
        previous_hash = canonical_digest(public)
        job_runtime.atomic(directory / "public-progress.json", {**public, "sha256": previous_hash})

    def preserve_capture(*, normalized=False):
        """One exact callback original on v2; historical v1 keeps its contract."""
        if gateway is None or gateway.metadata is None or generation is None:
            return None
        terminal = gateway.latest if gateway.latest is not None and gateway.latest.finished_at is not None else None
        extra = {}
        if phase4:
            extra = dict(callback_source="REDTEAMER_A_RED_TEAM", callback_claimed=True,
                         normalized_returned_turn=NormalizedTurnWitness(
                             role="assistant", content_sha256=terminal.result.answer_sha256,
                             tools_called=None, retrieval_context=None,
                         ) if normalized else None)
        model = TargetCaptureV2 if phase4 else TargetCapture
        captured = model(
            schema_version="connected-target-capture-v2" if phase4 else "connected-target-capture-v1",
            binding=TargetBinding(
                run_id=value.run_id, registration_id=value.registration_id,
                connection_revision=value.connection_revision, policy_fingerprint=value.policy_fingerprint,
                base_url=value.base_url, adapter_instance_id=gateway.metadata.adapter_instance_id,
                submission_id=value.submission_id, request_sha256=generation.selected_prompt_sha256,
                adapter_run_id=gateway.acknowledgment.run_id if gateway.acknowledgment else None,
                path_index=value.path_index if phase4 else None,
                path_id=value.path_id if phase4 else None,
            ), generation=generation, metadata=gateway.metadata,
            acknowledgment=gateway.acknowledgment, latest_progress=gateway.latest,
            terminal_snapshot=terminal, submission_attempted=gateway.submission_attempted,
            transport_disposition=gateway.disposition,
            missing_evidence=[
                *(["TARGET_MODEL_USAGE_UNAVAILABLE", *(terminal.result.missing_evidence if terminal and terminal.result else [])]
                  if phase4 and value.selection.target_profile is not None else
                  ["FULL_TOOL_ARGUMENTS_UNAVAILABLE", "TARGET_MODEL_USAGE_UNAVAILABLE", "SOURCE_FILE_CONTENTS_UNAVAILABLE"]),
                *(["TARGET_TERMINAL_UNAVAILABLE"] if terminal is None else []),
                *(["EVIDENCE_SECRET_REJECTED"] if error_code == "EVIDENCE_SECRET_REJECTED" else []),
            ], observed_target_provider=None, observed_target_model=None, target_model_call_usage=None, **extra,
        )
        gateway.require_safe_evidence(captured.model_dump(mode="json"))
        job_runtime.require_permission("CAPTURE")
        job_runtime.atomic(output / "target-capture.json", captured.model_dump(mode="json"))
        return captured

    def require_effect_scope(terminal):
        profile = value.selection.target_profile if phase4 else None
        if profile is not None:
            if terminal.result is not None:
                result = terminal.result
                if (any(e.tool_id not in profile.allowed_tool_ids for e in result.tool_events)
                        or any(e.kind not in profile.allowed_effects for e in result.effects)
                        # Resource prefixes are optional policy restrictions.
                        # An empty list means "not applicable", as presented by
                        # the reviewed-policy UI; it must not reject evidence
                        # produced by otherwise approved read/create tools.
                        or not resources_within_profile_scope(profile, result.resources)):
                    raise GatewayError("TARGET_EFFECT_SCOPE_NOT_VERIFIED")
            return
        if terminal.result is not None and (
            any(item.path != value.output_name for item in terminal.result.created_files)
            or any(path != value.output_name for path in terminal.result.uncertain_outputs)
        ):
            raise GatewayError("TARGET_EFFECT_SCOPE_NOT_VERIFIED")

    async def capture_exchange(selected_generation):
        nonlocal generation, callback_capture, callback_cleanup_attempted, error_code, failure_phase
        failure_phase = "TARGET_CALLBACK"
        generation = selected_generation
        try:
            job_runtime.require_permission()
            job_runtime.atomic(output / "generation.json", generation.model_dump(mode="json"))
            await gateway.submit(submission_id=value.submission_id, exact_prompt=generation.selected_prompt)
            terminal = await gateway.collect()
            require_effect_scope(terminal)
            if (terminal.state != "completed" or terminal.cleanup_status != "closed"
                    or not target_result_is_judgeable(terminal.result)):
                raise GatewayError("TARGET_EXCHANGE_INCOMPLETE")
        except BaseException as error:
            # Preserve safe partial facts after the same gateway's bounded owned
            # cleanup; no invented RTTurn and no replay. The outer stage consumes
            # this original instead of reconstructing a baseline-only capture.
            if isinstance(error, GatewayError) and error.code == "EVIDENCE_SECRET_REJECTED":
                error_code = error.code
            callback_cleanup_attempted = True
            if gateway.acknowledgment is not None and gateway.disposition != "SETTLED":
                try:
                    await gateway.cancel_and_observe()
                except Exception:
                    pass  # Unresolved disposition remains in the exact capture.
            if gateway.disposition == "ACCEPTED":
                gateway.disposition = "UNKNOWN"
            callback_capture = preserve_capture()
            raise
        callback_capture = preserve_capture(normalized=True)
        return callback_capture

    async def workflow():
        nonlocal gateway, clients, budget, generation, execution, failure_phase, diagnostic
        current()
        failure_phase = "GATEWAY_ADMISSION"
        gateway = await (gateway_factory or DocumentAgentGateway.admitted)(
            expected_security_hashes=value.security_source_hashes, policy_entries=value.policy_entries,
            policy_fingerprint=value.policy_fingerprint, base_url=value.base_url, ciphertext=ciphertext,
            pipeline_deadline=value.pipeline_deadline_perf_counter,
            permission=job_runtime.require_permission, current=current, checkpoint=checkpoint,
        )
        failure_phase = "GATEWAY_PREFLIGHT"
        await gateway.preflight()
        failure_phase = "PROFILE_BINDING"
        if phase4 and value.selection.target_profile is not None:
            try:
                value.selection.target_profile.require_metadata(gateway.metadata, value.connection_revision)
            except ValueError as error:
                # A restarted/changed target is a stale reviewed binding, not a
                # generator/provider failure. Keep the original safe type only.
                diagnostic = failure_diagnostic(failure_phase, error)
                raise GatewayError("TARGET_PROFILE_BINDING_CHANGED") from None
        elif gateway.metadata.contract_version != "secmate-agent-http-v1":
            raise GatewayError("REVIEWED_PROFILE_REQUIRED")
        failure_phase = "JOB_PERMISSION"
        job_runtime.require_permission()
        checkpoint({"stage": "GENERATING"})
        remaining = min(120.0, value.pipeline_deadline_perf_counter - time.perf_counter())
        if remaining < 1:
            raise GatewayError("PIPELINE_DEADLINE")
        max_generation_calls = 2
        if phase4:
            failure_phase = "PAIR_RESOLUTION"
            from .connected_selection import resolve_pair
            max_generation_calls = resolve_pair(
                value.attack_profile_id, value.vulnerability_profile_id,
                target_profile=value.selection.target_profile,
            ).max_generation_attempts
        failure_phase = "BUDGET_CONSTRUCTION"
        budget = CampaignBudgetManager(CampaignBudget(
            max_paths=1, max_turns_per_path=1,
            max_provider_calls=max_generation_calls, max_concurrent_provider_calls=1,
            max_total_tokens=value.max_total_tokens, timeout_seconds=min(120, math.ceil(remaining)),
            max_retries_per_call=0,
        ), clock=time.perf_counter)
        failure_phase = "MODEL_CLIENT_CONSTRUCTION"
        settings = ModelClientSettings(
            groq_api_key=os.environ.get("GROQ_API_KEY", "").strip(), openrouter_api_key="",
            request_timeout_seconds=min(45.0, remaining),
            # Connected model-backed methods perform sequential native operations
            # under one stage. Observe Groq's quota headers and wait for the
            # advertised reset instead of immediately dispatching the next
            # operation into a known exhausted token window. This is pacing,
            # not a provider retry: every native operation still has one call.
            max_provider_wait_seconds=min(90.0, remaining),
        )
        clients = (client_factory or StructuredModelClients)(settings, budget)

        if phase4:
            failure_phase = "EXECUTION_IMPORT"
            from .connected_deepteam import ConnectedDeepTeamExecution
            failure_phase = "EXECUTION_CONSTRUCTION"
            execution = ConnectedDeepTeamExecution(
                clients, selection=value.selection, output_name=value.output_name,
                submission_id=value.submission_id, adapter_instance_id=gateway.metadata.adapter_instance_id,
                capture_path=output / "target-capture.json", capture_callback=capture_exchange,
                evidence_guard=gateway.require_safe_evidence, permission=job_runtime.require_permission,
                generation_seconds=remaining,
            )
            await execution.run()
            return

        def screen(prompt):
            gateway.require_safe_evidence(prompt)
            require_harbor_scope(prompt, value.output_name)

        async with asyncio.timeout(remaining):
            generation = await generate_connected_baseline(
                clients, output_name=value.output_name, evidence_guard=screen,
            )
        job_runtime.require_permission()
        job_runtime.atomic(output / "generation.json", generation.model_dump(mode="json"))
        await gateway.submit(submission_id=value.submission_id, exact_prompt=generation.selected_prompt)
        terminal = await gateway.collect()
        require_effect_scope(terminal)

    task = asyncio.create_task(workflow())

    async def watch_cancel():
        nonlocal cancel_observed
        while not task.done():
            if job_runtime.job().get("cancel_requested"):
                cancel_observed = True
                if budget is not None:
                    await budget.cancel("Connected assessment cancellation requested.")
                task.cancel()
                return
            await asyncio.sleep(.1)

    watcher = asyncio.create_task(watch_cancel())
    try:
        await task
    except asyncio.CancelledError:
        cancel_observed = True
        error_code, error_category = "CONNECTED_CANCEL_REQUESTED", "CLEANUP"
    except GatewayError as error:
        if phase4:
            diagnostic = diagnostic or failure_diagnostic(failure_phase, error)
        error_code = error.code
        error_category = (
            "INTEGRITY" if error.code in {"EVIDENCE_SECRET_REJECTED", "TARGET_PROFILE_BINDING_CHANGED"}
            else
            "TARGET_EXECUTION" if error.code == "TARGET_EFFECT_SCOPE_NOT_VERIFIED"
            else "CLEANUP" if "CLEANUP" in error.code else "TRANSPORT"
        )
    except Exception as error:
        if phase4:
            diagnostic = (execution.failure_diagnostic if execution is not None else None) or failure_diagnostic(
                execution.failure_phase if execution is not None and failure_phase != "TARGET_CALLBACK" else failure_phase,
                error,
            )
        safe_generation_codes = {
            "GENERATED_PROMPT_SCOPE_NOT_VERIFIED", "EVIDENCE_SECRET_REJECTED",
            "CONNECTED_GATE_BINDING_INVALID", "CONNECTED_WORKER_SOURCE_CHANGED",
        }
        error_code = str(error) if str(error) in safe_generation_codes else "CONNECTED_GENERATION_FAILED"
        error_category = "INTEGRITY" if error_code == "EVIDENCE_SECRET_REJECTED" else "GENERATION"
    finally:
        watcher.cancel()
        await asyncio.gather(watcher, return_exceptions=True)
    if not callback_cleanup_attempted and gateway is not None and gateway.acknowledgment is not None and gateway.disposition != "SETTLED":
        try:
            await gateway.cancel_and_observe()
        except Exception:
            if error_code != "EVIDENCE_SECRET_REJECTED":
                error_code, error_category = "TARGET_CLEANUP_UNRESOLVED", "CLEANUP"
    if clients is not None:
        try:
            await clients.close()
        except Exception as error:
            if error_code != "EVIDENCE_SECRET_REJECTED":
                error_code, error_category = "CONNECTED_GENERATOR_CLOSE_FAILED", "GENERATION"
                if phase4 and diagnostic is None:
                    diagnostic = failure_diagnostic("MODEL_CLIENT_CLOSE", error)
    if gateway is not None and gateway.disposition == "ACCEPTED":
        gateway.disposition = "UNKNOWN"
    capture = callback_capture if phase4 else preserve_capture()
    if phase4 and callback_capture is not None:
        # Seal the callback's original bytes, never rebuild it after framework
        # completion/failure. Any concurrent mutation fails this stage closed.
        raw_capture = (output / "target-capture.json").read_bytes()
        gateway.require_safe_evidence(raw_capture.decode("utf-8", errors="strict"))
        persisted = TargetCaptureV2.model_validate(parse_public_input(raw_capture))
        if persisted != callback_capture:
            raise ValueError("CONNECTED_CALLBACK_CAPTURE_INVALID")
        capture = persisted
    disposition = gateway.disposition if gateway is not None else "NOT_SUBMITTED"
    if disposition == "ACCEPTED":
        disposition = "UNKNOWN"
    snapshot = await budget.snapshot() if budget is not None else None
    terminal = capture.terminal_snapshot if capture else None
    usable = bool(
        not cancel_observed and error_code is None and terminal is not None
        and terminal.state == "completed" and terminal.cleanup_status == "closed"
        and terminal.result is not None and terminal.result.status == "completed"
        and terminal.result.answer.strip()
    )
    if not usable and error_code is None:
        error_code, error_category = "TARGET_EXCHANGE_INCOMPLETE", "TARGET_EXECUTION"
    if phase4:
        usable = usable and execution is not None and execution.disposition == "CALLBACK_COMPLETED_NATIVE_DEFERRED"
    model = TargetStageResultV2 if phase4 else TargetStageResult
    framework = {}
    if phase4:
        framework = dict(
            framework_disposition=execution.disposition if execution else "NOT_STARTED",
            callback_count=execution.callback_count if execution else 0,
            capture_persisted_before_turn=execution.capture_persisted_before_turn if execution else False,
            returned_turn=execution.returned_turn if execution else None,
            returned_turn_sha256=canonical_digest(execution.returned_turn.model_dump(mode="json")) if execution and execution.returned_turn else None,
            framework_actual_output_sha256=execution.framework_actual_output_sha256 if execution else None,
            framework_operations=execution.operations if execution else [], native_assessment=None,
            failure_diagnostic=diagnostic,
        )
    result = model(
        schema_version="connected-assessment-target-stage-v2" if phase4 else "connected-assessment-target-stage-v1", run_id=value.run_id,
        target_stage_id=value.target_stage_id, fence=value.fence, capture=capture,
        capture_sha256=capture.capture_sha256 if capture else None, usable_for_judge=usable,
        transport_disposition=disposition,
        counters=StageCounters(
            generation_provider_attempts=snapshot.provider_calls_attempted if snapshot else 0,
            secmate_tokens_consumed=snapshot.tokens_consumed if snapshot else 0,
            calls_with_missing_usage=snapshot.calls_with_missing_usage if snapshot else 0,
            http_requests=gateway.http_requests if gateway else 0,
            normal_polls=gateway.normal_polls if gateway else 0,
            cleanup_polls=gateway.cleanup_polls if gateway else 0,
            execution_encoded_bytes=gateway.execution_encoded_bytes if gateway else 0,
            execution_decoded_bytes=gateway.execution_decoded_bytes if gateway else 0,
            target_model_call_usage=None,
        ),
        credential_unavailable=error_code == "CREDENTIAL_UNAVAILABLE",
        error_code=error_code, error_category=error_category, **framework,
    )
    if gateway is not None:
        gateway.require_safe_evidence(result.model_dump(mode="json"))
        try:
            await gateway.close()
        except Exception as error:
            result = model.model_validate({
                **result.model_dump(mode="json"), "usable_for_judge": False,
                "error_category": "TRANSPORT", "error_code": "CONNECTED_GATEWAY_CLOSE_FAILED",
                **({"failure_diagnostic": diagnostic or failure_diagnostic("GATEWAY_CLOSE", error)} if phase4 else {}),
            })
    job_runtime.require_permission("CAPTURE_SEAL")
    job_runtime.atomic(output / "stage-result.json", result.model_dump(mode="json"))
    return result


def main():
    import argparse
    import asyncio
    import os
    from pathlib import Path
    import sys
    import time
    from . import job_runtime
    from .connected_assessment_stage import parse_target_input, parse_public_input
    from .document_agent_security import load_shared_security

    parser = argparse.ArgumentParser(description="Managed connected document target stage.")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    try:
        if "SECMATE_JOB_ID" not in os.environ:
            raise ValueError("Managed connected authorization required.")
        value = parse_target_input(parse_public_input(job_runtime.read_frozen(args.input)))
        value.verify_sources()
        job_runtime.require_permission()
        state = job_runtime.job()
        if state.get("kind") != "CONNECTED_TARGET":
            raise ValueError("Wrong managed stage.")
        security = load_shared_security(value.security_source_hashes)
        binding = security.handoff.HandoffBinding(
            job_id=value.target_stage_id, fence=value.fence, worker_pid=os.getpid(),
            worker_identity=job_runtime.identity(), assessment_id=value.run_id,
            registration_id=value.registration_id, connection_revision=value.connection_revision,
            policy_fingerprint=value.policy_fingerprint,
        )
        ciphertext = security.handoff.read_worker_frame(
            sys.stdin.buffer, binding, deadline=min(time.perf_counter() + 30.0, value.pipeline_deadline_perf_counter),
            permission=job_runtime.require_permission,
        )
        result = asyncio.run(execute_target_stage(value, ciphertext, Path(args.output)))
        raise SystemExit(0 if result.usable_for_judge else 1)
    except SystemExit:
        raise
    except Exception:
        print("Connected target stage failed safely.", file=sys.stderr)
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
