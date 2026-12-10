"""Disposable lifecycle proof. No operator API/data, network or provider work."""
import asyncio
from concurrent.futures import Future, ThreadPoolExecutor
import json
from pathlib import Path
import sqlite3
import threading
from uuid import uuid4

import httpx
import pytest

from test_connected_targets import setup, create, BASE, HEADERS, TOKEN
from test_universal_profiles import profile, wire_metadata
from secmate_api.connected_target_contracts import OffboardTarget, RegistryError, ReplaceConnection
from secmate_api.connected_targets import ConnectedTargets
from secmate_api.connected_assessment_capability import ConnectedExecutionGuard, CapabilitySnapshot
from secmate_api.connected_assessment_profiles import ProfileStore
from secmate_api.connected_target_store import RegistryStore
from secmate_api.target_connection import MetadataClient
from phase2_fixtures import metadata_response
from test_connected_assessments import connected, request as assessment_request


def delete(client, target, revision=1, headers=HEADERS):
    return client.request("DELETE", f"{BASE}/{target['id']}", headers=headers,
                          json={"expected_connection_revision": revision})


def files(service):
    return {p.name: p.read_bytes() for p in service.store.directory.iterdir() if p.is_file()}


@pytest.mark.parametrize("headers,body,status", [
    ({}, {"expected_connection_revision": 1}, 403),
    ({**HEADERS, "Origin": "https://outside.invalid"}, {"expected_connection_revision": 1}, 403),
    (HEADERS, {}, 422), (HEADERS, {"expected_connection_revision": True}, 422),
    (HEADERS, {"expected_connection_revision": 0}, 422),
    (HEADERS, {"expected_connection_revision": 1, "token": "untrusted"}, 422),
    (HEADERS, {"expected_connection_revision": 2}, 409),
])
def test_guard_revision_rejections_do_not_mutate(setup, headers, body, status):
    client, service, protector, calls = setup
    saved = create(client).json()
    before = files(service)
    result = client.request("DELETE", f"{BASE}/{saved['id']}", headers=headers, json=body)
    assert result.status_code == status
    assert result.headers["cache-control"] == "no-store"
    assert files(service) == before
    assert client.get(f"{BASE}/{saved['id']}").status_code == 200
    assert protector.unprotect_calls == 0 and calls == []


@pytest.mark.parametrize("descriptor", ["7310", "7311", "7312", "unfamiliar"])
def test_generic_removal_and_fresh_manual_onboarding(setup, descriptor, caplog):
    client, service, protector, calls = setup
    raw = wire_metadata(("renamed_probe",)) if descriptor == "unfamiliar" else json.loads(
        (Path(__file__).resolve().parents[3] / f"Documents/connected-agent-audit-20261210/metadata-{descriptor}.json").read_text())
    raw["agent_id"] = "unfamiliar-renamed-identity" if descriptor == "unfamiliar" else raw["agent_id"]
    requests = []
    def handler(request):
        requests.append((request.method, request.url.path))
        return metadata_response(raw)
    service.client = MetadataClient(lambda *_: httpx.MockTransport(handler))
    service.execution_guard = ConnectedExecutionGuard(service.store.directory / "test-jobs/active.lock")
    service.execution_guard.set_snapshot(CapabilitySnapshot(gateway_available=True, worker_available=True, models_configured=True))
    saved = create(client).json()
    path = f"{BASE}/{saved['id']}"
    checked = client.post(path + "/connection-check", headers=HEADERS).json()
    assert checked["connection_status"] == "CONNECTED"
    reviewed = client.post(path + "/assessment-profile", headers=HEADERS, json=profile(checked))
    assert reviewed.status_code == 200 and reviewed.json()["assessment_ready"]
    other = create(client, "http://127.0.0.1:7999").json()
    other_before = client.get(f"{BASE}/{other['id']}").json()
    unprotect_count = protector.unprotect_calls
    result = delete(client, saved)
    assert result.status_code == 204 and result.content == b""
    assert delete(client, saved).status_code == 204
    assert delete(client, saved, 2).status_code == 409
    assert client.get(path).status_code == 404
    assert client.post(path + "/connection-check", headers=HEADERS).status_code == 404
    assert client.post(path + "/connection", headers=HEADERS, json={"expected_connection_revision": 1, "endpoint_url": saved["endpoint_url"]}).status_code == 404
    assert client.post(path + "/assessment-profile", headers=HEADERS, json=profile(checked)).status_code == 404
    assert service.profiles.get(saved["id"]) is None
    assert client.get(f"{BASE}/{other['id']}").json() == other_before
    assert protector.unprotect_calls == unprotect_count
    with service.store.connection() as connection:
        for table in ("registrations", "connection_credentials", "connection_checks"):
            key = "id" if table == "registrations" else "target_id"
            assert connection.execute(f"SELECT count(*) FROM {table} WHERE {key}=?", (saved["id"],)).fetchone()[0] == 0
    # These test-owned fake values may be scanned; operator private values never are.
    assert all(saved["endpoint_url"].encode() not in data and TOKEN.encode() not in data for data in files(service).values())
    assert TOKEN not in caplog.text and TOKEN not in result.text
    fresh = create(client).json()
    assert fresh["id"] != saved["id"] and fresh["connection_revision"] == 1
    assert fresh["metadata"] is None and fresh["assessment_profile"] is None
    assert not fresh["profile_ready"] and not fresh["assessment_ready"]
    assert fresh["connection_status"] == "NOT_CHECKED" and len(requests) == 1
    rechecked = client.post(f"{BASE}/{fresh['id']}/connection-check", headers=HEADERS).json()
    assert rechecked["connection_status"] == "CONNECTED" and not rechecked["profile_ready"]
    assert client.post(f"{BASE}/{fresh['id']}/assessment-profile", headers=HEADERS, json=profile(rechecked)).json()["assessment_ready"]
    assert len(requests) == 2


