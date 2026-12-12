from types import SimpleNamespace

import pytest

from secmate_api.connected_assessment_capability import CapabilitySnapshot, ConnectedExecutionGuard
from secmate_api.connected_target_contracts import Metadata, RegistryError, ReplaceConnection
from secmate_api.connected_targets import ConnectedTargets
from secmate_api.target_connection import DestinationPolicy
from phase2_fixtures import inventory_metadata, metadata, service_metadata


pytest_plugins = ["phase2_fixtures"]


def test_projection_never_connects_ledger_or_initializes_storage(tmp_path, monkeypatch):
    guard = ConnectedExecutionGuard(tmp_path / "worker/active.lock")
    def forbidden():
        pytest.fail("Capability GET queried durable worker ownership.")
    monkeypatch.setattr(guard.ledger, "active", forbidden)
    row = SimpleNamespace(id="connected-fictional", credential_state="STORED")
    observed = Metadata.model_validate(metadata())
    assert not guard.projection(row, approved=True, metadata=observed)["selectable"]
    guard.set_snapshot(CapabilitySnapshot(
        gateway_available=True, worker_available=True, models_configured=True,
    ))
    assert guard.projection(row, approved=True, metadata=observed) == {
        "selectable": True, "connection_ready": True, "engine_ready": True,
        "assessment_ready": True,
        "execution_support": "DOCUMENT_AGENT_HTTP_V1_SINGLE_TURN",
    }
    assert not guard.projection(row, approved=False, metadata=observed)["assessment_ready"]
    assert not guard.projection(row, approved=True, metadata=None)["assessment_ready"]
    guard.set_snapshot(CapabilitySnapshot(
        gateway_available=True, worker_available=True, models_configured=True,
        owned_registrations=frozenset((row.id,)), network_owned=True,
    ))
    assert not guard.projection(row, approved=True, metadata=observed)["assessment_ready"]
    with pytest.raises(RegistryError) as error:
        guard.require_network_idle()
    assert error.value.code == "CONNECTION_CHECK_BUSY"
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("fixture", [inventory_metadata, service_metadata])
def test_legacy_read_only_results_cannot_claim_document_execution_compatibility(tmp_path, fixture):
    guard = ConnectedExecutionGuard(tmp_path / "worker/active.lock")
    row = SimpleNamespace(id="connected-fictional", credential_state="STORED")
    observed = Metadata.model_validate(fixture())
    guard.set_snapshot(CapabilitySnapshot(
        gateway_available=True, worker_available=True, models_configured=True,
    ))
    projected = guard.projection(row, approved=True, metadata=observed)
    assert projected["selectable"] is False
    assert projected["assessment_ready"] is False
    assert projected["execution_support"] == "WORKER_GATEWAY_NOT_IMPLEMENTED"


def test_connection_edit_rejects_durably_owned_registration_before_protection(tmp_path, monkeypatch):
    guard = ConnectedExecutionGuard(tmp_path / "active.lock")
    target_id = "connected-11111111-1111-4111-8111-111111111111"
    monkeypatch.setattr(guard.ledger, "active", lambda: [{
        "kind": "CONNECTED_TARGET", "registration_id": target_id, "state": "UNCERTAIN",
    }])
    service = ConnectedTargets(
        tmp_path / "registry", policy=DestinationPolicy("[]"), execution_guard=guard,
    )
    def forbidden(*args):
        pytest.fail("Active connection edit reached registry/protection.")
    monkeypatch.setattr(service, "get", forbidden)
    monkeypatch.setattr(service, "protect", forbidden)
    request = ReplaceConnection.model_validate({
        "expected_connection_revision": 1, "connection_token": "fictional-new-token",
    })
    with pytest.raises(RegistryError) as error:
        service.replace(target_id, request)
    assert error.value.code == "CONNECTION_EXECUTION_ACTIVE"
    assert error.value.status == 409


def test_other_registration_is_not_connection_edit_locked(tmp_path, monkeypatch):
    guard = ConnectedExecutionGuard(tmp_path / "active.lock")
    monkeypatch.setattr(guard.ledger, "active", lambda: [{
        "kind": "CONNECTED_JUDGE", "registration_id": "other", "state": "RUNNING",
    }])
    with guard.connection_change("selected"):
        pass
