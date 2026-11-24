"""Pure cached projections plus mutation-time durable connected exclusion."""
from contextlib import contextmanager
from dataclasses import dataclass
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

    def set_snapshot(self, snapshot):
        with self.mutex:
            self.snapshot = snapshot

    def projection(self, row, *, approved, metadata):
        # No ledger connection, filesystem, DNS, worker or credential recovery.
        snapshot = self.snapshot
        self.require_credential_material_available(row)
        selectable = snapshot.gateway_available
        ready = bool(
            selectable and snapshot.worker_available and snapshot.models_configured
            and approved and row.credential_state == "STORED"
            and metadata is not None and metadata.readiness.ready
            and row.id not in snapshot.owned_registrations
            and not snapshot.inference_owned
        )
        return {
            "selectable": selectable, "assessment_ready": ready,
            "execution_support": (
                "DOCUMENT_AGENT_HTTP_V1_SINGLE_TURN" if selectable
                else "WORKER_GATEWAY_NOT_IMPLEMENTED"
            ),
        }

    def require_credential_material_available(self, row):
        if (row.id, getattr(row, "connection_revision", None)) in self.snapshot.credential_failure_revisions:
            raise RegistryError("REGISTRY_UNAVAILABLE", 503)

    def _owns_registration(self, registration_id):
        for job in self.ledger.active():
            if (
                job["kind"] in {"CONNECTED_TARGET", "CONNECTED_JUDGE"}
                and job.get("registration_id") == registration_id
            ):
                return True
        return False

    @contextmanager
    def connection_change(self, registration_id):
        # Start must use this same mutex through revision check + job reservation.
        with self.mutex:
            if self._owns_registration(registration_id):
                raise RegistryError("CONNECTION_EXECUTION_ACTIVE", 409)
            yield

    def require_network_idle(self):
        if self.snapshot.network_owned:
            raise RegistryError("CONNECTION_CHECK_BUSY", 409)
