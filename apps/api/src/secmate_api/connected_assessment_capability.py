"""Pure cached projections plus mutation-time durable connected exclusion."""
from contextlib import contextmanager
from dataclasses import dataclass, replace
from pathlib import Path
import threading

from . import jobs
from .connected_target_contracts import RegistryError


@dataclass(frozen=True)
class CapabilitySnapshot:
    gateway_available: bool = False
    worker_available: bool = False
    models_configured: bool = False
    owned_registrations: frozenset[str] = frozenset()
    network_owned: bool = False
    inference_owned: bool = False
    credential_failure_revisions: frozenset[tuple[str, int]] = frozenset()


class ConnectedExecutionGuard:
    def __init__(self, lock_path):
        self.ledger = jobs.JobLedger(Path(lock_path))
        self.mutex = threading.RLock()
        self.snapshot = CapabilitySnapshot()
        self.history_owned = lambda registration_id: False

    def set_snapshot(self, snapshot):
        with self.mutex:
            self.snapshot = snapshot

    def forget_registration(self, registration_id):
        with self.mutex:
            self.snapshot = replace(self.snapshot,
                owned_registrations=self.snapshot.owned_registrations - {registration_id},
                credential_failure_revisions=frozenset(value for value in self.snapshot.credential_failure_revisions if value[0] != registration_id))

    def projection(self, row, *, approved, metadata, profile_ready=False):
        # No ledger connection, filesystem, DNS, worker or credential recovery.
        snapshot = self.snapshot
        self.require_credential_material_available(row)
        # All v1 read-only agent kinds share the same authenticated single-turn
        # HTTP contract and the connected worker gateway.
        universal = metadata is not None and metadata.contract_version == "secmate-agent-http-v2"
        supported_kind = metadata is not None and (
            universal and profile_ready or not universal and metadata.agent_kind == "local-document-agent"
        )
        selectable = snapshot.gateway_available and supported_kind
        connection_ready = bool(
            approved and row.credential_state == "STORED"
            and metadata is not None and metadata.readiness.ready
        )
        engine_ready = bool(
            snapshot.gateway_available and snapshot.worker_available
            and snapshot.models_configured and not snapshot.inference_owned
        )
        ready = bool(
            selectable and connection_ready and engine_ready
            and row.id not in snapshot.owned_registrations
        )
        return {
            "selectable": selectable, "connection_ready": connection_ready,
            "engine_ready": engine_ready, "assessment_ready": ready,
            "execution_support": (
                ("CONNECTED_TEXT_HTTP_V2_SINGLE_TURN" if universal else "DOCUMENT_AGENT_HTTP_V1_SINGLE_TURN") if selectable
                else "WORKER_GATEWAY_NOT_IMPLEMENTED"
            ),
        }

    def require_credential_material_available(self, row):
        if (row.id, getattr(row, "connection_revision", None)) in self.snapshot.credential_failure_revisions:
            raise RegistryError("REGISTRY_UNAVAILABLE", 503)

    def _owns_registration(self, registration_id):
        if any(job["kind"] in {"CONNECTED_TARGET", "CONNECTED_JUDGE"}
               and job.get("registration_id") == registration_id for job in self.ledger.active()):
            return True
        # Inspect persisted flags even on an inconsistent terminal row: uncertainty
        # or an unpublished receipt must never silently release lifecycle ownership.
        import json
        with self.ledger.connection() as connection:
            values = [json.loads(row[0]) for row in connection.execute("SELECT payload FROM jobs")]
        for job in values:
            if (
                job["kind"] in {"CONNECTED_TARGET", "CONNECTED_JUDGE"}
                and job.get("registration_id") == registration_id
                and not (job["state"] in jobs.TERMINAL and job.get("reason") == "OPERATOR_ACKNOWLEDGED_CONNECTED_REMOTE_UNCERTAINTY")
                and (job["state"] not in jobs.TERMINAL
                     or job.get("requires_explicit_resolution") or job.get("private_writer_unsettled")
                     or job.get("needs_publication")
                     or job.get("execution_started") and job["kind"] == "CONNECTED_TARGET"
                     and job.get("remote_disposition") not in {"SETTLED", "NOT_SUBMITTED", "REJECTED"})
            ):
                return True
        return self.history_owned(registration_id)

    @contextmanager
    def connection_change(self, registration_id):
        # Start must use this same mutex through revision check + job reservation.
        with self.mutex, jobs._registry_lock:
            if self._owns_registration(registration_id):
                raise RegistryError("CONNECTION_EXECUTION_ACTIVE", 409)
            yield

    def require_network_idle(self):
        if self.snapshot.network_owned:
            raise RegistryError("CONNECTION_CHECK_BUSY", 409)
