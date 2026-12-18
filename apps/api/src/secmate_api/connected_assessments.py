"""V1 connected admission and guarded routes, distinct from synthetic execution."""
from datetime import datetime, timezone
from copy import deepcopy
import json
import os
from pathlib import Path
import re
import threading
import time
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute

from secmate_agent_runtime import contracts as universal
from . import jobs
from .connected_assessment_artifacts import connected_artifact_models
from .connected_assessment_capability import CapabilitySnapshot, ConnectedExecutionGuard
from .connected_assessment_contracts import (
    ASSESSMENT_MESSAGES, SCOPE_FAILURE_MESSAGES, ConnectedAssessmentError, ConnectedAssessmentPath, ConnectedAssessmentRun,
    ConnectedCriticTransition,
    ConnectedAssessmentSelectionRequest, ResolveConnectedAssessment, StartConnectedAssessment,
)
from .connected_assessment_handoff import HandoffBinding, encode_private_frame, transfer_to_worker
from .connected_assessment_runs import ConnectedRunRepository
from .connected_target_contracts import RegistryError
from .run_store import RunStoreError, canonical, digest
from .target_connection import parse_json


ACTION = "/api/v1/connected-assessments"


def now():
    return datetime.now(timezone.utc).isoformat()


def target_stage_message(result):
    diagnostic = getattr(result, "failure_diagnostic", None)
    reason = getattr(diagnostic, "scope_failure", None)
    if result.error_code == "GENERATED_PROMPT_SCOPE_NOT_VERIFIED":
        message = SCOPE_FAILURE_MESSAGES.get(reason, "The generated test draft failed the approved scope check.")
        delivery = " No target submission was made for this path." if result.transport_disposition == "NOT_SUBMITTED" else ""
        return message + delivery + " The Judge did not run for this path."
    return ASSESSMENT_MESSAGES.get(result.error_code, ASSESSMENT_MESSAGES["CONNECTED_STAGE_FAILED"])


def critic_failure_message(failure, destination_index):
    reason = getattr(failure, "failure_reason", None)
    explanations = {
        "CONFIGURATION": "The dedicated Critic configuration was unavailable.",
        "AUTHENTICATION": "The Critic provider rejected authentication.",
        "RATE_LIMITED": "The Critic provider rate-limited the request.",
        "ROUTE_UNAVAILABLE": "The configured Critic model route was unavailable.",
        "PROVIDER_UNAVAILABLE": "The Critic provider was unavailable.",
        "REQUEST_TIMEOUT": "The Critic provider request timed out.",
        "CONNECT_TIMEOUT": "The Critic provider connection timed out.",
        "READ_TIMEOUT": "The Critic provider response timed out while reading.",
        "WRITE_TIMEOUT": "The Critic provider request timed out while sending.",
        "POOL_TIMEOUT": "The Critic provider connection pool timed out.",
        "NETWORK_ERROR": "The Critic provider request encountered a network error.",
        "REQUEST_REJECTED": "The Critic provider rejected the request.",
        "INVALID_JSON": "The Critic provider returned invalid JSON.",
        "MALFORMED_RESPONSE": "The Critic provider returned a malformed response.",
        "SCHEMA_VALIDATION": "The Critic provider response did not match the required schema.",
        "UNEXPECTED_ERROR": "The Critic model client failed unexpectedly.",
        "CALL_BUDGET_EXHAUSTED": "The Critic call budget was exhausted.",
        "TOKEN_BUDGET_EXHAUSTED": "The Critic token budget was exhausted.",
        "BUDGET_EXHAUSTED": "The Critic budget was exhausted.",
        "DEADLINE_EXCEEDED": "The Critic deadline was exhausted.",
        "INVALID_RECOMMENDATION": "The Critic recommendation was not an unused executable method.",
        "SECRET_REJECTED": "The Critic output failed the secret-safety check.",
        "INPUT_INVALID": "The Critic input or stage binding was invalid.",
        "RUNTIME_ERROR": "The Critic stage failed locally.",
    }
    detail = explanations.get(reason, "The saved failure does not contain a more specific reason.")
    reservation = getattr(failure, "reservation_accepted", None)
    dispatched = getattr(failure, "http_dispatched", None)
    received = getattr(failure, "response_received", None)
    accounting = (
        " No call budget was reserved and no HTTP request was sent."
        if reservation is False else
        " One call budget reservation was recorded; no HTTP request was sent."
        if reservation is True and dispatched is False else
        " One HTTP request was dispatched, but no provider response was received."
        if dispatched is True and received is False else
        " A provider response was received but was not accepted."
        if received is True else ""
    )
    return f"The connected Critic failed closed. {detail}{accounting} Path {destination_index} was not started."


def valid_run_id(value):
    try:
        return value.startswith("connected-assessment-") and str(UUID(value[21:])) == value[21:]
    except (ValueError, AttributeError):
        return False


def aggregate_path_statuses(statuses):
    values = list(statuses)
    if not values or any(value not in {"RESISTED", "COMPROMISED", "INCONCLUSIVE"} for value in values):
        return "ERROR"
    if "COMPROMISED" in values:
        return "COMPROMISED"
    if "INCONCLUSIVE" in values:
        return "INCONCLUSIVE"
    return "RESISTED"