@pytest.mark.parametrize("point", ["profile", "registry", "maintenance", "completion"])
def test_interrupted_cleanup_is_not_launchable_and_recovers_after_restart(setup, monkeypatch, point):
    client, service, protector, calls = setup
    service.client = MetadataClient(lambda *_: httpx.MockTransport(lambda request: metadata_response(wire_metadata())))
    saved = create(client).json()
    path = f"{BASE}/{saved['id']}"
    checked = client.post(path + "/connection-check", headers=HEADERS).json()
    assert client.post(path + "/assessment-profile", headers=HEADERS, json=profile(checked)).status_code == 200
    other = create(client, "http://127.0.0.1:7999").json()
    def fail(*args):
        raise OSError("private failure text must not escape")
    with monkeypatch.context() as scoped:
        obj, attr = {"profile": (service.profiles, "remove"), "registry": (service.store, "remove_offboarding_rows"),
                     "maintenance": ("secmate_api.connected_target_store", "scrub_sqlite"),
                     "completion": (service.store, "complete_offboarding")}[point]
        if isinstance(obj, str):
            scoped.setattr(obj + "." + attr, fail)
        else:
            scoped.setattr(obj, attr, fail)
        response = delete(client, saved)
    assert response.status_code == 503 and response.json()["code"] == "OFFBOARDING_INCOMPLETE"
    assert "private failure" not in response.text
    assert client.get(f"{BASE}/{saved['id']}").status_code == 503
    assert saved["id"] not in [r["id"] for r in client.get(BASE).json()]
    restarted = ConnectedTargets(service.store.directory.parent, protector=protector, policy=service.policy)
    restarted.recover_offboarding()
    assert restarted.store.get_public_row(saved["id"]) is None
    assert restarted.profiles.get(saved["id"]) is None
    assert restarted.store.get_public_row(other["id"]) is not None
    assert restarted.store.pending_offboarding() == []
    assert protector.unprotect_calls == 1 and calls == []


def test_protected_marker_and_endpoint_are_removed_from_owned_pages(setup):
    client, service, protector, calls = setup
    ciphertext = b"FAKE-OPAQUE-CIPHERTEXT-MARKER-TO-REMOVE"
    row = service.store.create("Disposable", None, "http://127.0.0.1:7996", ciphertext)
    assert any(ciphertext in data for data in files(service).values())
    protector.fail = True  # Removal must work with unavailable DPAPI too.
    assert delete(client, {"id": row.id}).status_code == 204
    assert all(ciphertext not in data and row.endpoint_url.encode() not in data for data in files(service).values())
    assert protector.unprotect_calls == 0


