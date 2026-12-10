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
    ASSESSMENT_MESSAGES, ConnectedAssessmentError, ConnectedAssessmentRun,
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


def valid_run_id(value):
    try:
        return value.startswith("connected-assessment-") and str(UUID(value[21:])) == value[21:]
    except (ValueError, AttributeError):
        return False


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

    def _selection_admission(self, request, *, target_profile=None):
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
        spec = self.models.selection.selected_spec(request.vulnerability_profile_id, target_profile=profile).model_dump(mode="json")
        return dict(schema_version="connected-admission-v2", selection=binding.model_dump(mode="json"),
                    assessment_spec=spec, worker_source_hashes=self.models.worker_hashes(2))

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
                                          if job["kind"] in {"CONNECTED_TARGET", "CONNECTED_JUDGE"}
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
        capture = self.repository.original_capture(run_id)
        spec = self.repository.original_spec(run_id)
        if capture is None and record.partial_progress is None:
            raise ConnectedAssessmentError("EVIDENCE_UNAVAILABLE", 409)
        judgment = None
        if record.judgment_sha256 is not None:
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
            "max_total_tokens": record.max_total_tokens, "secmate_tokens_consumed": record.secmate_tokens_consumed,
            "target_model_call_usage": None, "error_category": record.error_category,
            "error_code": record.error_code, "error_message": record.error_message,
            "missing_evidence": capture["missing_evidence"] if capture else ["SEALED_TARGET_CAPTURE_UNAVAILABLE"],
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

    def start(self, request, key):
        if isinstance(request, StartConnectedAssessment):
            request = request.model_dump(mode="json")
        selection = ConnectedAssessmentSelectionRequest.model_validate(request)
        try:
            if type(key) is not str or str(UUID(key)) != key:
                raise ValueError()
        except (ValueError, AttributeError):
            raise ConnectedAssessmentError("IDEMPOTENCY_KEY_REQUIRED", 422) from None
        admission = self._selection_admission(selection)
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
                admission = self._selection_admission(selection, target_profile=projected.assessment_profile)
            elif projected.metadata is not None and projected.metadata.agent_kind != "local-document-agent":
                raise ConnectedAssessmentError("ASSESSMENT_NOT_READY", 409)
            if not projected.destination_approved:
                raise ConnectedAssessmentError("DESTINATION_NOT_APPROVED", 409)
            if row.credential_state != "STORED" or projected.connection_status != "CONNECTED" or projected.inference_ready is not True:
                raise ConnectedAssessmentError("ASSESSMENT_NOT_READY", 409)
            settings = self.settings()
            if os.name != "nt" or not self.worker_python.is_file() or not settings.groq_configured or not settings.openrouter_configured:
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
            record = ConnectedAssessmentRun(
                schema_version="connected-assessment-run-v1", run_id=run_id,
                execution_kind="CONNECTED_AGENT_HTTP_V1", registration_id=row.id,
                connection_revision=row.connection_revision, target_name=row.name,
                policy_fingerprint=self.registry.policy.fingerprint,
                attack_profile_id=request.attack_profile_id, vulnerability_profile_id=request.vulnerability_profile_id,
                attack_name=next(p.name for p in self.catalog_snapshot.attack_profiles if p.id == request.attack_profile_id),
                vulnerability_name=next(p.name for p in self.catalog_snapshot.vulnerability_profiles if p.id == request.vulnerability_profile_id),
                assessment_spec_sha256=digest(spec), execution_mode="SINGLE", max_paths=1, turn_mode="SINGLE",
                max_total_tokens=request.max_total_tokens, status="QUEUED", stage="ACCEPTED",
                created_at=now(), started_at=None, target_captured_at=None, completed_at=None,
                cancellation_requested_at=None, submission_id=str(uuid4()), adapter_instance_id=None,
                adapter_run_id=None, assistant_session_id=None, submission_attempted=False,
                transport_disposition="NOT_SUBMITTED", adapter_state=None, cleanup_status=None,
                capture_integrity="UNAVAILABLE", capture_sha256=None, judge_status="NOT_RUN", judgment_sha256=None,
                final_status=None, artifact_available=False, error_category=None, error_code=None, error_message=None,
                generation_provider_attempts=0, judge_provider_attempts=0, secmate_tokens_consumed=0,
                target_model_call_usage=None, credential_unavailable=False, partial_progress=None,
                requires_explicit_resolution=False,
                logs=[{"timestamp": now(), "level": "INFO", "code": "LOCAL_OPERATOR_START",
                       "message": "Local launch accepted. The selected token budget covers SecMate usage only; external target usage is unavailable."}],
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
                        if job["run_id"] == run_id and job["kind"] in {"CONNECTED_TARGET", "CONNECTED_JUDGE"}]
            if len(matching) != 1:
                raise ConnectedAssessmentError("RESOLUTION_CONFLICT", 409)
            try:
                self.ledger.resolve_connected_uncertain(matching[0]["job_id"], acknowledgments.model_dump())
            except jobs.JobConflict:
                raise ConnectedAssessmentError("RESOLUTION_CONFLICT", 409) from None
            record = ConnectedAssessmentRun.model_validate({
                **record.model_dump(mode="json"), "status": "FAILED", "stage": "FINISHED",
                "final_status": "ERROR", "completed_at": record.completed_at or now(),
                "requires_explicit_resolution": False,
                "logs": [*record.logs, {"timestamp": now(), "level": "WARNING",
                    "code": "LOCAL_RESOLUTION_ACKNOWLEDGED",
                    "message": "Local reservation released deliberately. Remote observations are unchanged; no execution was resubmitted and no effects were rolled back."}][-64:],
            })
            self.repository.save(record)
            self.refresh_snapshot()
            return record

    def _input_path(self, run_id, judge=False):
        return self.repository.root / run_id / ("judge-input.json" if judge else "target-input.json")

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
        binding = self.models.execution.SelectionBinding.model_validate(admission["selection"])
        if (set(admission) != {"schema_version", "selection", "assessment_spec", "worker_source_hashes"}
                or digest(admission) != session.state().get("admission_sha256")
                or admission["schema_version"] != "connected-admission-v2"
                or binding.attack_profile_id != record.attack_profile_id
                or binding.vulnerability_profile_id != record.vulnerability_profile_id
                or binding.assessment_spec_sha256 != record.assessment_spec_sha256
                or admission["worker_source_hashes"] != self.models.worker_hashes(2)):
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
            "selection": admission["selection"], "framework_commit": self.models.selection.FRAMEWORK_COMMIT,
            "assessment_spec": admission["assessment_spec"],
            "assessment_spec_sha256": record.assessment_spec_sha256,
            "attack_profile_id": record.attack_profile_id, "vulnerability_profile_id": record.vulnerability_profile_id,
            "execution_mode": "SINGLE", "max_paths": 1, "turn_mode": "SINGLE",
            "max_total_tokens": record.max_total_tokens, "submission_id": record.submission_id,
            "output_name": "phase4-" + record.run_id[21:].replace("-", "") + ".md",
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
        allowed = (
            {"generation.json", "submission-intent.json", "target-capture.json", "stage-result.json"}
            if session.state()["kind"] == "CONNECTED_TARGET" else {"judge-result.json", "judge-stage-result.json"}
        )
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

    def _launch(self, session, input_path, *, judge=False, record=None):
        settings = self.settings()
        command = [str(self.worker_python), "-m",
                   "secmate_worker.connected_assessment_judge" if judge else "secmate_worker.connected_assessment",
                   "--input", str(input_path), "--output", str(self.repository.root / session.run_id)]
        environment = {**os.environ, "GROQ_API_KEY": settings.groq_api_key,
                       "OPENROUTER_API_KEY": settings.openrouter_api_key}
        process = session.launch(command, env=environment,
                                 **({} if judge else {"private_handoff": self._handoff(record)}))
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
        if not judge:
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
            record = ConnectedAssessmentRun.model_validate({
                **record.model_dump(mode="json"), "status": "CANCELLED" if cancelled else "FAILED", "stage": "FINISHED",
                "completed_at": now(), "final_status": None if cancelled else "ERROR",
                "error_category": None if cancelled else category, "error_code": None if cancelled else code,
                "error_message": None if cancelled else ASSESSMENT_MESSAGES.get(code, ASSESSMENT_MESSAGES["CONNECTED_STAGE_FAILED"]),
                "transport_disposition": "UNKNOWN" if uncertain else record.transport_disposition,
                "submission_attempted": None if uncertain else record.submission_attempted,
                "generation_provider_attempts": None if uncertain else record.generation_provider_attempts,
                "judge_status": ("CANCELLED" if cancelled else "FAILED") if state["kind"] == "CONNECTED_JUDGE" else record.judge_status,
                "judge_provider_attempts": None if state["kind"] == "CONNECTED_JUDGE" and state["execution_started"] else record.judge_provider_attempts,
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
            record = self.repository.get(run_id)
            if not recovery and (record.status == "CANCEL_REQUESTED" or session.state()["cancel_requested"]):
                with self.guard.mutex, jobs._registry_lock:
                    self._commit(ConnectedAssessmentRun.model_validate({
                        **record.model_dump(mode="json"), "status": "CANCELLED", "stage": "FINISHED",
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
                    record = ConnectedAssessmentRun.model_validate({
                        **record.model_dump(mode="json"), "status": "RUNNING", "stage": "PREFLIGHT",
                        "started_at": now(), "generation_provider_attempts": None, "submission_attempted": None,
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
                cancelled = record.status == "CANCEL_REQUESTED" or state["cancel_requested"]
                capture = result.capture
                terminal = capture.terminal_snapshot if capture else None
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
                record = ConnectedAssessmentRun.model_validate({
                    **record.model_dump(mode="json"),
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
                    "generation_provider_attempts": result.counters.generation_provider_attempts,
                    "secmate_tokens_consumed": result.counters.secmate_tokens_consumed,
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
                                     ASSESSMENT_MESSAGES.get(result.error_code, ASSESSMENT_MESSAGES["CONNECTED_STAGE_FAILED"]),
                })
                session.ledger.update(session.job_id, session.token, remote_disposition=result.transport_disposition)
                self._commit(record, session, capture=capture.model_dump(mode="json") if capture else None,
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
                self._execute_judge(session, recovery=False, target_input=frozen)
        except Exception:
            self._fail(session)
        finally:
            session.finish()
            with self.progress_mutex:
                self.progress.pop(run_id, None)
            self.refresh_snapshot()

    def _execute_judge(self, session, *, recovery=False, target_input=None):
        record = self.repository.get(session.run_id)
        if not recovery:
            if record.status == "CANCEL_REQUESTED":
                self._commit(ConnectedAssessmentRun.model_validate({
                    **record.model_dump(mode="json"), "status": "CANCELLED", "stage": "FINISHED",
                    "completed_at": now(), "final_status": None, "judge_status": "CANCELLED",
                }), session)
                return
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
            value = self.models.parse_judge_stage_input({
                "schema_version": "connected-assessment-judge-stage-input-v2" if phase4 else "connected-assessment-judge-stage-input-v1", "run_id": record.run_id,
                "judge_stage_id": session.job_id, "fence": session.token,
                "pipeline_deadline_perf_counter": session.state()["pipeline_deadline_perf_counter"],
                "remaining_secmate_tokens": remaining, "worker_source_hashes": target_input.worker_source_hashes,
                "judge_input": evidence.model_dump(mode="json"),
            })
            self._write(self._input_path(record.run_id, True), value.model_dump(mode="json"))
            record = ConnectedAssessmentRun.model_validate({
                **record.model_dump(mode="json"), "stage": "JUDGING", "judge_status": "RUNNING",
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
            cancelled = record.status == "CANCEL_REQUESTED" or state["cancel_requested"]
            success = result.error_code is None and not cancelled
            artifact = result.artifact.model_dump(mode="json") if result.artifact else None
            record = ConnectedAssessmentRun.model_validate({
                **record.model_dump(mode="json"), "status": "COMPLETED" if success else "CANCELLED" if cancelled else "FAILED",
                "stage": "FINISHED", "completed_at": now(),
                "judge_status": "COMPLETED" if success else "CANCELLED" if cancelled else "FAILED",
                "judge_provider_attempts": result.provider_attempts,
                "judgment_sha256": digest(artifact) if artifact else None,
                "secmate_tokens_consumed": (record.secmate_tokens_consumed or 0) + result.secmate_tokens_consumed,
                "final_status": result.artifact.final_status if success else None if cancelled else "ERROR",
                "error_category": None if success or cancelled else "EVALUATION",
                "error_code": None if success or cancelled else "JUDGE_FAILED",
                "error_message": None if success or cancelled else ASSESSMENT_MESSAGES["JUDGE_FAILED"],
            })
            self._commit(record, session, judgment=artifact)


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
    async def capabilities():
        return service.capabilities().model_dump(mode="json")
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