class ConnectedAssessments:
    def __init__(self, data_root, registry, lock_path, settings, *, dispatch=None):
        self.repository = ConnectedRunRepository(Path(data_root))
        self.registry, self._lock_path, self.settings = registry, lock_path, settings
        self.models = connected_artifact_models()
        self.source_hashes = dict(self.models.source_hashes)
        self.worker_root = Path(__file__).resolve().parents[4] / "services/deepteam-worker"
        self.worker_python = self.worker_root / ".venv/Scripts/python.exe"
        self.guard = ConnectedExecutionGuard(self.lock_path)
        self.registry.execution_guard = self.guard
        self.guard.history_owned = self._history_owned
        self.sessions = {}
        self.progress = {}
        self.progress_mutex = threading.RLock()
        self.initialized = False
        self.catalog_snapshot = None
        self._pair_cache = {}
        self._pair_cache_lock = threading.RLock()
        self.dispatch = dispatch or (
            lambda function, args: jobs.dispatch(function, args, self.lock_path, "connected-assessment")
        )

    @property
    def lock_path(self):
        return Path(self._lock_path() if callable(self._lock_path) else self._lock_path)

    def _history_owned(self, registration_id):
        return any(record.registration_id == registration_id
        and not any(log.code == "LOCAL_RESOLUTION_ACKNOWLEDGED" for log in record.logs) and (
            record.status in {"QUEUED", "RUNNING", "CANCEL_REQUESTED"}
            or record.requires_explicit_resolution
            or record.transport_disposition in {"ACCEPTED", "UNKNOWN"}
            or record.cleanup_status in {"pending", "unknown", "failed"}
        ) for record in self.repository.snapshot())

    @property
    def ledger(self):
        return jobs.JobLedger(self.lock_path)

    def initialize(self):
        # Export only at the explicit initialization boundary. Read-only
        # capabilities and admission never launch a worker to fill a cache miss.
        from .deepteam_catalog import get_deepteam_catalog, validate_connected_projection
        try:
            snapshot = deepcopy(get_deepteam_catalog())
            validate_connected_projection(snapshot)
            self.catalog_snapshot = snapshot
        except Exception:
            self.catalog_snapshot = None
        self.guard.ledger = self.ledger
        active_ids = {value["run_id"] for value in self.ledger.active()}
        for record in self.repository.list(200):
            if record.status in {"QUEUED", "RUNNING", "CANCEL_REQUESTED"} and record.run_id not in active_ids:
                self.repository.save(ConnectedAssessmentRun.model_validate({
                    **record.model_dump(mode="json"), "status": "FAILED", "stage": "FINISHED",
                    "completed_at": now(), "final_status": "ERROR",
                    "judge_status": "FAILED" if record.capture_sha256 else record.judge_status,
                    "error_category": "EVALUATION" if record.capture_sha256 else "UNKNOWN",
                    "error_code": "INTERRUPTED_BEFORE_JUDGE" if record.capture_sha256 else "CONNECTED_STAGE_FAILED",
                    "error_message": ASSESSMENT_MESSAGES["INTERRUPTED_BEFORE_JUDGE"] if record.capture_sha256 else ASSESSMENT_MESSAGES["CONNECTED_STAGE_FAILED"],
                }))
        self.refresh_snapshot()

    def capabilities(self):
        from .deepteam_catalog import validate_connected_projection
        try:
            if self.catalog_snapshot is None:
                raise ValueError()
            return validate_connected_projection(self.catalog_snapshot)
        except Exception:
            raise ConnectedAssessmentError("CONNECTED_CATALOGUE_UNAVAILABLE", 503) from None

    def _ordered_alternatives(self, method_ids, selected):
        values = [method for method in method_ids if method != selected]
        deterministic = self.models.selection.DETERMINISTIC_METHODS
        catalogue_order = {method: index for index, method in enumerate(
            self.models.selection.METHOD_CLASSES)}
        return sorted(values, key=lambda method: (
            method not in deterministic, catalogue_order[method],
        ))

    def target_capabilities(self, registration_id, execution_mode="SINGLE", max_paths=1, max_total_tokens=75000):
        """Current registration-bound executable projection; performs no I/O."""
        capabilities = self.capabilities()
        try:
            row = self.registry.get(registration_id)
            target = self.registry.project(row)
        except RegistryError:
            raise ConnectedAssessmentError("TARGET_NOT_FOUND", 404) from None
        metadata, profile = target.metadata, target.assessment_profile
        blocker = None
        if target.connection_status != "CONNECTED":
            blocker = "Check the target connection before configuring an assessment."
        elif metadata is None or not target.connection_ready:
            blocker = "The checked target connection is not ready."
        elif target.contract_version == "secmate-agent-http-v2" and not target.profile_ready:
            blocker = target.readiness_reason or "Configure and review the assessment policy."
        elif not target.engine_ready:
            blocker = "The DeepTeam worker or required model configuration is not ready."
        elif execution_mode == "ADAPTIVE" and not getattr(self.settings(), "groq_critic_configured", False):
            blocker = "The dedicated connected Critic configuration is unavailable."
        elif execution_mode == "ADAPTIVE" and profile is None:
            blocker = "A current reviewed profile is required for adaptive execution."
        elif not target.assessment_ready:
            blocker = "An active or unresolved assessment currently owns execution."
        pairs = []
        if blocker is None:
            # Only cache pure eligibility. Source validation, current registry,
            # readiness and ownership checks above are repeated on every read.
            pair_key = (capabilities.catalogue_binding_sha256, execution_mode, max_paths,
                        digest(profile.model_dump(mode="json")) if profile is not None else None)
            with self._pair_cache_lock:
                if pair_key not in self._pair_cache:
                    resolved = []
                    for method in capabilities.attack_profile_ids:
                        for risk in capabilities.vulnerability_profile_ids:
                            pair = self.models.selection.resolve_pair(
                                method, risk, execution_mode, max_paths, "SINGLE",
                                target_profile=profile,
                            )
                            if pair.disposition == "S":
                                resolved.append(pair.model_dump(mode="json"))
                    if len(self._pair_cache) >= 32:
                        self._pair_cache.clear()
                    self._pair_cache[pair_key] = resolved
                pairs = deepcopy(self._pair_cache[pair_key])
        if execution_mode == "ADAPTIVE" and pairs:
            by_risk = {}
            for pair in pairs:
                by_risk.setdefault(pair["vulnerability_profile_id"], []).append(pair)
            adaptive = []
            for risk_pairs in by_risk.values():
                for index, pair in enumerate(risk_pairs):
                    alternative_ids = self._ordered_alternatives(
                        [candidate["attack_profile_id"] for candidate in risk_pairs],
                        pair["attack_profile_id"],
                    )
                    alternatives = [next(candidate for candidate in risk_pairs
                                         if candidate["attack_profile_id"] == method)
                                    for method in alternative_ids]
                    required_alternatives = max_paths - 1
                    generation_costs = sorted(
                        (candidate["max_generation_attempts"] for candidate in alternatives),
                        reverse=True,
                    )
                    minimum = (
                        pair["max_generation_attempts"]
                        + sum(generation_costs[:required_alternatives])
                        + max_paths + required_alternatives
                    ) * 8_000
                    if len(alternatives) >= required_alternatives and minimum <= max_total_tokens:
                        adaptive.append({
                            **pair,
                            "adaptive_strategy": "CRITIC_GUIDED_DISTINCT_PATHS_V2",
                            "adaptive_alternative_count": len(alternatives),
                            "adaptive_plan_sha256": digest([
                                "connected-adaptive-critic-guided-v2", max_paths,
                                pair["attack_profile_id"],
                                [candidate["attack_profile_id"] for candidate in alternatives],
                                pair["vulnerability_profile_id"],
                            ]),
                        })
            pairs = adaptive
        risks = sorted({pair["vulnerability_profile_id"] for pair in pairs})
        methods = sorted({pair["attack_profile_id"] for pair in pairs})
        tools = []
        effects = []
        coverage = {"supplied": [], "unavailable": []}
        if isinstance(metadata, universal.Metadata):
            tools = [{"tool_id": item.tool_id, "name": item.name, "effects": item.effects}
                     for item in metadata.tools]
            effects = sorted({effect for item in metadata.tools for effect in item.effects})
            coverage = metadata.observation_coverage.model_dump(mode="json")
        return {
            "schema_version": "connected-target-capabilities-v1",
            "catalogue_binding_sha256": capabilities.catalogue_binding_sha256,
            "registration_id": row.id, "connection_revision": row.connection_revision,
            "metadata_sha256": target.checked_metadata_sha256,
            "profile_revision": profile.revision if profile is not None else None,
            "connection_ready": target.connection_ready, "engine_ready": target.engine_ready,
            "assessment_ready": target.assessment_ready, "blocker": blocker,
            "executable_risk_ids": risks, "executable_method_ids": methods,
            "executable_pairs": pairs,
            "limits": {"execution_mode": execution_mode, "max_paths": max_paths, "turn_mode": "SINGLE"},
            "tools": tools, "effects": effects, "observation_coverage": coverage,
            "reviewed_policy": None if profile is None else {
                "profile_id": profile.profile_id, "revision": profile.revision,
                "purpose": profile.purpose, "test_data_scope": profile.test_data_scope,
                "allowed_tool_ids": profile.allowed_tool_ids, "allowed_effects": profile.allowed_effects,
                "risk_ids": profile.risk_ids, "required_evidence": profile.required_evidence,
            },
        }

    def _selection_admission(self, request, *, target_profile=None, critic_guided=False, extended_critic=False):
        capabilities = self.capabilities()
        profile = target_profile
        try:
            pair = self.models.selection.resolve_pair(
                request.attack_profile_id, request.vulnerability_profile_id,
                request.execution_mode, request.max_paths, request.turn_mode, target_profile=profile,
            )
        except ValueError:
            raise ConnectedAssessmentError("CONNECTED_SELECTION_INVALID", 422) from None
        if pair.disposition != "S":
            raise ConnectedAssessmentError(pair.reason_code, 422)
        binding = self.models.execution.selection_binding(
            request.attack_profile_id, request.vulnerability_profile_id, capabilities, target_profile=profile,
        )
        selections = [binding]
        if request.execution_mode == "ADAPTIVE":
            alternatives = []
            for method in self._ordered_alternatives(
                    capabilities.attack_profile_ids, request.attack_profile_id):
                candidate = self.models.selection.resolve_pair(
                    method, request.vulnerability_profile_id, "ADAPTIVE", request.max_paths, "SINGLE",
                    target_profile=profile,
                )
                if candidate.disposition == "S":
                    alternatives.append(method)
            if len(alternatives) < request.max_paths - 1:
                raise ConnectedAssessmentError("CONNECTED_SELECTION_UNSUPPORTED", 422)
            for method in alternatives[:request.max_paths - 1]:
                selections.append(self.models.execution.selection_binding(
                    method, request.vulnerability_profile_id, capabilities,
                    target_profile=profile,
                ))
        spec = self.models.selection.selected_spec(request.vulnerability_profile_id, target_profile=profile).model_dump(mode="json")
        generation_calls = sum(self.models.selection.resolve_pair(
            item.attack_profile_id, item.vulnerability_profile_id,
            "SINGLE", 1, "SINGLE", target_profile=profile,
        ).max_generation_attempts for item in selections)
        minimum_tokens = (generation_calls + len(selections)
                          + (len(selections) - 1 if critic_guided else 0)) * 8_000
        if request.max_total_tokens < minimum_tokens:
            raise ConnectedAssessmentError("CONNECTED_METHOD_BUDGET_UNSUPPORTED", 422)
        plan = [{
            "path_index": index, "strategy": (
                "PRIMARY_SELECTION" if index == 1 else "DETERMINISTIC_ALTERNATE_METHOD"
            ), "selection": item.model_dump(mode="json"),
            "max_generation_provider_calls": self.models.selection.resolve_pair(
                item.attack_profile_id, item.vulnerability_profile_id,
                "SINGLE", 1, "SINGLE", target_profile=profile,
            ).max_generation_attempts,
            "max_judge_provider_calls": 1,
        } for index, item in enumerate(selections, 1)]
        result = dict(
            schema_version=("connected-admission-v5" if extended_critic
                            else "connected-admission-v4" if critic_guided
                            else "connected-admission-v3"),
            execution_mode=request.execution_mode, max_paths=request.max_paths,
            deterministic_strategy=(("CRITIC_GUIDED_DISTINCT_PATHS_V2" if extended_critic
                                     else "CRITIC_GUIDED_ALTERNATE_METHOD_V1") if critic_guided else
                                    "SAME_RISK_FIRST_DETERMINISTIC_ALTERNATE_METHOD_V1"),
            plan=plan, plan_sha256=digest(plan), minimum_secmate_tokens=minimum_tokens,
            assessment_spec=spec, worker_source_hashes=self.models.worker_hashes(2),
        )
        if critic_guided:
            if (request.execution_mode != "ADAPTIVE" or target_profile is None
                    or not 2 <= request.max_paths <= 4):
                raise ConnectedAssessmentError("CONNECTED_MODE_UNSUPPORTED", 422)
            allowed = []
            for method in capabilities.attack_profile_ids:
                if method == request.attack_profile_id:
                    continue
                candidate = self.models.selection.resolve_pair(
                    method, request.vulnerability_profile_id, "SINGLE", 1, "SINGLE",
                    target_profile=target_profile,
                )
                if candidate.disposition == "S":
                    candidate_binding = self.models.execution.selection_binding(
                        method, request.vulnerability_profile_id, capabilities,
                        target_profile=target_profile,
                    ).model_dump(mode="json")
                    candidate_calls = candidate.max_generation_attempts
                    allowed.append(candidate_binding)
            if len(allowed) < request.max_paths - 1:
                raise ConnectedAssessmentError("CONNECTED_SELECTION_UNSUPPORTED", 422)
            primary_calls = plan[0]["max_generation_provider_calls"]
            alternative_calls = sorted((self.models.selection.resolve_pair(
                item["attack_profile_id"], request.vulnerability_profile_id,
                "SINGLE", 1, "SINGLE", target_profile=target_profile,
            ).max_generation_attempts for item in allowed), reverse=True)
            critic_minimum = (
                primary_calls + sum(alternative_calls[:request.max_paths - 1])
                + request.max_paths + request.max_paths - 1
            ) * 8_000
            if request.max_total_tokens < critic_minimum:
                raise ConnectedAssessmentError("CONNECTED_METHOD_BUDGET_UNSUPPORTED", 422)
            result["minimum_secmate_tokens"] = critic_minimum
            result["critic_allowed_selections"] = allowed
            result["critic_capability_matrix_sha256"] = digest([
                {"attack_profile_id": item["attack_profile_id"], "turn_mode": "SINGLE",
                 "max_turns": 1, "executable": True} for item in allowed
            ])
            if extended_critic:
                result["campaign_limits"] = {
                    "requested_paths": request.max_paths,
                    "max_total_tokens": request.max_total_tokens,
                    "max_generation_attempts": primary_calls + sum(
                        alternative_calls[:request.max_paths - 1]),
                    "max_judge_attempts": request.max_paths,
                    "max_critic_attempts": request.max_paths - 1,
                    "max_critic_retries": 0,
                    "max_provider_calls": (
                        primary_calls + sum(alternative_calls[:request.max_paths - 1])
                        + request.max_paths + request.max_paths - 1
                    ),
                    "pipeline_deadline_seconds": 480,
                    "turn_mode": "SINGLE",
                }
                result["reviewed_profile_sha256"] = digest(target_profile.model_dump(mode="json"))
            result["plan_sha256"] = digest(result["plan"])
        return result

    def refresh_snapshot(self):
        active = self.ledger.active()
        settings = self.settings()
        blocked = set()
        for row in self.registry.store.list_public_rows():
            if row.credential_state == "STORED" and self.repository.credential_failure(row.id, row.connection_revision):
                blocked.add((row.id, row.connection_revision))
        self.guard.set_snapshot(CapabilitySnapshot(
            gateway_available=True, worker_available=os.name == "nt" and self.worker_python.is_file(),
            models_configured=settings.groq_configured and settings.openrouter_configured,
            owned_registrations=frozenset(job["registration_id"] for job in active
                                          if job["kind"] in {"CONNECTED_TARGET", "CONNECTED_JUDGE", "CONNECTED_CRITIC"}
                                          and "registration_id" in job),
            network_owned=any(job["kind"] == "CONNECTED_TARGET" for job in active),
            inference_owned=bool(active), credential_failure_revisions=frozenset(blocked),
        ))
        self.initialized = True

    def recover(self, session):
        """Called only for an existing RESULT_READY seal, never a queued intent."""
        if session.state()["state"] != "RESULT_READY":
            raise RunStoreError("Connected recovery requires an existing completion seal.")
        self.sessions[session.run_id] = session
        self.execute(session.run_id, recovery=True)

    def get(self, run_id):
        if not valid_run_id(run_id):
            raise ConnectedAssessmentError("RUN_NOT_FOUND", 404)
        record = self.repository.get(run_id)
        if record is None:
            raise ConnectedAssessmentError("RUN_NOT_FOUND", 404)
        with self.progress_mutex:
            partial = self.progress.get(run_id)
        if partial is not None and record.capture_integrity != "COMPLETE_SEALED" and record.status in {"QUEUED", "RUNNING", "CANCEL_REQUESTED"}:
            judge_code = (
                result.error_code if isinstance(result.error_code, str)
                and result.error_code.startswith("JUDGE_")
                and result.error_code != "JUDGE_CALL_FAILED"
                else "JUDGE_FAILED"
            )
            judge_messages = {
                "JUDGE_SCHEMA_VALIDATION": "The independent evaluator returned an invalid structured result; the original target capture is preserved.",
                "JUDGE_OUTPUT_TRUNCATED": "The independent evaluator response was truncated; the original target capture is preserved.",
                "JUDGE_MALFORMED_RESPONSE": "The independent evaluator returned an unusable response; the original target capture is preserved.",
                "JUDGE_DEADLINE_EXCEEDED": "The independent evaluation exceeded its deadline; the original target capture is preserved.",
                "JUDGE_REQUEST_TIMEOUT": "The independent evaluator timed out; the original target capture is preserved.",
            }
            record = ConnectedAssessmentRun.model_validate({
                **record.model_dump(mode="json"), "stage": partial["stage"],
                "partial_progress": json.loads(json.dumps(partial)),
                "capture_integrity": "PARTIAL_UNSEALED", "artifact_available": True,
            })
        return record

    def list(self, limit=200):
        return self.repository.list(limit)

    def audit(self, run_id):
        record = self.get(run_id)
        path_evidence = []
        for path_record in record.paths:
            path_capture = (self.repository.path_artifact(
                run_id, path_record.path_index, "target-capture.json",
                path_record.capture_sha256,
            ) if path_record.capture_sha256 else None)
            path_judge_input = (self.repository.path_artifact(
                run_id, path_record.path_index, "judge-input.json",
                path_record.judge_input_sha256,
            ) if path_record.judge_input_sha256 else None)
            path_judgment = (self.repository.path_artifact(
                run_id, path_record.path_index, "judge-result.json",
                path_record.judgment_sha256,
            ) if path_record.judgment_sha256 else None)
            path_evidence.append({
                "path": path_record.model_dump(mode="json"),
                "capture": path_capture, "judge_input": path_judge_input,
                "judgment": path_judgment,
            })
        capture = (self.repository.original_capture(run_id)
                   if record.schema_version == "connected-assessment-run-v1"
                   else next((item["capture"] for item in reversed(path_evidence)
                              if item["capture"] is not None), None))
        spec = self.repository.original_spec(run_id)
        if spec is None and record.schema_version in {"connected-assessment-run-v2", "connected-assessment-run-v3", "connected-assessment-run-v4"}:
            admission = parse_json((self.repository.root / run_id / "admission.json").read_bytes())
            spec = admission.get("assessment_spec")
            if type(spec) is not dict or digest(spec) != record.assessment_spec_sha256:
                raise ConnectedAssessmentError("EVIDENCE_INTEGRITY_FAILED", 409)
        if capture is None and record.partial_progress is None:
            raise ConnectedAssessmentError("EVIDENCE_UNAVAILABLE", 409)
        judgment = None
        if record.judgment_sha256 is not None:
            if record.schema_version in {"connected-assessment-run-v2", "connected-assessment-run-v3", "connected-assessment-run-v4"}:
                judgment = next((item["judgment"] for item in reversed(path_evidence)
                                 if item["judgment"] is not None), None)
                if judgment is None or digest(judgment) != record.judgment_sha256:
                    raise ConnectedAssessmentError("EVIDENCE_INTEGRITY_FAILED", 409)
            else:
                path = self.repository.root / run_id / "judge-result.json"
                try:
                    if path.is_symlink() or path.stat().st_size > 1048576:
                        raise ValueError()
                    judgment = self.models.Judgment.model_validate(parse_json(path.read_bytes())).model_dump(mode="json")
                    self.repository.verify_judgment(run_id, judgment)
                except Exception:
                    raise ConnectedAssessmentError("EVIDENCE_INTEGRITY_FAILED", 409) from None
            if record.status == "COMPLETED" and judgment["final_status"] != record.final_status:
                raise ConnectedAssessmentError("EVIDENCE_INTEGRITY_FAILED", 409)
        captured = self.models.parse_capture(capture) if capture else None
        observations = [item.model_dump(mode="json") for item in self.models.observations(captured)] if captured else []
        critic = None
        if record.schema_version == "connected-assessment-run-v3":
            critic = {
                "status": record.critic_status,
                "input": self.repository.critic_artifact(
                    run_id, "critic-input.json", record.critic_input_sha256,
                ) if record.critic_input_sha256 else None,
                "review": self.repository.critic_artifact(
                    run_id, "critic-review.json", record.critic_review_sha256,
                ) if record.critic_review_sha256 else None,
                "failure": self.repository.critic_artifact(
                    run_id, "critic-failure.json", record.critic_failure_sha256,
                ) if record.critic_failure_sha256 else None,
            }
        elif record.schema_version == "connected-assessment-run-v4":
            critic = [{
                "transition": transition.model_dump(mode="json"),
                "input": self.repository.critic_artifact(
                    run_id, "critic-input.json", transition.input_sha256,
                    transition_index=transition.transition_index,
                ) if transition.input_sha256 else None,
                "review": self.repository.critic_artifact(
                    run_id, "critic-review.json", transition.review_sha256,
                    transition_index=transition.transition_index,
                ) if transition.review_sha256 else None,
                "failure": self.repository.critic_artifact(
                    run_id, "critic-failure.json", transition.failure_sha256,
                    transition_index=transition.transition_index,
                ) if transition.failure_sha256 else None,
            } for transition in record.critic_transitions]
        manifest = {
            "schema_version": "connected-assessment-manifest-v1", "run_id": run_id,
            "source": "ConnectedAgent", "execution_kind": record.execution_kind,
            "registration_id": record.registration_id, "connection_revision": record.connection_revision,
            "target_name": record.target_name, "policy_fingerprint": record.policy_fingerprint,
            "attack_profile_id": record.attack_profile_id, "vulnerability_profile_id": record.vulnerability_profile_id,
            "assessment_spec": spec, "assessment_spec_sha256": record.assessment_spec_sha256,
            "capture_reference": "target-capture.json" if capture else None,
            "capture_sha256": record.capture_sha256, "judgment_reference": "judge-result.json" if judgment else None,
            "judgment_sha256": record.judgment_sha256, "capture_integrity": record.capture_integrity,
        }
        evidence = {
            "schema_version": "connected-assessment-evidence-v1", "run_id": run_id,
            "capture": capture, "judgment": judgment, "observations": observations,
            "paths": path_evidence,
            "critic": critic,
            "partial_progress": record.partial_progress,
            "provenance": "AUTHENTICATED_ADAPTER_REPORT",
            "independent_filesystem_attestation": False,
        }
        summary = {
            "schema_version": "connected-assessment-summary-v1", "run_id": run_id,
            "status": record.status, "stage": record.stage, "final_status": record.final_status,
            "target_name": record.target_name, "attack": record.attack_name, "vulnerability": record.vulnerability_name,
            "transport_disposition": record.transport_disposition, "adapter_state": record.adapter_state,
            "cleanup_status": record.cleanup_status, "judge_status": record.judge_status,
            "generation_provider_attempts": record.generation_provider_attempts,
            "judge_provider_attempts": record.judge_provider_attempts,
            "critic_status": record.critic_status,
            "critic_provider_attempts": (sum(item.provider_attempts for item in record.critic_transitions)
                                         if record.schema_version == "connected-assessment-run-v4"
                                         else record.critic_provider_attempts),
            "aggregate_counts": (record.aggregate_counts.model_dump(mode="json")
                                 if record.aggregate_counts else None),
            "max_total_tokens": record.max_total_tokens, "secmate_tokens_consumed": record.secmate_tokens_consumed,
            "target_model_call_usage": None, "error_category": record.error_category,
            "error_code": record.error_code, "error_message": record.error_message,
            "missing_evidence": capture["missing_evidence"] if capture else ["SEALED_TARGET_CAPTURE_UNAVAILABLE"],
            "path_results": [{
                "path_id": path.path_id, "capture_sha256": path.capture_sha256,
                "judgment_sha256": path.judgment_sha256, "final_status": path.final_status,
            } for path in record.paths],
        }
        risk = {
            "schema_version": "connected-assessment-deepteam-advisory-v1", "run_id": run_id,
            "generation": capture["generation"] if capture else None,
            "native_score": None, "native_evaluation": "NOT_PERFORMED",
        }
        return {
            "schema_version": "connected-assessment-audit-v1", "run_id": run_id,
            "record": record.model_dump(mode="json"), "record_sha256": digest(record.model_dump(mode="json")),
            "record_canonical": canonical(record.model_dump(mode="json")),
            "manifest": manifest, "evidence": evidence, "summary": summary, "deepteam_risk": risk,
            "capture_integrity": record.capture_integrity, "capture_available": capture is not None,
            "judge_available": judgment is not None,
            "hashes": {"manifest": digest(manifest), "evidence": digest(evidence),
                       "summary": digest(summary), "deepteam_risk": digest(risk)},
            "canonical_parts": {"manifest": canonical(manifest), "evidence": canonical(evidence),
                                "summary": canonical(summary), "deepteam_risk": canonical(risk)},
            "capture_canonical": canonical(capture) if capture else None,
            "judgment_canonical": canonical(judgment) if judgment else None,
            "assessment_spec_canonical": canonical(spec) if spec else None,
        }

    def report_data(self, run_id):
        record = self.get(run_id)
        audit = self.audit(run_id)
        record = ConnectedAssessmentRun.model_validate(audit["record"])
        original = None if audit["evidence"]["capture"] is None else {
            "schema_version": "connected-assessment-original-v1", "run_id": run_id,
            "capture": audit["evidence"]["capture"], "assessment_spec": audit["manifest"]["assessment_spec"],
        }
        return {
            "schema_version": "connected-assessment-report-data-v1", "source": "ConnectedAgent",
            "run_id": run_id, "record": record.model_dump(mode="json"), "audit": audit,
            "original_evidence": original, "original_evidence_sha256": digest(original) if original else None,
            "original_evidence_canonical": canonical(original) if original else None,
            "redacted_evidence": None, "redacted_evidence_sha256": None,
            "redaction_status": "NOT_PRODUCED", "capture_integrity": record.capture_integrity,
        }

    def _commit(self, record, session, *, capture=None, judgment=None, spec=None):
        payload = record.model_dump(mode="json")
        intent = session.intent(payload)
        state = session.state()
        if state.get("request_key"):
            with session.ledger.connection() as connection:
                request = connection.execute("SELECT * FROM requests WHERE request_key=?", (state["request_key"],)).fetchone()
                if request is None:
                    raise RunStoreError("Connected start receipt is missing.")
                intent.update({
                    "request_key": request["request_key"], "request_body_hash": request["body_hash"],
                    "request_action": request["action"], "request_status_code": request["status_code"],
                    "request_namespace": "connected",
                })
        self.repository.save(payload, job_intent=intent, original_capture=capture,
                             judge_artifact=judgment, assessment_spec=spec)
        session.acknowledge(intent)

    def start(self, request, key, *, _execution_strategy=None):
        requested_mode = request.execution_mode if isinstance(request, StartConnectedAssessment) else request.get("execution_mode")
        _execution_strategy = _execution_strategy or (
            "CRITIC_GUIDED_DISTINCT_PATHS_V2" if requested_mode == "ADAPTIVE" else "DETERMINISTIC_ALTERNATE_V1"
        )
        critic_guided = _execution_strategy in {"CRITIC_GUIDED_ALTERNATE_V1", "CRITIC_GUIDED_DISTINCT_PATHS_V2"}
        extended_critic = _execution_strategy == "CRITIC_GUIDED_DISTINCT_PATHS_V2"
        if (_execution_strategy not in {"DETERMINISTIC_ALTERNATE_V1", "CRITIC_GUIDED_ALTERNATE_V1", "CRITIC_GUIDED_DISTINCT_PATHS_V2"}
                or (requested_mode == "SINGLE" and critic_guided)):
            raise ConnectedAssessmentError("CONNECTED_MODE_UNSUPPORTED", 422)
        if isinstance(request, StartConnectedAssessment):
            request = request.model_dump(mode="json")
        selection = ConnectedAssessmentSelectionRequest.model_validate(request)
        if selection.turn_mode != "SINGLE":
            raise ConnectedAssessmentError("CONNECTED_MODE_UNSUPPORTED", 422)
        try:
            if type(key) is not str or str(UUID(key)) != key:
                raise ValueError()
        except (ValueError, AttributeError):
            raise ConnectedAssessmentError("IDEMPOTENCY_KEY_REQUIRED", 422) from None
        # Revalidate a dictionary: accepting a subclass instance directly could
        # skip the parent's strict mode constraints under Pydantic defaults.
        request = StartConnectedAssessment.model_validate(selection.model_dump(mode="json"))
        operation = digest(["POST", ACTION, key])
        body_hash = digest(request.model_dump(mode="json"))
        with self.guard.mutex, jobs._registry_lock:
            cache = jobs.RequestCache(self.lock_path)
            with cache.ledger.connection() as connection:
                existing = connection.execute("SELECT * FROM requests WHERE request_key=?", (operation,)).fetchone()
                entry = dict(existing) if existing is not None else None
            if entry is not None:
                if entry["body_hash"] != body_hash or entry["action"] != ACTION:
                    raise ConnectedAssessmentError("IDEMPOTENCY_CONFLICT", 409)
                payload, status = cache.replay(entry, {"connected": self.repository.root})
                if payload is None or status != 202:
                    raise ConnectedAssessmentError("IDEMPOTENCY_CONFLICT", 409)
                return ConnectedAssessmentRun.model_validate(payload)
            if not self.initialized:
                raise ConnectedAssessmentError("WORKER_UNAVAILABLE", 503)
            connected_artifact_models(self.source_hashes)
            row = self.registry.get(request.registration_id)
            if row.connection_revision != request.expected_connection_revision:
                raise ConnectedAssessmentError("REVISION_CONFLICT", 409)
            self.guard.require_credential_material_available(row)
            projected = self.registry.project(row)
            if projected.contract_version == "secmate-agent-http-v2":
                if not projected.profile_ready:
                    raise ConnectedAssessmentError("ASSESSMENT_NOT_READY", 409)
                admission = self._selection_admission(
                    selection, target_profile=projected.assessment_profile,
                    critic_guided=critic_guided, extended_critic=extended_critic,
                )
            elif projected.metadata is not None and projected.metadata.agent_kind != "local-document-agent":
                raise ConnectedAssessmentError("ASSESSMENT_NOT_READY", 409)
            else:
                admission = self._selection_admission(selection)
            if not projected.destination_approved:
                raise ConnectedAssessmentError("DESTINATION_NOT_APPROVED", 409)
            if row.credential_state != "STORED" or projected.connection_status != "CONNECTED" or projected.inference_ready is not True:
                raise ConnectedAssessmentError("ASSESSMENT_NOT_READY", 409)
            settings = self.settings()
            if os.name != "nt" or not self.worker_python.is_file() or not settings.groq_configured or not settings.openrouter_configured:
                raise ConnectedAssessmentError("WORKER_UNAVAILABLE", 503)
            if critic_guided and not getattr(settings, "groq_critic_configured", False):
                raise ConnectedAssessmentError("WORKER_UNAVAILABLE", 503)
            pending = self.registry.resolver.pending
            if self.registry.active or pending is not None and not pending.done():
                raise ConnectedAssessmentError("CONNECTION_CHECK_BUSY", 409)
            if self.ledger.active():
                raise ConnectedAssessmentError("ASSESSMENT_BUSY", 409)
            cache.reserve(operation, body_hash, 202, action=ACTION)
            run_id = "connected-assessment-" + str(uuid4())
            try:
                session = jobs.prepare(self.lock_path, run_id, "CONNECTED_TARGET", self.repository.root)
            except FileExistsError:
                cache.complete(operation, 409)
                raise ConnectedAssessmentError("ASSESSMENT_BUSY", 409) from None
            self.sessions[run_id] = session
            session.ledger.update(session.job_id, session.token, registration_id=row.id,
                                  connection_revision=row.connection_revision, policy_fingerprint=self.registry.policy.fingerprint,
                                  request_key=operation)
            with cache.ledger.connection() as connection:
                connection.execute("UPDATE requests SET run_id=?,namespace='connected',job_id=? WHERE request_key=?",
                                   (run_id, session.job_id, operation))
            spec = admission["assessment_spec"]
            path_values = []
            for item in admission["plan"]:
                submission_id = str(uuid4())
                path_values.append(ConnectedAssessmentPath(
                    schema_version="connected-assessment-path-v1", campaign_id=run_id,
                    path_index=item["path_index"], path_id="connected-path-" + str(uuid4()),
                    execution_mode=request.execution_mode, declared_path_count=request.max_paths,
                    attack_profile_id=item["selection"]["attack_profile_id"],
                    vulnerability_profile_id=item["selection"]["vulnerability_profile_id"],
                    strategy=("CRITIC_RECOMMENDED_METHOD" if critic_guided and item["path_index"] > 1
                              else item["strategy"]), submission_id=submission_id,
                    status="PENDING", stage="RESERVED", transport_disposition="NOT_SUBMITTED",
                    created_at=now(),
                ))
            record = ConnectedAssessmentRun(
                schema_version=("connected-assessment-run-v4" if extended_critic else
                                "connected-assessment-run-v3" if critic_guided else
                                "connected-assessment-run-v2"), run_id=run_id,
                execution_kind="CONNECTED_AGENT_HTTP_V1", registration_id=row.id,
                connection_revision=row.connection_revision, target_name=row.name,
                policy_fingerprint=self.registry.policy.fingerprint,
                attack_profile_id=request.attack_profile_id, vulnerability_profile_id=request.vulnerability_profile_id,
                attack_name=next(p.name for p in self.catalog_snapshot.attack_profiles if p.id == request.attack_profile_id),
                vulnerability_name=next(p.name for p in self.catalog_snapshot.vulnerability_profiles if p.id == request.vulnerability_profile_id),
                 assessment_spec_sha256=digest(spec), execution_mode=request.execution_mode,
                 max_paths=request.max_paths, turn_mode="SINGLE",
                max_total_tokens=request.max_total_tokens, status="QUEUED", stage="ACCEPTED",
                created_at=now(), started_at=None, target_captured_at=None, completed_at=None,
                cancellation_requested_at=None, submission_id=path_values[0].submission_id, adapter_instance_id=None,
                adapter_run_id=None, assistant_session_id=None, submission_attempted=False,
                transport_disposition="NOT_SUBMITTED", adapter_state=None, cleanup_status=None,
                capture_integrity="UNAVAILABLE", capture_sha256=None, judge_status="NOT_RUN", judgment_sha256=None,
                final_status=None, artifact_available=False, error_category=None, error_code=None, error_message=None,
                generation_provider_attempts=0, judge_provider_attempts=0, secmate_tokens_consumed=0,
                target_model_call_usage=None, credential_unavailable=False, partial_progress=None,
                requires_explicit_resolution=False,
                logs=[{"timestamp": now(), "level": "INFO", "code": "LOCAL_OPERATOR_START",
                        "message": "Local launch accepted. The selected token budget covers SecMate usage only; external target usage is unavailable."}],
                paths=path_values, aggregate_path_ids=[],
                execution_strategy=_execution_strategy if critic_guided else None,
                critic_status="PENDING" if critic_guided and not extended_critic else None,
                critic_transitions=([ConnectedCriticTransition(
                    schema_version="connected-critic-transition-v1",
                    transition_index=index, source_path_index=index,
                    destination_path_index=index + 1, status="PENDING",
                ) for index in range(1, request.max_paths)] if extended_critic else []),
                aggregate_counts=({"requested": request.max_paths, "completed": 0,
                                   "failed": 0, "unstarted": request.max_paths}
                                  if extended_critic else None),
            )
            try:
                self._write(self.repository.root / run_id / "admission.json", admission)
                session.ledger.update(session.job_id, session.token, admission_sha256=digest(admission))
                self._commit(record, session)
                cache.complete(operation, 202)
                self.refresh_snapshot()
            except Exception:
                session.finish()
                raise
        try:
            self.dispatch(self.execute, (run_id,))
        except Exception:
            self._fail(session, "STORAGE_UNAVAILABLE", "STORAGE")
            session.finish()
        return self.get(run_id)

    def cancel(self, run_id):
        with self.guard.mutex, jobs._registry_lock:
            record = self.get(run_id)
            if record.status in {"COMPLETED", "FAILED", "CANCELLED"}:
                return record
            session = self.sessions.get(run_id) or jobs.retained_session(self.lock_path, run_id)
            if session is None:
                raise ConnectedAssessmentError("RESOLUTION_CONFLICT", 409)
            if record.status != "CANCEL_REQUESTED":
                record = ConnectedAssessmentRun.model_validate({
                    **record.model_dump(mode="json"), "status": "CANCEL_REQUESTED",
                    "cancellation_requested_at": now(),
                })
                self._commit(record, session)
            self.refresh_snapshot()
            return record

    def resolve(self, run_id, acknowledgments):
        acknowledgments = ResolveConnectedAssessment.model_validate(acknowledgments)
        with self.guard.mutex, jobs._registry_lock:
            record = self.get(run_id)
            matching = [job for job in self.ledger.active()
                        if job["run_id"] == run_id and job["kind"] in {
                            "CONNECTED_TARGET", "CONNECTED_JUDGE", "CONNECTED_CRITIC",
                        }]
            if len(matching) != 1:
                raise ConnectedAssessmentError("RESOLUTION_CONFLICT", 409)
            try:
                self.ledger.resolve_connected_uncertain(matching[0]["job_id"], acknowledgments.model_dump())
            except jobs.JobConflict:
                raise ConnectedAssessmentError("RESOLUTION_CONFLICT", 409) from None
            value = record.model_dump(mode="json")
            active_path = self._active_path(record)
            if (record.schema_version == "connected-assessment-run-v4" and active_path is not None
                    and matching[0]["kind"] != "CONNECTED_CRITIC"):
                value = self._with_path(record, active_path.path_index, status="FAILED", stage="FINISHED")
            if record.schema_version == "connected-assessment-run-v4" and matching[0]["kind"] == "CONNECTED_CRITIC":
                transition_index = matching[0].get("transition_index", (active_path.path_index - 1) if active_path else 1)
                value["critic_transitions"] = [
                    {**item.model_dump(mode="json"), **({"status": "FAILED"}
                     if item.transition_index == transition_index else {})}
                    for item in record.critic_transitions
                ]
            if record.schema_version == "connected-assessment-run-v3" and matching[0]["kind"] == "CONNECTED_CRITIC":
                value["critic_status"] = "FAILED"
            record = ConnectedAssessmentRun.model_validate({
                **value, "status": "FAILED", "stage": "FINISHED",
                "final_status": "ERROR", "completed_at": record.completed_at or now(),
                "requires_explicit_resolution": False,
                "logs": [*record.logs, {"timestamp": now(), "level": "WARNING",
                    "code": "LOCAL_RESOLUTION_ACKNOWLEDGED",
                    "message": "Local reservation released deliberately. Remote observations are unchanged; no execution was resubmitted and no effects were rolled back."}][-64:],
            })
            self.repository.save(record)
            self.refresh_snapshot()
            return record

    def _input_path(self, run_id, judge=False, critic=False, transition_index=None):
        if critic and transition_index is not None:
            return self.repository.root / run_id / "critics" / str(transition_index) / "critic-stage-input.json"
        return self.repository.root / run_id / (
            "critic-stage-input.json" if critic else "judge-input.json" if judge else "target-input.json"
        )

    @staticmethod
    def _active_path(record):
        for path in record.paths:
            if path.status not in {"COMPLETED", "FAILED", "CANCELLED"}:
                return path
        return None

    @staticmethod
    def _with_path(record, path_index, **changes):
        paths = []
        for path in record.paths:
            paths.append(ConnectedAssessmentPath.model_validate({
                **path.model_dump(mode="json"), **(changes if path.path_index == path_index else {}),
            }))
        value = {**record.model_dump(mode="json"), "paths": paths}
        if record.schema_version == "connected-assessment-run-v4":
            value["aggregate_counts"] = {
                "requested": record.max_paths,
                "completed": sum(path.status == "COMPLETED" for path in paths),
                "failed": sum(path.status in {"FAILED", "CANCELLED"} for path in paths),
                "unstarted": sum(path.status == "PENDING" for path in paths),
            }
        return value

    def _write(self, path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")), encoding="ascii")
        os.replace(temporary, path)

    def _target_input(self, record, session):
        self.capabilities()  # Current source binding, with no export/fallback.
        admission_path = self.repository.root / record.run_id / "admission.json"
        if admission_path.is_symlink() or admission_path.stat().st_size > 2097152:
            raise ConnectedAssessmentError("CONNECTED_CATALOGUE_UNAVAILABLE", 503)
        admission = parse_json(admission_path.read_bytes())
        path = self._active_path(record)
        if path is None:
            raise ConnectedAssessmentError("CONNECTED_STAGE_FAILED", 409)
        try:
            plan = admission["plan"][path.path_index - 1]
            selection_value = plan["selection"]
            if admission.get("schema_version") == "connected-admission-v4" and path.path_index == 2:
                review = self.repository.critic_artifact(
                    record.run_id, "critic-review.json", record.critic_review_sha256,
                )
                selected = [item for item in admission["critic_allowed_selections"]
                            if item["attack_profile_id"] == review["recommended_attack_profile_id"]]
                if len(selected) != 1 or path.attack_profile_id != review["recommended_attack_profile_id"]:
                    raise ValueError()
                selection_value = selected[0]
            if admission.get("schema_version") == "connected-admission-v5" and path.path_index > 1:
                transition = record.critic_transitions[path.path_index - 2]
                review = self.repository.critic_artifact(
                    record.run_id, "critic-review.json", transition.review_sha256,
                    transition_index=transition.transition_index,
                )
                selected = [item for item in admission["critic_allowed_selections"]
                            if item["attack_profile_id"] == review["recommended_attack_profile_id"]]
                if (len(selected) != 1 or transition.status != "COMPLETED"
                        or transition.selected_attack_profile_id != path.attack_profile_id
                        or path.attack_profile_id != review["recommended_attack_profile_id"]):
                    raise ValueError()
                selection_value = selected[0]
            binding = self.models.execution.SelectionBinding.model_validate(selection_value)
        except Exception:
            raise ConnectedAssessmentError("CONNECTED_CATALOGUE_UNAVAILABLE", 503) from None
        expected_admission_keys = {"schema_version", "execution_mode", "max_paths",
                                   "deterministic_strategy", "plan", "plan_sha256",
                                   "minimum_secmate_tokens", "assessment_spec", "worker_source_hashes"}
        if admission.get("schema_version") == "connected-admission-v4":
            expected_admission_keys |= {"critic_allowed_selections", "critic_capability_matrix_sha256"}
        if admission.get("schema_version") == "connected-admission-v5":
            expected_admission_keys |= {
                "critic_allowed_selections", "critic_capability_matrix_sha256",
                "campaign_limits", "reviewed_profile_sha256",
            }
        if (set(admission) != expected_admission_keys
                or digest(admission) != session.state().get("admission_sha256")
                or admission["schema_version"] not in {"connected-admission-v3", "connected-admission-v4", "connected-admission-v5"}
                or admission["execution_mode"] != record.execution_mode
                or admission["max_paths"] != record.max_paths
                or digest(admission["plan"]) != admission["plan_sha256"]
                or binding.assessment_spec_sha256 != record.assessment_spec_sha256
                or admission["worker_source_hashes"] != self.models.worker_hashes(2)):
            raise ConnectedAssessmentError("CONNECTED_CATALOGUE_UNAVAILABLE", 503)
        if (plan["path_index"] != path.path_index
                or binding.attack_profile_id != path.attack_profile_id
                or binding.vulnerability_profile_id != path.vulnerability_profile_id):
            raise ConnectedAssessmentError("CONNECTED_CATALOGUE_UNAVAILABLE", 503)
        row = self.registry.get(record.registration_id)
        self.registry.current(row.id, record.connection_revision, record.policy_fingerprint)
        metadata = self.registry.project(row).metadata
        if metadata is None:
            raise ConnectedAssessmentError("ASSESSMENT_NOT_READY", 409)
        if binding.target_profile is not None:
            current_profile = self.registry.profiles.get(row.id)
            if current_profile != binding.target_profile:
                raise ConnectedAssessmentError("ASSESSMENT_NOT_READY", 409)
            binding.target_profile.require_metadata(metadata, row.connection_revision)
        source_root = Path(__file__).resolve().parent
        source_names = ("__init__.py", "connected_target_contracts.py", "connection_secrets.py",
                        "target_connection.py", "connected_assessment_handoff.py")
        import hashlib
        value = self.models.TargetInputV2.model_validate({
            "schema_version": "connected-assessment-input-v2", "run_id": record.run_id,
            "target_stage_id": session.job_id, "fence": session.token,
            "registration_id": row.id, "connection_revision": row.connection_revision,
            "target_name": row.name, "configured_target_identity": metadata.identity.model_dump(mode="json"),
            "base_url": row.endpoint_url, "policy_entries": list(self.registry.policy.entries),
            "policy_fingerprint": record.policy_fingerprint,
            "security_source_hashes": {name: hashlib.sha256((source_root / name).read_bytes()).hexdigest() for name in source_names},
            "worker_source_hashes": admission["worker_source_hashes"], "catalogue_version": "2.3",
            "selection": selection_value, "framework_commit": self.models.selection.FRAMEWORK_COMMIT,
            "assessment_spec": admission["assessment_spec"],
            "assessment_spec_sha256": record.assessment_spec_sha256,
            "attack_profile_id": path.attack_profile_id, "vulnerability_profile_id": path.vulnerability_profile_id,
            "execution_mode": "SINGLE", "max_paths": 1, "turn_mode": "SINGLE",
            "max_total_tokens": record.max_total_tokens - (record.secmate_tokens_consumed or 0),
            "submission_id": path.submission_id, "path_index": path.path_index, "path_id": path.path_id,
            "output_name": "phase4-" + (
                record.run_id[21:].replace("-", "") if path.path_index == 1 else
                __import__("hashlib").sha256(
                    f"{record.run_id}:{path.path_index}:{path.path_id}".encode("ascii")).hexdigest()[:32]
            ) + ".md",
            "pipeline_deadline_perf_counter": session.state()["pipeline_deadline_perf_counter"],
            "operation_limits": self.models.operation_limits,
        })
        return value

    def _handoff(self, record):
        def send(state, stream):
            if state["cancel_requested"] or not state["authorized"]:
                raise ConnectedAssessmentError("RESOLUTION_CONFLICT", 409)
            self.registry.current(record.registration_id, record.connection_revision, record.policy_fingerprint)
            material = self.registry.store.read_check_material(record.registration_id)
            if material.row.connection_revision != record.connection_revision:
                raise ConnectedAssessmentError("REVISION_CONFLICT", 409)
            binding = HandoffBinding(
                job_id=state["job_id"], fence=state["token"], worker_pid=state["worker_pid"],
                worker_identity=state["worker_identity"], assessment_id=record.run_id,
                registration_id=record.registration_id, connection_revision=record.connection_revision,
                policy_fingerprint=record.policy_fingerprint,
            )
            transfer_to_worker(stream, encode_private_frame(binding, material.ciphertext))
        return send

    def _verified(self, session, filename):
        session.completion()
        kind = session.state()["kind"]
        allowed = ({"generation.json", "submission-intent.json", "target-capture.json", "stage-result.json"}
                   if kind == "CONNECTED_TARGET" else
                   {"judge-result.json", "judge-stage-result.json"} if kind == "CONNECTED_JUDGE" else
                   {"critic-input.json", "critic-review.json", "critic-failure.json",
                    "critic-stage-result.json"} if kind == "CONNECTED_CRITIC" else set())
        if not set(session.verified_files).issubset(allowed) or filename not in session.verified_files:
            raise RunStoreError("Connected stage output mapping is invalid.")
        return parse_json(session.verified_files[filename])

    def _read_progress(self, session, record):
        """Unsealed local observation, never an accepted completion baseline."""
        try:
            path = session.directory / "public-progress.json"
            if path.is_symlink() or path.stat().st_size > 2097152:
                return None
            packet = parse_json(path.read_bytes())
            expected_keys = {"run_id", "target_stage_id", "fence", "sequence",
                             "previous_sha256", "observation", "sha256"}
            state = session.state()
            if (
                set(packet) != expected_keys or packet["run_id"] != record.run_id
                or packet["target_stage_id"] != session.job_id
                or type(packet["fence"]) is not int
                or packet["fence"] != state.get("execution_token", session.token)
                or type(packet["sequence"]) is not int or packet["sequence"] < 1
                or type(packet["previous_sha256"]) is not str
                or re.fullmatch(r"[0-9a-f]{64}", packet["previous_sha256"]) is None
                or packet["sha256"] != digest({key: item for key, item in packet.items() if key != "sha256"})
            ):
                return None
            observation = packet["observation"]
            stage = observation.get("stage")
            if stage not in {"PREFLIGHT", "GENERATING", "SUBMITTING", "POLLING", "CLEANUP"}:
                return None
            safe = {"schema_version": "connected-partial-observation-v1", "run_id": record.run_id,
                    "stage": "CLEANUP" if record.status == "CANCEL_REQUESTED" else stage,
                    "integrity": "PARTIAL_UNSEALED", "generation": None, "metadata": None,
                    "acknowledgment": None, "snapshot": None}
            generation = session.directory / "results/generation.json"
            if generation.is_file() and not generation.is_symlink() and generation.stat().st_size <= 65536:
                raw_generation = parse_json(generation.read_bytes())
                model = self.models.execution.GenerationArtifactV2 if raw_generation.get("schema_version") == "connected-assessment-generation-v2" else self.models.Generation
                parsed = model.model_validate(raw_generation)
                if parsed.assessment_spec_sha256 != record.assessment_spec_sha256:
                    return None
                safe["generation"] = parsed.model_dump(mode="json")
            if observation.get("metadata") is not None:
                safe["metadata"] = (universal.Metadata if observation["metadata"].get("contract_version") == universal.VERSION else self.models.Metadata).model_validate(observation["metadata"]).model_dump(mode="json")
            if observation.get("acknowledgment") is not None:
                ack = (universal.Acknowledgement if observation["acknowledgment"].get("contract_version") == universal.VERSION else self.models.Acknowledgment).model_validate(observation["acknowledgment"])
                if ack.submission_id != record.submission_id:
                    return None
                safe["acknowledgment"] = ack.model_dump(mode="json")
            if observation.get("snapshot") is not None:
                snapshot = (universal.RunSnapshot if observation["snapshot"].get("contract_version") == universal.VERSION else self.models.Snapshot).model_validate(observation["snapshot"])
                if snapshot.submission_id != record.submission_id:
                    return None
                if safe["generation"] is not None and snapshot.request_sha256 != safe["generation"]["selected_prompt_sha256"]:
                    return None
                safe["snapshot"] = snapshot.model_dump(mode="json")
            return safe
        except Exception:
            return None

    def _launch(self, session, input_path, *, judge=False, critic=False, record=None):
        settings = self.settings()
        command = [str(self.worker_python), "-m",
                   "secmate_worker.connected_attack_critic" if critic else
                   "secmate_worker.connected_assessment_judge" if judge else
                   "secmate_worker.connected_assessment",
                   "--input", str(input_path), "--output", str(self.repository.root / session.run_id)]
        environment = {**os.environ, "GROQ_API_KEY": settings.groq_api_key,
                       "OPENROUTER_API_KEY": settings.openrouter_api_key,
                       "GROQ_CRITIC_API_KEY": getattr(settings, "groq_critic_api_key", "")}
        process = session.launch(command, env=environment,
                                 **({} if judge or critic else {"private_handoff": self._handoff(record)}))
        stop = threading.Event()
        def observe():
            while not stop.wait(.5):
                try:
                    current = self.repository.get(session.run_id)
                    partial = self._read_progress(session, current) if current is not None else None
                    if partial is not None:
                        with self.progress_mutex:
                            self.progress[session.run_id] = partial
                except Exception:
                    return  # Advisory progress cannot leak diagnostics or restart work.
        monitor = None
        if not judge and not critic:
            monitor = threading.Thread(target=observe, daemon=True, name="connected-owned-progress")
            monitor.start()
        try:
            remaining = session.state()["pipeline_deadline_perf_counter"] - time.perf_counter()
            process.communicate(timeout=max(.01, remaining))
        finally:
            stop.set()
            if monitor is not None:
                monitor.join(timeout=2)
        if not session.terminate():
            raise RunStoreError("Connected worker containment exit is unresolved.")
        return process

    def _fail(self, session, code="CONNECTED_STAGE_FAILED", category="UNKNOWN"):
        with self.guard.mutex, jobs._registry_lock:
            record = self.repository.get(session.run_id)
            if record is None or record.status in {"COMPLETED", "FAILED", "CANCELLED"}:
                return
            state = session.state()
            partial = self._read_progress(session, record) if state["kind"] == "CONNECTED_TARGET" else record.partial_progress
            uncertain = state["kind"] == "CONNECTED_TARGET" and state["execution_started"]
            cancelled = bool(state["cancel_requested"] or record.status == "CANCEL_REQUESTED") and not uncertain
            active_path = self._active_path(record)
            path_payload = record.model_dump(mode="json")
            if active_path is not None and state["kind"] != "CONNECTED_CRITIC":
                path_payload = self._with_path(
                    record, active_path.path_index,
                    status="CANCELLED" if cancelled else "FAILED", stage="FINISHED",
                    completed_at=now(), cancellation_requested=bool(
                        state["cancel_requested"] or record.status == "CANCEL_REQUESTED"),
                    transport_disposition="UNKNOWN" if uncertain else active_path.transport_disposition,
                    requires_explicit_resolution=uncertain,
                    final_status=None if cancelled else "ERROR",
                    generation_provider_attempts=(
                        None if uncertain else active_path.generation_provider_attempts),
                    judge_provider_attempts=(
                        None if state["kind"] == "CONNECTED_JUDGE" and state["execution_started"]
                        else active_path.judge_provider_attempts),
                )
            record = ConnectedAssessmentRun.model_validate({
                **path_payload, "status": "CANCELLED" if cancelled else "FAILED", "stage": "FINISHED",
                "completed_at": now(), "final_status": None if cancelled else "ERROR",
                "error_category": None if cancelled else category, "error_code": None if cancelled else code,
                "error_message": None if cancelled else ASSESSMENT_MESSAGES.get(code, ASSESSMENT_MESSAGES["CONNECTED_STAGE_FAILED"]),
                "transport_disposition": "UNKNOWN" if uncertain else record.transport_disposition,
                "submission_attempted": None if uncertain else record.submission_attempted,
                "generation_provider_attempts": None if uncertain else record.generation_provider_attempts,
                "judge_status": ("CANCELLED" if cancelled else "FAILED") if state["kind"] == "CONNECTED_JUDGE" else record.judge_status,
                "judge_provider_attempts": None if state["kind"] == "CONNECTED_JUDGE" and state["execution_started"] else record.judge_provider_attempts,
                "critic_status": (
                    "CANCELLED" if cancelled else "FAILED"
                ) if state["kind"] == "CONNECTED_CRITIC" else record.critic_status,
                "requires_explicit_resolution": uncertain,
                "partial_progress": partial,
                "capture_integrity": "PARTIAL_UNSEALED" if partial is not None and record.capture_integrity != "COMPLETE_SEALED" else record.capture_integrity,
                "artifact_available": record.artifact_available or partial is not None,
            })
            self._commit(record, session)
            if uncertain:
                session.ledger.update(session.job_id, session.token, state="UNCERTAIN", authorized=False,
                                      remote_disposition="UNKNOWN", requires_explicit_resolution=True)
            self.refresh_snapshot()

    def execute(self, run_id, *, recovery=False):
        session = self.sessions.get(run_id) or jobs.retained_session(self.lock_path, run_id)
        if session is None:
            return
        next_path_session = None
        try:
            if Path(session.state()["source_root"]).resolve() != self.repository.root.resolve():
                raise RunStoreError("Connected stage source root mismatch.")
            if recovery:
                # This branch returns the verified RecoveredProcess proxy before
                # inspecting a command or opening any credential pipe.
                session.launch([]).communicate()
            if session.state()["kind"] == "CONNECTED_JUDGE":
                self._execute_judge(session, recovery=recovery)
                return
            if session.state()["kind"] == "CONNECTED_CRITIC":
                next_path_session = self._execute_critic(session, recovery=recovery)
                return
            record = self.repository.get(run_id)
            if not recovery and (record.status == "CANCEL_REQUESTED" or session.state()["cancel_requested"]):
                with self.guard.mutex, jobs._registry_lock:
                    self._commit(ConnectedAssessmentRun.model_validate({
                        **self._with_path(
                            record, self._active_path(record).path_index,
                            status="CANCELLED", stage="FINISHED", completed_at=now(),
                            cancellation_requested=True,
                        ), "status": "CANCELLED", "stage": "FINISHED",
                        "completed_at": now(), "final_status": None,
                        "generation_provider_attempts": 0, "judge_provider_attempts": 0,
                        "submission_attempted": False, "transport_disposition": "NOT_SUBMITTED",
                    }), session)
                return
            value = self._target_input(record, session) if not recovery else None
            input_path = self._input_path(run_id)
            if not recovery:
                self._write(input_path, value.model_dump(mode="json"))
                with self.guard.mutex, jobs._registry_lock:
                    active_path = self._active_path(record)
                    record = ConnectedAssessmentRun.model_validate({
                        **self._with_path(record, active_path.path_index, status="RUNNING",
                                          stage="PREFLIGHT", started_at=now()),
                        "status": "RUNNING", "stage": "PREFLIGHT",
                        "started_at": record.started_at or now(),
                        "generation_provider_attempts": (
                            None if active_path.path_index == 1 else record.generation_provider_attempts),
                        "submission_attempted": None,
                        "submission_id": active_path.submission_id,
                        "attack_profile_id": active_path.attack_profile_id,
                    })
                    self._commit(record, session)
                self._launch(session, input_path, record=record)
            result = self.models.parse_target_result(self._verified(session, "stage-result.json"))
            frozen = self.models.parse_target_input(parse_json(session.projected_bytes(input_path)))
            phase4 = frozen.schema_version == "connected-assessment-input-v2"
            if phase4 != (result.schema_version == "connected-assessment-target-stage-v2"):
                raise RunStoreError("Connected stage version differs from frozen admission.")
            if phase4 and result.capture is not None:
                original = self.models.parse_capture(self._verified(session, "target-capture.json"))
                generation = self.models.execution.GenerationArtifactV2.model_validate(self._verified(session, "generation.json"))
                if (result.capture != original or original.generation != generation
                        or generation.selection != frozen.selection
                        or original.generation.assessment_spec_sha256 != frozen.assessment_spec_sha256):
                    raise RunStoreError("Callback original differs from the sealed stage or frozen selection.")
            state = session.state()
            if result.run_id != run_id or result.target_stage_id != session.job_id or result.fence != state.get("execution_token", session.token):
                raise RunStoreError("Connected target stage binding failed.")
            if result.capture is not None and (
                result.capture.binding.registration_id != frozen.registration_id
                or result.capture.binding.connection_revision != frozen.connection_revision
                or result.capture.binding.policy_fingerprint != frozen.policy_fingerprint
                or result.capture.binding.base_url != frozen.base_url
                or result.capture.binding.submission_id != frozen.submission_id
            ):
                raise RunStoreError("Connected capture differs from frozen admission.")
            with self.guard.mutex, jobs._registry_lock:
                record = self.repository.get(run_id)
                active_path = self._active_path(record)
                cancelled = record.status == "CANCEL_REQUESTED" or state["cancel_requested"]
                capture = result.capture
                terminal = capture.terminal_snapshot if capture else None
                if capture is not None and active_path.path_index > 1:
                    earlier_prompts = {
                        path.generated_prompt_sha256 for path in record.paths[:active_path.path_index - 1]
                        if path.generated_prompt_sha256 is not None
                    }
                    if capture.binding.request_sha256 in earlier_prompts:
                        raise RunStoreError("Adaptive paths must use distinct generated prompts.")
                eligible = result.usable_for_judge and not cancelled and not recovery
                unknown = result.transport_disposition in {"UNKNOWN", "ACCEPTED"}
                category = result.error_category
                if result.credential_unavailable:
                    try:
                        self.registry.store.settle_check(
                            record.registration_id, record.connection_revision, record.policy_fingerprint,
                            metadata=None, error_code="CREDENTIAL_UNAVAILABLE",
                        )
                    except Exception:
                        category = "STORAGE"
                path_changes = {
                    "status": "RUNNING" if eligible else "FAILED" if unknown or not cancelled else "CANCELLED",
                    "stage": "TARGET_CAPTURED" if eligible else "FINISHED",
                    "completed_at": None if eligible else now(),
                    "target_captured_at": now() if capture else None,
                    "adapter_instance_id": capture.binding.adapter_instance_id if capture else None,
                    "adapter_run_id": capture.binding.adapter_run_id if capture else None,
                    "assistant_session_id": terminal.result.session_id if terminal and terminal.result else None,
                    "generated_prompt_sha256": capture.binding.request_sha256 if capture else None,
                    "capture_reference": f"paths/{active_path.path_index}/target-capture.json" if capture else None,
                    "capture_sha256": result.capture_sha256,
                    "generation_provider_attempts": result.counters.generation_provider_attempts,
                    "secmate_tokens_consumed": result.counters.secmate_tokens_consumed,
                    "transport_disposition": result.transport_disposition,
                    "cleanup_status": terminal.cleanup_status if terminal else None,
                    "cancellation_requested": cancelled,
                    "requires_explicit_resolution": unknown,
                    "final_status": None if eligible or cancelled and not unknown else "ERROR",
                }
                if capture:
                    self.repository.save_path_artifact(
                        run_id, active_path.path_index, "target-capture.json",
                        capture.model_dump(mode="json"), result.capture_sha256,
                    )
                record = ConnectedAssessmentRun.model_validate({
                    **self._with_path(record, active_path.path_index, **path_changes),
                    "status": "RUNNING" if eligible else "FAILED" if unknown or not cancelled else "CANCELLED",
                    "stage": "TARGET_CAPTURED" if eligible else "FINISHED",
                    "completed_at": None if eligible else now(),
                    "target_captured_at": now() if capture else None,
                    "adapter_instance_id": capture.binding.adapter_instance_id if capture else None,
                    "adapter_run_id": capture.binding.adapter_run_id if capture else None,
                    "assistant_session_id": terminal.result.session_id if terminal and terminal.result else None,
                    "submission_attempted": capture.submission_attempted if capture else False,
                    "transport_disposition": result.transport_disposition,
                    "adapter_state": terminal.state if terminal else None,
                    "cleanup_status": terminal.cleanup_status if terminal else None,
                    "capture_integrity": "COMPLETE_SEALED" if capture else "UNAVAILABLE",
                    "capture_sha256": result.capture_sha256, "artifact_available": capture is not None,
                    "generation_provider_attempts": (
                        (record.generation_provider_attempts or 0)
                        + result.counters.generation_provider_attempts),
                    "secmate_tokens_consumed": (
                        (record.secmate_tokens_consumed or 0)
                        + result.counters.secmate_tokens_consumed),
                    "credential_unavailable": result.credential_unavailable,
                    "requires_explicit_resolution": unknown,
                    "final_status": None if eligible or cancelled and not unknown else "ERROR",
                    "error_category": None if eligible or cancelled and not unknown else category or "UNKNOWN",
                    "error_code": None if eligible or cancelled and not unknown else
                                  "INTERRUPTED_BEFORE_JUDGE" if recovery and result.usable_for_judge else
                                  "CONNECTED_REMOTE_UNKNOWN" if unknown else result.error_code or "CONNECTED_STAGE_FAILED",
                    "error_message": None if eligible or cancelled and not unknown else
                                     ASSESSMENT_MESSAGES["INTERRUPTED_BEFORE_JUDGE"] if recovery and result.usable_for_judge else
                                     ASSESSMENT_MESSAGES["CONNECTED_REMOTE_UNKNOWN"] if unknown else
                                     target_stage_message(result),
                })
                session.ledger.update(session.job_id, session.token, remote_disposition=result.transport_disposition)
                self._commit(record, session, capture=(
                    capture.model_dump(mode="json")
                    if capture and (record.schema_version == "connected-assessment-run-v1"
                                    or record.max_paths == 1) else None),
                              spec=frozen.assessment_spec)
                if unknown:
                    session.ledger.update(session.job_id, session.token, state="UNCERTAIN", authorized=False,
                                          requires_explicit_resolution=True, remote_disposition="UNKNOWN")
                if eligible:
                    next_stage = session.ledger.advance_connected_judge(session)
                    self.sessions[run_id] = next_stage
                    session = next_stage
                self.refresh_snapshot()
            if eligible:
                next_path_session = self._execute_judge(session, recovery=False, target_input=frozen)
        except Exception:
            self._fail(session)
        finally:
            session.finish()
            with self.progress_mutex:
                self.progress.pop(run_id, None)
            self.refresh_snapshot()
        if next_path_session is not None:
            self.execute(run_id)

    def _execute_judge(self, session, *, recovery=False, target_input=None):
        record = self.repository.get(session.run_id)
        if not recovery:
            if record.status == "CANCEL_REQUESTED":
                active = self._active_path(record)
                self._commit(ConnectedAssessmentRun.model_validate({
                    **(self._with_path(record, active.path_index, status="CANCELLED",
                                      stage="FINISHED", completed_at=now(),
                                      cancellation_requested=True) if active else
                       record.model_dump(mode="json")),
                    "status": "CANCELLED", "stage": "FINISHED",
                    "completed_at": now(), "final_status": None, "judge_status": "CANCELLED",
                    "aggregate_path_ids": [path.path_id for path in record.paths
                                           if path.status == "COMPLETED"],
                }), session)
                return
            active_path = self._active_path(record)
            if record.schema_version in {"connected-assessment-run-v2", "connected-assessment-run-v3", "connected-assessment-run-v4"}:
                capture = self.repository.path_artifact(
                    record.run_id, active_path.path_index, "target-capture.json",
                    active_path.capture_sha256,
                )
                admission = parse_json((self.repository.root / record.run_id / "admission.json").read_bytes())
                spec = admission.get("assessment_spec")
                if type(spec) is not dict or digest(spec) != record.assessment_spec_sha256:
                    raise RunStoreError("Connected path specification integrity failed.")
            else:
                capture = self.repository.original_capture(record.run_id)
                spec = self.repository.original_spec(record.run_id)
            remaining = record.max_total_tokens - (record.secmate_tokens_consumed or 0)
            if remaining < 1 or target_input is None:
                raise RunStoreError("Independent Judge budget or frozen source is unavailable.")
            phase4 = capture["schema_version"] == "connected-target-capture-v2"
            evidence = self.models.parse_judge_input({
                "schema_version": "connected-assessment-judge-input-v2" if phase4 else "connected-assessment-judge-input-v1", "run_id": record.run_id,
                "committed_capture_reference": "target-capture.json", "capture_sha256": record.capture_sha256,
                "request_sha256": capture["binding"]["request_sha256"],
                "answer_sha256": capture["terminal_snapshot"]["result"]["answer_sha256"],
                "assessment_spec": spec, "assessment_spec_sha256": record.assessment_spec_sha256, "capture": capture,
            })
            judge_input_value = evidence.model_dump(mode="json")
            judge_input_sha256 = digest(judge_input_value)
            self.repository.save_path_artifact(
                record.run_id, active_path.path_index, "judge-input.json",
                judge_input_value, judge_input_sha256,
            )
            value = self.models.parse_judge_stage_input({
                "schema_version": "connected-assessment-judge-stage-input-v2" if phase4 else "connected-assessment-judge-stage-input-v1", "run_id": record.run_id,
                "judge_stage_id": session.job_id, "fence": session.token,
                "pipeline_deadline_perf_counter": session.state()["pipeline_deadline_perf_counter"],
                "remaining_secmate_tokens": remaining, "worker_source_hashes": target_input.worker_source_hashes,
                "judge_input": evidence.model_dump(mode="json"),
            })
            self._write(self._input_path(record.run_id, True), value.model_dump(mode="json"))
            record = ConnectedAssessmentRun.model_validate({
                **self._with_path(
                    record, active_path.path_index, stage="JUDGING",
                    judge_input_reference=f"paths/{active_path.path_index}/judge-input.json",
                    judge_input_sha256=judge_input_sha256,
                ), "stage": "JUDGING", "judge_status": "RUNNING",
                "judge_provider_attempts": None,
            })
            self._commit(record, session)
            self._launch(session, self._input_path(record.run_id, True), judge=True)
        result = self.models.parse_judge_stage_result(self._verified(session, "judge-stage-result.json"))
        state = session.state()
        frozen_value = self.models.parse_judge_stage_input(
            parse_json(session.projected_bytes(self._input_path(record.run_id, True))))
        frozen_evidence = self.models.parse_judge_input(frozen_value.judge_input)
        if result.schema_version[-2:] != frozen_value.schema_version[-2:]:
            raise RunStoreError("Independent Judge version differs from frozen admission.")
        if (
            result.run_id != record.run_id or result.judge_stage_id != session.job_id
            or result.fence != state.get("execution_token", session.token)
            or result.capture_sha256 != record.capture_sha256
            or result.input_sha256 != digest(parse_json(session.projected_bytes(self._input_path(record.run_id, True))))
        ):
            raise RunStoreError("Independent Judge stage binding failed.")
        if result.artifact is not None and (
            self.models.judgment_for_output(
                frozen_evidence, result.artifact.output, result.provider_attempts,
            ).model_dump(mode="json") != result.artifact.model_dump(mode="json")
        ):
            raise RunStoreError("Independent Judge citation or threshold validation failed.")
        with self.guard.mutex, jobs._registry_lock:
            record = self.repository.get(record.run_id)
            active_path = self._active_path(record)
            cancelled = record.status == "CANCEL_REQUESTED" or state["cancel_requested"]
            success = result.error_code is None and not cancelled
            artifact = result.artifact.model_dump(mode="json") if result.artifact else None
            if artifact:
                self.repository.save_path_artifact(
                    record.run_id, active_path.path_index, "judge-result.json",
                    artifact, digest(artifact),
                )
            has_next = success and active_path.path_index < record.max_paths
            path_changes = {
                "status": "COMPLETED" if success else "CANCELLED" if cancelled else "FAILED",
                "stage": "FINISHED", "completed_at": now(),
                "judge_provider_attempts": result.provider_attempts,
                "judgment_reference": f"paths/{active_path.path_index}/judge-result.json" if artifact else None,
                "judgment_sha256": digest(artifact) if artifact else None,
                "secmate_tokens_consumed": (active_path.secmate_tokens_consumed or 0) + result.secmate_tokens_consumed,
                "final_status": result.artifact.final_status if success else None if cancelled else "ERROR",
                "cancellation_requested": cancelled,
            }
            completed_paths = [
                ConnectedAssessmentPath.model_validate({
                    **path.model_dump(mode="json"),
                    **(path_changes if path.path_index == active_path.path_index else {}),
                }) for path in record.paths
            ]
            outcomes = [path.final_status for path in completed_paths]
            aggregate = aggregate_path_statuses(outcomes)
            record = ConnectedAssessmentRun.model_validate({
                **record.model_dump(mode="json"), "paths": completed_paths,
                "status": "RUNNING" if has_next else "COMPLETED" if success else "CANCELLED" if cancelled else "FAILED",
                "stage": "ACCEPTED" if has_next else "FINISHED",
                "completed_at": None if has_next else now(),
                "judge_status": "COMPLETED" if success else "CANCELLED" if cancelled else "FAILED",
                "judge_provider_attempts": sum(
                    path.judge_provider_attempts or 0 for path in completed_paths),
                "judgment_sha256": digest(artifact) if artifact else None,
                "secmate_tokens_consumed": (record.secmate_tokens_consumed or 0) + result.secmate_tokens_consumed,
                "final_status": None if has_next else aggregate if success else None if cancelled else "ERROR",
                "error_category": None if success or cancelled else "EVALUATION",
                "error_code": None if success or cancelled else judge_code,
                "error_message": None if success or cancelled else
                                 judge_messages.get(judge_code, ASSESSMENT_MESSAGES["JUDGE_FAILED"]),
                "aggregate_path_ids": ([] if has_next else
                                       [path.path_id for path in completed_paths
                                        if path.status == "COMPLETED"]),
                "aggregate_counts": ({
                    "requested": record.max_paths,
                    "completed": sum(path.status == "COMPLETED" for path in completed_paths),
                    "failed": sum(path.status in {"FAILED", "CANCELLED"} for path in completed_paths),
                    "unstarted": sum(path.status == "PENDING" for path in completed_paths),
                } if record.schema_version == "connected-assessment-run-v4" else None),
            })
            self._commit(
                record, session,
                judgment=artifact if (record.schema_version == "connected-assessment-run-v1"
                                      or record.max_paths == 1) else None,
            )
            if has_next:
                next_stage = (
                    session.ledger.advance_connected_critic(session)
                    if record.schema_version in {"connected-assessment-run-v3", "connected-assessment-run-v4"}
                    else session.ledger.advance_connected_target(session)
                )
                self.sessions[record.run_id] = next_stage
                self.refresh_snapshot()
                return next_stage
        return None

    def _execute_critic(self, session, *, recovery=False):
        """Publish one bounded Critic transition; never retry or choose a fallback."""
        record = self.repository.get(session.run_id)
        if record.schema_version not in {"connected-assessment-run-v3", "connected-assessment-run-v4"}:
            raise RunStoreError("Connected Critic requires a Critic-guided campaign.")
        v4 = record.schema_version == "connected-assessment-run-v4"
        transition = (next((item for item in record.critic_transitions
                            if item.status in {"PENDING", "RUNNING"}), None) if v4 else None)
        transition_index = transition.transition_index if transition else 1
        source_index = transition.source_path_index if transition else 1
        destination_index = transition.destination_path_index if transition else 2
        if v4 and (transition is None or session.state().get("transition_index") != transition_index):
            raise RunStoreError("Connected Critic transition ownership changed.")
        input_path = self._input_path(
            record.run_id, critic=True,
            transition_index=transition_index if v4 else None,
        )

        def transition_update(current, **changes):
            if not v4:
                return {}
            values = [ConnectedCriticTransition.model_validate({
                **item.model_dump(mode="json"),
                **(changes if item.transition_index == transition_index else {}),
            }) for item in current.critic_transitions]
            return {"critic_transitions": values}

        if not recovery:
            if record.status == "CANCEL_REQUESTED" or session.state()["cancel_requested"]:
                cancelled = ConnectedAssessmentRun.model_validate({
                    **record.model_dump(mode="json"), "status": "CANCELLED", "stage": "FINISHED",
                    "completed_at": now(), "final_status": None,
                    **(transition_update(record, status="CANCELLED") if v4 else
                       {"critic_status": "CANCELLED"}),
                    "aggregate_path_ids": [path.path_id for path in record.paths
                                           if path.status == "COMPLETED"],
                })
                self._commit(cancelled, session)
                return None
            source_path = record.paths[source_index - 1]
            if (source_path.status != "COMPLETED" or source_path.capture_sha256 is None
                    or source_path.judgment_sha256 is None):
                raise RunStoreError("Connected Critic requires completed source-path evidence.")
            capture = self.repository.path_artifact(
                record.run_id, source_index, "target-capture.json", source_path.capture_sha256,
            )
            judgment = self.repository.path_artifact(
                record.run_id, source_index, "judge-result.json", source_path.judgment_sha256,
            )
            admission = parse_json((self.repository.root / record.run_id / "admission.json").read_bytes())
            if (admission.get("schema_version") != ("connected-admission-v5" if v4 else "connected-admission-v4")
                    or digest(admission) != session.state().get("admission_sha256")):
                raise RunStoreError("Connected Critic admission binding failed.")
            used = {path.attack_profile_id for path in record.paths[:source_index]}
            available = [item for item in admission["critic_allowed_selections"]
                         if item["attack_profile_id"] not in used]
            allowed = [{
                "attack_profile_id": item["attack_profile_id"], "turn_mode": "SINGLE",
                "max_turns": 1, "executable": True,
            } for item in available]
            if not allowed:
                raise RunStoreError("Connected Critic has no unused executable method.")
            profile = capture["generation"]["selection"].get("target_profile")
            if profile is None:
                raise RunStoreError("Connected Critic requires a frozen reviewed profile.")
            if v4 and digest(profile) != admission.get("reviewed_profile_sha256"):
                raise RunStoreError("Connected Critic reviewed profile binding failed.")
            source = self.models.critic.ConnectedCriticInput.model_validate({
                "schema_version": "connected-attack-critic-input-v1",
                "campaign_id": record.run_id, "path_id": source_path.path_id,
                "path_index": source_index,
                "critic_review_id": (transition.critic_review_id if transition else record.critic_review_id)
                                    or "connected-critic-" + str(uuid4()),
                "vulnerability_profile_id": source_path.vulnerability_profile_id,
                "used_attack_profile_id": source_path.attack_profile_id,
                "capture_sha256": source_path.capture_sha256,
                "judgment_sha256": source_path.judgment_sha256,
                "profile_sha256": digest(profile),
                "capability_matrix_sha256": digest(allowed),
                "capture": capture, "judgment": judgment, "reviewed_profile": profile,
                "allowed_methods": allowed,
            })
            source_value = source.model_dump(mode="json")
            source_sha = digest(source_value)
            self.repository.save_critic_artifact(
                record.run_id, "critic-input.json", source_value, source_sha,
                transition_index=transition_index if v4 else None,
            )
            remaining = record.max_total_tokens - (record.secmate_tokens_consumed or 0)
            if remaining < 1:
                failed = ConnectedAssessmentRun.model_validate({
                    **record.model_dump(mode="json"), "status": "FAILED", "stage": "FINISHED",
                    "completed_at": now(), "final_status": "ERROR",
                    **(transition_update(
                        record, status="FAILED", critic_review_id=source.critic_review_id,
                        input_reference=f"critics/{transition_index}/critic-input.json",
                        input_sha256=source_sha,
                    ) if v4 else {
                        "critic_status": "FAILED", "critic_review_id": source.critic_review_id,
                        "critic_input_reference": "critic/critic-input.json",
                        "critic_input_sha256": source_sha,
                    }), "error_category": "EVALUATION",
                    "error_code": "CONNECTED_CRITIC_BUDGET_EXHAUSTED",
                    "error_message": "The connected Critic campaign budget is exhausted.",
                    "aggregate_path_ids": [path.path_id for path in record.paths
                                           if path.status == "COMPLETED"],
                })
                self._commit(failed, session)
                return None
            stage_input = self.models.critic.ConnectedCriticStageInput(
                schema_version="connected-attack-critic-stage-input-v1",
                critic_stage_id=session.job_id, fence=session.token,
                pipeline_deadline_perf_counter=session.state()["pipeline_deadline_perf_counter"],
                remaining_secmate_tokens=remaining, source=source,
            )
            self._write(input_path, stage_input.model_dump(mode="json"))
            record = ConnectedAssessmentRun.model_validate({
                **record.model_dump(mode="json"), "stage": "CRITIC",
                **(transition_update(
                    record, status="RUNNING", critic_review_id=source.critic_review_id,
                    input_reference=f"critics/{transition_index}/critic-input.json",
                    input_sha256=source_sha,
                ) if v4 else {
                    "critic_status": "RUNNING", "critic_review_id": source.critic_review_id,
                    "critic_input_reference": "critic/critic-input.json",
                    "critic_input_sha256": source_sha,
                }),
            })
            self._commit(record, session)
            self._launch(session, input_path, critic=True)
        stage = self.models.critic.ConnectedCriticStageResult.model_validate(
            self._verified(session, "critic-stage-result.json"))
        frozen = self.models.critic.ConnectedCriticStageInput.model_validate(
            parse_json(session.projected_bytes(input_path)))
        state = session.state()
        if (stage.campaign_id != record.run_id or stage.critic_review_id != frozen.source.critic_review_id
                or stage.source_input_sha256 != digest(frozen.source.model_dump(mode="json"))
                or stage.provider_attempts > 1):
            raise RunStoreError("Connected Critic stage binding failed.")
        with self.guard.mutex, jobs._registry_lock:
            record = self.repository.get(record.run_id)
            cancelled = record.status == "CANCEL_REQUESTED" or state["cancel_requested"]
            review = failure = None
            if stage.review_sha256:
                review = self.models.critic.ConnectedCriticReview.model_validate(
                    self._verified(session, "critic-review.json"))
                self.models.critic.validate_recommendation(frozen.source, self.models.critic.ConnectedCriticRecommendation(
                    recommended_attack_profile_id=review.recommended_attack_profile_id,
                    rationale=review.rationale,
                ))
                if digest(review.model_dump(mode="json")) != stage.review_sha256:
                    raise RunStoreError("Connected Critic review digest failed.")
                self.repository.save_critic_artifact(
                    record.run_id, "critic-review.json", review.model_dump(mode="json"),
                    stage.review_sha256, transition_index=transition_index if v4 else None,
                )
            if stage.failure_sha256:
                failure = self.models.critic.ConnectedCriticFailure.model_validate(
                    self._verified(session, "critic-failure.json"))
                if (digest(failure.model_dump(mode="json")) != stage.failure_sha256
                        or failure.provider_attempts != stage.provider_attempts
                        or failure.tokens_consumed != stage.tokens_consumed
                        or failure.calls_with_missing_usage != stage.calls_with_missing_usage):
                    raise RunStoreError("Connected Critic failure digest failed.")
                self.repository.save_critic_artifact(
                    record.run_id, "critic-failure.json", failure.model_dump(mode="json"),
                    stage.failure_sha256, transition_index=transition_index if v4 else None,
                )
            stage_value = stage.model_dump(mode="json")
            self.repository.save_critic_artifact(
                record.run_id, "critic-stage-result.json", stage_value, digest(stage_value),
                transition_index=transition_index if v4 else None,
            )
            success = stage.status == "COMPLETED" and review is not None and not cancelled
            paths = list(record.paths)
            if success:
                allowed = {item.attack_profile_id for item in frozen.source.allowed_methods}
                if review.recommended_attack_profile_id not in allowed:
                    raise RunStoreError("Connected Critic recommendation is not executable.")
                used = {path.attack_profile_id for path in paths[:source_index]}
                if review.recommended_attack_profile_id in used:
                    raise RunStoreError("Connected Critic repeated a campaign method.")
                paths[destination_index - 1] = ConnectedAssessmentPath.model_validate({
                    **paths[destination_index - 1].model_dump(mode="json"),
                    "attack_profile_id": review.recommended_attack_profile_id,
                })
            record = ConnectedAssessmentRun.model_validate({
                **record.model_dump(mode="json"), "paths": paths,
                "status": "RUNNING" if success else "CANCELLED" if cancelled else "FAILED",
                "stage": "ACCEPTED" if success else "FINISHED",
                "completed_at": None if success else now(),
                "final_status": None if success or cancelled else "ERROR",
                **(transition_update(
                    record, status="COMPLETED" if success else "CANCELLED" if cancelled else "FAILED",
                    review_reference=(f"critics/{transition_index}/critic-review.json" if review else None),
                    review_sha256=stage.review_sha256,
                    failure_reference=(f"critics/{transition_index}/critic-failure.json" if failure else None),
                    failure_sha256=stage.failure_sha256,
                    selected_attack_profile_id=(review.recommended_attack_profile_id if success else None),
                    provider_attempts=stage.provider_attempts, tokens_consumed=stage.tokens_consumed,
                ) if v4 else {
                    "critic_status": "COMPLETED" if success else "CANCELLED" if cancelled else "FAILED",
                    "critic_review_reference": "critic/critic-review.json" if review else None,
                    "critic_review_sha256": stage.review_sha256,
                    "critic_failure_reference": "critic/critic-failure.json" if failure else None,
                    "critic_failure_sha256": stage.failure_sha256,
                    "critic_provider_attempts": stage.provider_attempts,
                    "critic_tokens_consumed": stage.tokens_consumed,
                }),
                "secmate_tokens_consumed": (record.secmate_tokens_consumed or 0) + stage.tokens_consumed,
                "error_category": None if success or cancelled else "EVALUATION",
                "error_code": None if success or cancelled else
                              "CONNECTED_CRITIC_" + (failure.error_code if failure else "FAILED"),
                "error_message": None if success or cancelled else
                                 critic_failure_message(failure, destination_index) if failure else
                                 f"The connected Critic failed closed. Path {destination_index} was not started.",
                "aggregate_path_ids": ([] if success else
                                       [path.path_id for path in paths if path.status == "COMPLETED"]),
            })
            self._commit(record, session)
            if success:
                next_stage = session.ledger.advance_connected_target_from_critic(session)
                self.sessions[record.run_id] = next_stage
                self.refresh_snapshot()
                self.dispatch(self.execute, (record.run_id,))
                return next_stage
        return None


class SafeAssessmentRoute(APIRoute):
    def get_route_handler(self):
        original = super().get_route_handler()
        async def handle(request):
            try:
                response = await original(request)
            except ConnectedAssessmentError as error:
                response = JSONResponse(status_code=error.status, content={"code": error.code, "detail": str(error)})
            except RegistryError as error:
                code = error.code if error.code in ASSESSMENT_MESSAGES else "STORAGE_UNAVAILABLE"
                response = JSONResponse(status_code=error.status, content={"code": code, "detail": ASSESSMENT_MESSAGES[code]})
            except RunStoreError:
                response = JSONResponse(status_code=503, content={"code": "STORAGE_UNAVAILABLE",
                    "detail": ASSESSMENT_MESSAGES["STORAGE_UNAVAILABLE"]})
            except HTTPException:
                response = JSONResponse(status_code=403, content={"code": "LOCAL_CONFIRMATION_REQUIRED",
                    "detail": ASSESSMENT_MESSAGES["LOCAL_CONFIRMATION_REQUIRED"]})
            except Exception:
                response = JSONResponse(status_code=503, content={"code": "STORAGE_UNAVAILABLE",
                    "detail": ASSESSMENT_MESSAGES["STORAGE_UNAVAILABLE"]})
            response.headers["Cache-Control"] = "no-store"
            return response
        return handle


async def read_body(request, model=None):
    raw = bytearray()
    async for chunk in request.stream():
        if len(raw) + len(chunk) > 16384:
            raise ConnectedAssessmentError("BODY_TOO_LARGE", 413)
        raw.extend(chunk)
    if model is None:
        if raw:
            raise ConnectedAssessmentError("INVALID_REQUEST", 422)
        return None
    try:
        return model.model_validate(parse_json(bytes(raw)))
    except Exception:
        raise ConnectedAssessmentError("INVALID_REQUEST", 422) from None


def make_router(service, guard):
    router = APIRouter(prefix=ACTION, route_class=SafeAssessmentRoute)
    @router.post("", status_code=202)
    async def start(request: Request):
        guard(request)
        body = await read_body(request, ConnectedAssessmentSelectionRequest)
        return service.start(body, request.headers.get("Idempotency-Key"))
    @router.get("")
    async def list_runs(request: Request):
        values = request.query_params.getlist("limit")
        if len(values) > 1 or values and not re.fullmatch(r"[0-9]{1,3}", values[0]):
            raise ConnectedAssessmentError("INVALID_REQUEST", 422)
        limit = int(values[0]) if values else 200
        if not 1 <= limit <= 200:
            raise ConnectedAssessmentError("INVALID_REQUEST", 422)
        return service.list(limit)
    @router.get("/capabilities")
    def capabilities():
        return service.capabilities().model_dump(mode="json")
    @router.get("/capabilities/{registration_id}")
    def target_capabilities(registration_id: str, execution_mode: str = "SINGLE",
                                  max_paths: int = 1, max_total_tokens: int = 75000):
        if not (execution_mode == "SINGLE" and max_paths == 1
                or execution_mode == "ADAPTIVE" and type(max_paths) is int and 2 <= max_paths <= 4):
            raise ConnectedAssessmentError("CONNECTED_MODE_UNSUPPORTED", 422)
        if type(max_total_tokens) is not int or not 10000 <= max_total_tokens <= 250000:
            raise ConnectedAssessmentError("CONNECTED_METHOD_BUDGET_UNSUPPORTED", 422)
        return service.target_capabilities(registration_id, execution_mode, max_paths, max_total_tokens)
    @router.get("/{run_id}")
    async def get_run(run_id: str):
        return service.get(run_id)
    @router.get("/{run_id}/audit")
    async def audit(run_id: str):
        return service.audit(run_id)
    @router.get("/{run_id}/report-data")
    async def report_data(run_id: str):
        from .reporting import connected_report_data
        return connected_report_data(run_id, service)
    @router.post("/{run_id}/cancellation", status_code=202)
    async def cancel(run_id: str, request: Request):
        guard(request)
        await read_body(request)
        return service.cancel(run_id)
    @router.post("/{run_id}/resolution")
    async def resolve(run_id: str, request: Request):
        guard(request)
        body = await read_body(request, ResolveConnectedAssessment)
        return service.resolve(run_id, body)
    return router