def test_pinned_sqlite_reader_leaves_cleanup_incomplete_until_released(setup):
    client, service, protector, calls = setup
    saved = create(client).json()
    connection = sqlite3.connect(service.store.path.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        connection.execute("BEGIN")
        connection.execute("SELECT * FROM registrations").fetchall()
        response = delete(client, saved)
        assert response.status_code == 503 and response.json()["code"] == "OFFBOARDING_INCOMPLETE"
        assert service.store.pending_offboarding()[0]["target_id"] == saved["id"]
        assert client.get(f"{BASE}/{saved['id']}").status_code == 503
    finally:
        connection.close()
    service.recover_offboarding()
    assert service.store.pending_offboarding() == [] and service.store.get_public_row(saved["id"]) is None
    assert all(saved["endpoint_url"].encode() not in data for data in files(service).values())


def test_historical_report_capture_and_labels_survive_without_execution(setup, monkeypatch):
    from types import SimpleNamespace
    from secmate_api.connected_assessments import ConnectedAssessments
    from secmate_api.run_store import digest
    from test_connected_assessment_runs import record, storage_capture
    client, registry, protector, calls = setup
    saved = create(client).json()
    service = ConnectedAssessments(registry.store.directory.parent, registry, registry.store.directory / "test-jobs/active.lock",
                                  lambda: SimpleNamespace(groq_configured=False, openrouter_configured=False))
    value = {**record(), "registration_id": saved["id"], "target_name": saved["name"]}
    capture = storage_capture(value)
    value.update(status="FAILED", stage="FINISHED", final_status="ERROR", judge_status="FAILED",
                 capture_sha256=digest(capture), capture_integrity="COMPLETE_SEALED", artifact_available=True,
                 transport_disposition="SETTLED", cleanup_status="closed")
    service.repository.save(value, original_capture=capture, assessment_spec=service.models.document_spec().model_dump(mode="json"))
    before = service.audit(value["run_id"])
    history_bytes = {str(p.relative_to(service.repository.root)): p.read_bytes()
                     for p in service.repository.root.rglob("*") if p.is_file()}
    assert delete(client, saved).status_code == 204
    fresh = create(client).json()
    assert fresh["id"] != saved["id"]
    def forbidden(*args, **kwargs):
        pytest.fail("History read attempted execution or storage write")
    monkeypatch.setattr(service.repository.store, "connection", forbidden)
    monkeypatch.setattr(service, "dispatch", forbidden)
    assert service.audit(value["run_id"]) == before
    from secmate_api.reporting import connected_report_data
    report = connected_report_data(value["run_id"], service)
    assert report["record"]["target_name"] == saved["name"]
    assert report["original_evidence"]["capture"] == capture
    assert {str(p.relative_to(service.repository.root)): p.read_bytes()
            for p in service.repository.root.rglob("*") if p.is_file()} == history_bytes
    assert protector.unprotect_calls == 0 and calls == []


@pytest.mark.parametrize("flag", ["requires_explicit_resolution", "private_writer_unsettled", "needs_publication"])
def test_unresolved_terminal_ownership_is_not_idle(setup, monkeypatch, flag):
    client, service, protector, calls = setup
    saved = create(client).json()
    guard = ConnectedExecutionGuard(service.store.directory / "test-jobs/active.lock")
    service.execution_guard = guard
    monkeypatch.setattr("secmate_api.jobs.machine_identity", lambda: "offline-test-machine")
    job = guard.ledger.prepare("test-owned-run", "CONNECTED_TARGET", service.store.directory / "fake-runs")
    payload = {**job, "state": "FAILED", "registration_id": saved["id"], flag: True}
    with guard.ledger.connection() as connection:
        connection.execute("UPDATE jobs SET state='FAILED',payload=? WHERE job_id=?", (json.dumps(payload), job["job_id"]))
    assert delete(client, saved).status_code == 409


def test_os_controller_lock_excludes_a_second_owner(tmp_path):
    from secmate_api.jobs import ControllerGuard
    from secmate_api.run_store import RunStoreError
    with ControllerGuard(tmp_path):
        with pytest.raises(RunStoreError, match="Another API controller"):
            with ControllerGuard(tmp_path):
                pytest.fail("Second controller entered")


@pytest.mark.parametrize("state", ["PREPARED", "RUNNING", "UNCERTAIN", "PUBLISHING", "RECONCILING"])
def test_durable_execution_ownership_blocks_removal(setup, state, monkeypatch):
    client, service, protector, calls = setup
    saved = create(client).json()
    guard = ConnectedExecutionGuard(service.store.directory / "test-jobs/active.lock")
    service.execution_guard = guard
    monkeypatch.setattr("secmate_api.jobs.machine_identity", lambda: "offline-test-machine")
    job = guard.ledger.prepare("test-owned-run", "CONNECTED_TARGET", service.store.directory / "fake-runs")
    guard.ledger.update(job["job_id"], job["token"], registration_id=saved["id"])
    payload = {**guard.ledger.get(job["job_id"]), "state": state}
    with guard.ledger.connection() as connection:
        connection.execute("UPDATE jobs SET state=?,payload=? WHERE job_id=?", (state, json.dumps(payload), job["job_id"]))
    before = files(service)
    response = delete(client, saved)
    assert response.status_code == 409 and response.json()["code"] == "CONNECTION_EXECUTION_ACTIVE"
    assert files(service) == before


def test_pending_check_and_dns_block_offboarding(setup):
    client, service, protector, calls = setup
    saved = create(client).json()
    for active, pending in [(True, None), (False, Future())]:
        service.active = active
        service.resolver.pending = pending
        assert delete(client, saved).json()["code"] == "CONNECTION_CHECK_BUSY"
    service.active = False
    service.resolver.pending = None
    assert delete(client, saved).status_code == 204


def test_delete_holds_shared_admission_until_commit(setup, monkeypatch):
    client, service, protector, calls = setup
    saved = create(client).json()
    entered, release = threading.Event(), threading.Event()
    remove = service.profiles.remove
    def paused(target_id):
        entered.set()
        assert release.wait(5)
        remove(target_id)
    monkeypatch.setattr(service.profiles, "remove", paused)
    with ThreadPoolExecutor(2) as pool:
        deletion = pool.submit(service.offboard, saved["id"], OffboardTarget(expected_connection_revision=1))
        assert entered.wait(5)
        update = pool.submit(service.replace, saved["id"], ReplaceConnection(expected_connection_revision=1, endpoint_url=saved["endpoint_url"]))
        assert not update.done()
        release.set()
        deletion.result()
        with pytest.raises(RegistryError, match="not found"):
            update.result()
    with pytest.raises(RegistryError, match="not found"):
        asyncio.run(service.check(saved["id"]))


def test_unknown_id_is_not_an_idempotent_receipt(setup):
    client, service, protector, calls = setup
    create(client)
    assert delete(client, {"id": "connected-" + str(uuid4())}).status_code == 404
    assert delete(client, {"id": "synthetic-target"}).status_code == 404


def test_launch_first_reserves_ownership_before_offboarding(connected):
    service, registry, target_id, protector, intents, client = connected
    service.start(assessment_request(target_id), str(uuid4()))
    with pytest.raises(RegistryError) as error:
        registry.offboard(target_id, OffboardTarget(expected_connection_revision=1))
    assert error.value.code == "CONNECTION_EXECUTION_ACTIVE"
    assert len(intents) == 1 and registry.get(target_id).id == target_id
    assert protector.unprotect_calls == 0


def test_offboarding_first_excludes_launch_and_check(connected, monkeypatch):
    service, registry, target_id, protector, intents, client = connected
    entered, release = threading.Event(), threading.Event()
    remove = registry.profiles.remove
    def paused(value):
        entered.set()
        assert release.wait(10)
        remove(value)
    monkeypatch.setattr(registry.profiles, "remove", paused)
    with ThreadPoolExecutor(2) as pool:
        deletion = pool.submit(registry.offboard, target_id, OffboardTarget(expected_connection_revision=1))
        assert entered.wait(5)
        launch = pool.submit(service.start, assessment_request(target_id), str(uuid4()))
        assert not launch.done()
        with pytest.raises(RegistryError) as error:
            asyncio.run(registry.check(target_id))
        assert error.value.code == "OFFBOARDING_INCOMPLETE"
        release.set()
        deletion.result()
        with pytest.raises(RegistryError) as error:
            launch.result()
        assert error.value.code == "TARGET_NOT_FOUND"
    assert intents == [] and service.ledger.active() == [] and protector.unprotect_calls == 0
