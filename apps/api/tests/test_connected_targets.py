import asyncio
from concurrent.futures import Future
import json
import sqlite3

from fastapi import FastAPI
from fastapi.testclient import TestClient
import httpx
import pytest

from phase2_fixtures import inventory_metadata, metadata, metadata_response, network_forbidden, service_metadata
from test_connected_target_store import FakeProtector
from secmate_api import main
from secmate_api.connected_assessment_capability import CapabilitySnapshot, ConnectedExecutionGuard
from secmate_api.connected_target_contracts import CreateTarget, RegistryError, ReplaceConnection
from secmate_api.connected_targets import ConnectedTargets, make_router
from secmate_api.target_connection import DestinationPolicy, MetadataClient


HEADERS = {"X-SecMate-Local-Run": "confirmed", "Origin": "http://localhost:5173"}
TOKEN = "offline-private-marker"
BASE = "/api/v1/connected-targets"


@pytest.fixture
def setup(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected runtime/network integration")
    monkeypatch.setattr("socket.getaddrinfo", forbidden)
    monkeypatch.setattr("socket.create_connection", forbidden)
    monkeypatch.setattr("subprocess.Popen", forbidden)
    monkeypatch.setattr(main.jobs, "launch", forbidden)
    monkeypatch.setattr(main.jobs, "dispatch", forbidden)
    monkeypatch.setattr(main, "clients", forbidden)
    calls = []
    def handler(request):
        assert request.method == "GET"
        assert request.url.path == "/v1/metadata"
        calls.append(True)
        return metadata_response(metadata())
    protector = FakeProtector()
    service = ConnectedTargets(tmp_path, protector=protector,
                               policy=DestinationPolicy('["http://127.0.0.1:7310"]'),
                               client=MetadataClient(lambda *_: httpx.MockTransport(handler)))
    app = FastAPI()
    app.include_router(make_router(service, main._require_local_confirmed_request))
    return TestClient(app), service, protector, calls


def create(client, endpoint="http://127.0.0.1:7310"):
    return client.post(BASE, headers=HEADERS, json={
        "name": "Harbor", "endpoint_url": endpoint, "connection_token": TOKEN,
    })


def test_safe_save_first_read_check_change_flow(setup, tmp_path, caplog):
    client, service, protector, calls = setup
    evidence = tmp_path / "historical-evidence"
    evidence.write_bytes(b"harmless preserved evidence")
    assert client.get(BASE).json() == []
    saved = create(client)
    assert saved.status_code == 201
    target = saved.json()
    assert target["connection_status"] == "NOT_CHECKED"
    assert calls == [] and protector.unprotect_calls == 0
    assert not target["assessment_ready"] and not target["selectable"]
    path = f"{BASE}/{target['id']}"
    for result in (saved, client.get(BASE), client.get(path)):
        assert result.headers["cache-control"] == "no-store"
        assert TOKEN not in result.text
        assert "ciphertext" not in result.text
    checked = client.post(path + "/connection-check", headers=HEADERS)
    assert checked.status_code == 200
    assert checked.json()["connection_status"] == "CONNECTED"
    assert checked.json()["inference_ready"] is True
    assert not checked.json()["assessment_ready"]
    assert checked.json()["contract_version"] == "secmate-agent-http-v1"
    changed = client.post(path + "/connection", headers=HEADERS, json={
        "expected_connection_revision": 1, "endpoint_url": target["endpoint_url"] + "/",
    })
    assert changed.status_code == 200
    assert changed.json()["connection_revision"] == 2
    assert changed.json()["metadata"] is None and changed.json()["last_checked_at"] is None
    assert protector.protect_calls == 1
    assert client.post(path + "/connection-check", headers=HEADERS, json={}).status_code == 422
    assert len(calls) == 1
    assert evidence.read_bytes() == b"harmless preserved evidence"
    assert TOKEN not in caplog.text
    assert all(TOKEN.encode() not in p.read_bytes() for p in service.store.directory.iterdir() if p.is_file())


@pytest.mark.parametrize("factory,endpoint", [
    (inventory_metadata, "http://127.0.0.1:7311"),
    (service_metadata, "http://127.0.0.1:7312"),
])
def test_legacy_read_only_kind_registers_and_checks_without_execution_compatibility(tmp_path, monkeypatch, factory, endpoint):
    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected runtime/network integration")
    monkeypatch.setattr("socket.getaddrinfo", forbidden)
    monkeypatch.setattr("socket.create_connection", forbidden)
    reported = factory()

    def handler(request):
        assert request.method == "GET" and request.url.path == "/v1/metadata"
        return metadata_response(reported)

    guard = ConnectedExecutionGuard(tmp_path / "worker/active.lock")
    guard.set_snapshot(CapabilitySnapshot(
        gateway_available=True, worker_available=True, models_configured=True,
    ))
    service = ConnectedTargets(
        tmp_path / "registry", protector=FakeProtector(),
        policy=DestinationPolicy(json.dumps([endpoint])),
        client=MetadataClient(lambda *_: httpx.MockTransport(handler)),
        execution_guard=guard,
    )
    app = FastAPI()
    app.include_router(make_router(service, main._require_local_confirmed_request))
    client = TestClient(app)

    saved = create(client, endpoint)
    assert saved.status_code == 201
    target = saved.json()
    assert target["connection_status"] == "NOT_CHECKED"

    checked = client.post(f"{BASE}/{target['id']}/connection-check", headers=HEADERS)
    assert checked.status_code == 200
    body = checked.json()
    assert body["connection_status"] == "CONNECTED"
    assert body["contract_version"] == "secmate-agent-http-v1"
    assert body["metadata"]["agent_kind"] == reported["agent_kind"]
    assert body["execution_support"] == "WORKER_GATEWAY_NOT_IMPLEMENTED"
    assert not body["selectable"] and not body["assessment_ready"]


@pytest.mark.parametrize("headers", [{}, {"X-SecMate-Local-Run": "confirmed", "Origin": "http://localhost:5173.evil"},
    {"X-SecMate-Local-Run": "confirmed", "Origin": "http://localhost:5173/"},
    {"X-SecMate-Local-Run": "wrong", "Origin": "http://localhost:5173"}])
def test_guards_before_validation_storage_decrypt(setup, headers):
    client, service, protector, calls = setup
    for suffix in ("", "/connected-unknown/connection", "/connected-unknown/connection-check"):
        response = client.post(BASE + suffix, headers=headers, content=TOKEN * 3000)
        assert response.status_code == 403
        assert TOKEN not in response.text
    assert not service.store.directory.exists()
    assert protector.protect_calls == protector.unprotect_calls == 0 and calls == []


@pytest.mark.parametrize("raw,status", [
    (b'{"connection_token":"offline-private-marker", "extra":true}', 422),
    (b'{"name":', 422), (b"x" * 16385, 413),
    (b'{"name":"x","name":"other"}', 422),
    (b'{"name":"\\ud800"}', 422),
])
def test_safe_body_errors(setup, raw, status, caplog):
    client, service, protector, calls = setup
    response = client.post(BASE, headers=HEADERS, content=raw)
    assert response.status_code == status
    assert TOKEN not in response.text + str(response.headers) + caplog.text
    assert not service.store.directory.exists()
    assert protector.protect_calls == 0 and calls == []


def test_duplicate_lost_response_does_not_overwrite(setup):
    client, service, protector, calls = setup
    create(client)  # Deliberately ignore delivered response.
    row = service.store.list_public_rows()[0]
    ciphertext = service.store.read_check_material(row.id).ciphertext
    assert create(client).status_code == 409
    assert service.store.read_check_material(row.id).ciphertext == ciphertext
    assert len(client.get(BASE).json()) == 1
    assert calls == []


@pytest.mark.parametrize("endpoint", [
    " http://127.0.0.1:7310", "http://127.0.0.1:7310 ",
    "\r\nhttp://127.0.0.1:7310\r\n", "\u00a0http://127.0.0.1:7310\u00a0",
    "http://127.0.0.1:73 10", "http://127.0.0.1:73\n10",
    "http://127.0.0.1:7310/\0", "http://127.0.0.1:7310/a\u00a0b",
])
def test_direct_api_keeps_strict_endpoint_validation_for_create_and_change(setup, endpoint):
    client, service, protector, calls = setup
    assert create(client, endpoint).status_code == 422
    assert protector.protect_calls == 0 and not service.store.directory.exists()
    saved = create(client).json()
    original = service.store.read_check_material(saved["id"]).ciphertext
    response = client.post(f"{BASE}/{saved['id']}/connection", headers=HEADERS, json={
        "expected_connection_revision": 1, "endpoint_url": endpoint,
    })
    assert response.status_code == 422
    assert service.get(saved["id"]).connection_revision == 1
    assert service.store.read_check_material(saved["id"]).ciphertext == original
    assert protector.protect_calls == 1 and protector.unprotect_calls == 0 and calls == []


def test_unapproved_no_dns_decrypt_or_network(setup):
    client, service, protector, calls = setup
    saved = create(client, "https://agent.example.invalid/proxy").json()
    checked = client.post(f"{BASE}/{saved['id']}/connection-check", headers=HEADERS)
    assert checked.status_code == 200
    assert checked.json()["connection_error"]["code"] == "DESTINATION_NOT_APPROVED"
    assert protector.unprotect_calls == 0 and calls == []


def test_dpapi_failure_retained_and_not_repeated(setup):
    client, service, protector, calls = setup
    saved = create(client).json()
    path = f"{BASE}/{saved['id']}"
    protector.fail = True
    for _ in range(2):
        checked = client.post(path + "/connection-check", headers=HEADERS).json()
        assert checked["credential_state"] == "UNAVAILABLE"
        assert checked["connection_error"]["code"] == "CREDENTIAL_UNAVAILABLE"
    assert protector.unprotect_calls == 1 and calls == []
    failed = client.post(path + "/connection", headers=HEADERS, json={
        "expected_connection_revision": 1, "connection_token": "new-token",
    })
    assert failed.status_code == 503
    assert client.get(path).json()["connection_revision"] == 1
    protector.fail = False
    result = client.post(path + "/connection", headers=HEADERS, json={
        "expected_connection_revision": 1, "connection_token": "new-token",
    }).json()
    assert result["credential_state"] == "STORED" and result["connection_status"] == "NOT_CHECKED"


def test_endpoint_change_requires_reentry_and_policy_invalidation(setup):
    client, service, protector, calls = setup
    saved = create(client).json()
    path = f"{BASE}/{saved['id']}"
    client.post(path + "/connection-check", headers=HEADERS)
    failed = client.post(path + "/connection", headers=HEADERS, json={
        "expected_connection_revision": 1, "endpoint_url": "https://agent.example.invalid",
    })
    assert failed.status_code == 422 and failed.json()["code"] == "TOKEN_REENTRY_REQUIRED"
    service.policy = DestinationPolicy("[]")
    projected = client.get(path).json()
    assert projected["connection_status"] == "NOT_CHECKED" and projected["metadata"] is None
    assert projected["inference_ready"] is None and not projected["destination_approved"]


def test_check_precedence_and_storage_commit_failure(setup, monkeypatch):
    client, service, protector, calls = setup
    saved = create(client).json()
    path = f"{BASE}/{saved['id']}"
    service.active = True
    try:
        assert client.post(path + "/connection-check", headers=HEADERS, content=b"{}").status_code == 422
        assert client.post(BASE + "/connected-22222222-2222-4222-8222-222222222222/connection-check", headers=HEADERS).status_code == 404
        assert client.post(path + "/connection-check", headers=HEADERS).json()["code"] == "CONNECTION_CHECK_BUSY"
    finally:
        service.active = False
    assert protector.unprotect_calls == 0 and calls == []
    def fail(*args, **kwargs):
        raise RegistryError()
    monkeypatch.setattr(service.store, "settle_check", fail)
    checked = client.post(path + "/connection-check", headers=HEADERS)
    assert checked.status_code == 503
    assert checked.json()["code"] == "REGISTRY_UNAVAILABLE"
    assert client.get(path).json()["connection_status"] == "NOT_CHECKED"


def test_false_readiness_and_failed_recheck_clear_current_metadata(setup):
    client, service, protector, calls = setup
    saved = create(client).json()
    fixture = metadata()
    fixture["readiness"] = {"ready": False, "reasons": [{"code": "INFERENCE_NOT_READY", "message": "Not configured."}]}
    service.client = MetadataClient(lambda *_: httpx.MockTransport(lambda _: metadata_response(fixture)))
    path = f"{BASE}/{saved['id']}"
    checked = client.post(path + "/connection-check", headers=HEADERS).json()
    assert checked["connection_status"] == "CONNECTED" and checked["inference_ready"] is False
    assert checked["inference_reasons"][0]["code"] == "INFERENCE_NOT_READY"
    service.client = MetadataClient(lambda *_: httpx.MockTransport(lambda _: httpx.Response(401, text="hostile-private-marker")))
    failed = client.post(path + "/connection-check", headers=HEADERS).json()
    assert failed["connection_status"] == "FAILED"
    assert failed["metadata"] is None and failed["inference_ready"] is None and failed["inference_reasons"] == []
    assert failed["credential_state"] == "STORED"
    assert TOKEN not in json.dumps(failed)


def test_hostile_metadata_never_persisted_or_returned(setup, caplog):
    client, service, protector, calls = setup
    saved = create(client).json()
    fixture = metadata()
    fixture["identity"]["configured_model"] = TOKEN
    service.client = MetadataClient(lambda *_: httpx.MockTransport(lambda _: metadata_response(fixture)))
    response = client.post(f"{BASE}/{saved['id']}/connection-check", headers=HEADERS)
    assert response.status_code == 200 and response.json()["connection_error"]["code"] == "INVALID_METADATA"
    assert TOKEN not in response.text + str(response.headers) + caplog.text
    assert all(TOKEN.encode() not in p.read_bytes() for p in service.store.directory.iterdir() if p.is_file())


def test_main_idempotency_machinery_excludes_registry():
    assert main._idempotent_action(BASE) is None
    assert main._idempotent_action(BASE + "/connected-id/connection") is None
    assert main._idempotent_action(BASE + "/connected-id/connection-check") is None


@pytest.mark.asyncio
async def test_active_check_busy_and_stale_settlement(setup):
    _, service, protector, calls = setup
    row = service.create(CreateTarget(name="Harbor", endpoint_url="http://127.0.0.1:7310", connection_token=TOKEN))
    entered, release = asyncio.Event(), asyncio.Event()
    class HeldClient:
        async def check(self, *args):
            entered.set()
            await release.wait()
            from secmate_api.connected_target_contracts import Metadata
            return Metadata.model_validate(metadata())
    service.client = HeldClient()
    task = asyncio.create_task(service.check(row.id))
    await entered.wait()
    try:
        with pytest.raises(RegistryError) as failure:
            await service.check(row.id)
        assert failure.value.code == "CONNECTION_CHECK_BUSY"
        service.replace(row.id, ReplaceConnection(expected_connection_revision=1, connection_token="replacement-token"))
    finally:
        release.set()
    with pytest.raises(RegistryError) as failure:
        await task
    assert failure.value.code == "CONNECTION_CHANGED"
    assert service.project(service.get(row.id)).metadata is None
    assert protector.unprotect_calls == 1
    assert not service.active


class HeldResolver:
    def __init__(self):
        self.pending = None
        self.entered = asyncio.Event()
    async def resolve(self, host, port):
        self.pending = Future()
        self.entered.set()
        return await asyncio.shield(asyncio.wrap_future(self.pending))


@pytest.mark.asyncio
@pytest.mark.parametrize("cancel", [False, True])
async def test_residual_dns_timeout_cancel_busy_no_late_transmission(setup, cancel):
    _, service, protector, calls = setup
    service.policy = DestinationPolicy('["https://agent.example.invalid"]')
    row = service.create(CreateTarget(name="Harbor", endpoint_url="https://agent.example.invalid", connection_token=TOKEN))
    resolver = HeldResolver()
    service.resolver = resolver
    service.deadline = 0.03
    task = asyncio.create_task(service.check(row.id))
    await resolver.entered.wait()
    if cancel:
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    else:
        result = await task
        assert result.connection_error.code == "CONNECTION_TIMEOUT"
    assert not resolver.pending.done()
    with pytest.raises(RegistryError) as failure:
        await service.check(row.id)
    assert failure.value.code == "CONNECTION_CHECK_BUSY"
    service.replace(row.id, ReplaceConnection(expected_connection_revision=1, connection_token="replacement-token"))
    resolver.pending.set_result(("8.8.8.8",))
    await asyncio.shield(asyncio.wrap_future(resolver.pending))
    assert protector.unprotect_calls == 0 and calls == []
    assert service.project(service.get(row.id)).connection_status == "NOT_CHECKED"


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["revision", "policy"])
async def test_dns_current_check_before_decryption(setup, change):
    _, service, protector, calls = setup
    service.policy = DestinationPolicy('["https://agent.example.invalid"]')
    row = service.create(CreateTarget(name="Harbor", endpoint_url="https://agent.example.invalid", connection_token=TOKEN))
    resolver = HeldResolver()
    service.resolver = resolver
    task = asyncio.create_task(service.check(row.id))
    await resolver.entered.wait()
    if change == "revision":
        service.replace(row.id, ReplaceConnection(expected_connection_revision=1, connection_token="replacement-token"))
    else:
        service.policy = DestinationPolicy("[]")
    resolver.pending.set_result(("8.8.8.8",))
    with pytest.raises(RegistryError) as failure:
        await task
    assert failure.value.code == "CONNECTION_CHANGED"
    assert protector.unprotect_calls == 0 and calls == []


def test_execution_admission_unchanged(setup):
    from pydantic import ValidationError
    from secmate_api.contracts import DeepTeamRunRequest, ChatMateRunRequest
    _, service, _, _ = setup
    row = service.create(CreateTarget(name="Harbor", endpoint_url="http://127.0.0.1:7310", connection_token=TOKEN))
    with pytest.raises(ValidationError):
        DeepTeamRunRequest.model_validate({"target_profile_id": row.id})
    with pytest.raises(ValidationError):
        ChatMateRunRequest.model_validate({"authorization_attested": True, "target_id": row.id})
    response = TestClient(main.app).post("/api/v1/deepteam-runs", headers=HEADERS, json={"target_profile_id": row.id})
    assert response.status_code == 422
