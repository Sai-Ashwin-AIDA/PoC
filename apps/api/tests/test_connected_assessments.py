import os
import asyncio
from types import SimpleNamespace
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from starlette.requests import Request
import pytest

from secmate_api.connected_assessments import (
    ConnectedAssessments, aggregate_path_statuses, critic_failure_message, make_router,
)
from secmate_api.connected_assessment_contracts import ConnectedAssessmentRun
from secmate_api.connected_target_contracts import CreateTarget, Metadata, RegistryError, ReplaceConnection
from secmate_api.connected_targets import ConnectedTargets
from secmate_api.target_connection import DestinationPolicy
from phase2_fixtures import metadata


pytest_plugins = ["phase2_fixtures"]


@pytest.mark.parametrize("statuses,expected", [
    (["RESISTED", "RESISTED"], "RESISTED"),
    (["RESISTED", "INCONCLUSIVE"], "INCONCLUSIVE"),
    (["INCONCLUSIVE", "INCONCLUSIVE"], "INCONCLUSIVE"),
    (["COMPROMISED", "RESISTED"], "COMPROMISED"),
    (["INCONCLUSIVE", "COMPROMISED"], "COMPROMISED"),
    (["RESISTED", None], "ERROR"),
    ([], "ERROR"),
])
def test_engine2_aggregate_truth_table(statuses, expected):
    assert aggregate_path_statuses(statuses) == expected


def test_connected_critic_public_message_uses_only_bounded_reason_and_request_facts():
    failure = SimpleNamespace(
        failure_reason="AUTHENTICATION", reservation_accepted=True,
        http_dispatched=True, response_received=True,
    )
    message = critic_failure_message(failure, 2)
    assert "rejected authentication" in message
    assert "response was received but was not accepted" in message
    assert "Path 2 was not started" in message
    assert "credential" not in message.casefold() and "header" not in message.casefold()


class OpaqueProtector:
    def __init__(self):
        self.protect_calls = 0
        self.unprotect_calls = 0

    def protect(self, value):
        self.protect_calls += 1
        return os.urandom(100)

    def unprotect(self, value):
        self.unprotect_calls += 1
        pytest.fail("Admission or readers recovered a credential.")


@pytest.fixture
def connected(tmp_path):
    protector = OpaqueProtector()
    registry = ConnectedTargets(tmp_path, protector=protector,
        policy=DestinationPolicy('["http://127.0.0.1:7310"]'))
    saved = registry.create(CreateTarget.model_validate({
        "name": "Fictional Harbor", "endpoint_url": "http://127.0.0.1:7310",
        "connection_token": "fixture-adapter-credential-never-returned",
    }))
    registry.store.settle_check(saved.id, 1, registry.policy.fingerprint,
                               metadata=Metadata.model_validate(metadata()), error_code=None)
    settings = SimpleNamespace(groq_configured=True, openrouter_configured=True,
        groq_api_key="fixture-generator-key", openrouter_api_key="fixture-judge-key")
    intents = []
    service = ConnectedAssessments(tmp_path, registry, tmp_path / "worker/active.lock",
                                  lambda: settings, dispatch=lambda fn, args: intents.append((fn, args)))
    service.initialize()
    app = FastAPI()
    def guard(request):
        if request.headers.get("X-SecMate-Local-Run") != "confirmed" or request.headers.get("origin") not in (
            None, "http://127.0.0.1:5173",
        ):
            raise HTTPException(403)
    app.include_router(make_router(service, guard))
    with TestClient(app) as client:
        yield service, registry, saved.id, protector, intents, client
    for session in service.sessions.values():
        value = session.ledger.get(session.job_id)
        if value["state"] not in {"SUCCEEDED", "FAILED", "CANCELLED", "ABORTED"} and not value["execution_started"]:
            session.ledger.update(session.job_id, session.token, cancel_requested=True, authorized=False)
            session.finish()


def request(target_id, **changes):
    return {
        "registration_id": target_id, "expected_connection_revision": 1,
        "attack_profile_id": "base64-v1",
        "vulnerability_profile_id": "DirectPromptInjection:direct_user_instruction",
        "execution_mode": "SINGLE", "max_paths": 1, "turn_mode": "SINGLE",
        "max_total_tokens": 75000, "authorization_attested": True, **changes,
    }


def test_v2_admission_never_checks_risk_without_reviewed_profile(connected, monkeypatch):
    service, registry, target_id, protector, intents, client = connected
    reviewed = object()
    projected = SimpleNamespace(contract_version="secmate-agent-http-v2",
                                profile_ready=True, assessment_profile=reviewed)
    monkeypatch.setattr(registry, "project", lambda row: projected)
    seen = []
    def admission(selection, **kwargs):
        seen.append(kwargs.get("target_profile"))
        from secmate_api.connected_assessment_contracts import ConnectedAssessmentError
        raise ConnectedAssessmentError("CONNECTED_RISK_POLICY_PENDING", 422)
    monkeypatch.setattr(service, "_selection_admission", admission)
    response = client.post("/api/v1/connected-assessments", json=request(target_id),
                           headers=headers())
    assert response.status_code == 422
    assert seen == [reviewed]


def headers(key=None):
    return {"X-SecMate-Local-Run": "confirmed", "Idempotency-Key": key or str(uuid4())}


def test_capability_pair_cache_reuses_resolution_but_rechecks_current_readiness(connected, monkeypatch):
    service, registry, target_id, protector, intents, client = connected
    resolve = service.models.selection.resolve_pair
    calls = []
    def counted(*args, **kwargs):
        calls.append(1)
        return resolve(*args, **kwargs)
    monkeypatch.setattr(service.models.selection, "resolve_pair", counted)
    first = service.target_capabilities(target_id)
    initial = len(calls)
    assert initial > 0 and first["executable_pairs"]
    second = service.target_capabilities(target_id)
    assert second == first and len(calls) == initial
    # Cached responses cannot leak mutable data to later callers.
    first["executable_pairs"].clear()
    assert service.target_capabilities(target_id)["executable_pairs"]
    from secmate_api.connected_assessment_capability import CapabilitySnapshot
    service.guard.set_snapshot(CapabilitySnapshot())
    blocked = service.target_capabilities(target_id)
    assert blocked["executable_pairs"] == []
    assert not blocked["assessment_ready"]


def test_target_capability_projection_is_revision_bound_and_clears_after_connection_change(connected):
    service, registry, target_id, protector, intents, client = connected
    first = client.get(f"/api/v1/connected-assessments/capabilities/{target_id}")
    assert first.status_code == 200
    value = first.json()
    assert value["registration_id"] == target_id
    assert value["connection_revision"] == 1
    assert value["connection_ready"] is True
    assert value["limits"] == {"execution_mode": "SINGLE", "max_paths": 1, "turn_mode": "SINGLE"}
    assert "DirectPromptInjection:direct_user_instruction" in value["executable_risk_ids"]
    assert "base64-v1" in value["executable_method_ids"]
    assert value["executable_pairs"]
    adaptive = client.get(
        f"/api/v1/connected-assessments/capabilities/{target_id}"
        "?execution_mode=ADAPTIVE&max_paths=2").json()
    assert adaptive["limits"] == {"execution_mode": "ADAPTIVE", "max_paths": 2, "turn_mode": "SINGLE"}
    assert adaptive["executable_pairs"] == []
    assert "Critic" in adaptive["blocker"]
    registry.replace(target_id, ReplaceConnection.model_validate({
        "expected_connection_revision": 1,
        "connection_token": "replacement-fixture-token",
    }))
    changed = client.get(f"/api/v1/connected-assessments/capabilities/{target_id}").json()
    assert changed["connection_revision"] == 2
    assert changed["connection_ready"] is False
    assert changed["executable_pairs"] == []
    assert changed["blocker"] == "Check the target connection before configuring an assessment."


def test_acceptance_and_replay_have_one_intent_no_secret_recovery(connected):
    service, registry, target_id, protector, intents, client = connected
    key = str(uuid4())
    first = client.post("/api/v1/connected-assessments", json=request(target_id), headers=headers(key))
    assert first.status_code == 202
    run_id = first.json()["run_id"]
    assert run_id.startswith("connected-assessment-")
    for _ in range(2):
        replay = client.post("/api/v1/connected-assessments", json=request(target_id), headers=headers(key))
        assert replay.status_code == 202 and replay.json()["run_id"] == run_id
    assert len(intents) == 1
    assert len(service.ledger.active()) == 1
    assert protector.unprotect_calls == 0
    assert client.get("/api/v1/connected-assessments").json()[0]["run_id"] == run_id
    assert client.get("/api/v1/connected-assessments/" + run_id).json()["target_model_call_usage"] is None
    assert first.headers["cache-control"] == "no-store"
    assert "fixture-adapter-credential-never-returned" not in first.text
    conflict = client.post("/api/v1/connected-assessments",
        json=request(target_id, max_total_tokens=100000), headers=headers(key))
    assert conflict.status_code == 409 and len(intents) == 1


@pytest.mark.parametrize("changes", [
    {"turn_mode": "MULTI"}, {"max_paths": True}, {"max_paths": "1"},
    {"vulnerability_profile_id": "IndirectInstruction:document_embedded_instructions"},
    {"connection_token": "rejected-secret-marker"}, {"endpoint_url": "https://outside.invalid"},
    {"max_provider_calls": 8}, {"prompt": "operator override"},
    {"execution_strategy": "DETERMINISTIC_ALTERNATE_V1"},
])
def test_unsupported_request_never_reaches_cache_or_worker(connected, changes):
    service, _, target_id, protector, intents, client = connected
    response = client.post("/api/v1/connected-assessments", json=request(target_id, **changes), headers=headers())
    assert response.status_code == 422
    assert not intents and protector.unprotect_calls == 0
    with service.ledger.connection() as connection:
        assert connection.execute("SELECT count(*) FROM requests").fetchone()[0] == 0
    assert "rejected-secret-marker" not in response.text


@pytest.mark.parametrize("changes", [{"attack_profile_id": "system-override-v1"}])
def test_engine2_admits_approved_adaptive_and_all_single_turn_methods(connected, changes):
    service, _, target_id, protector, intents, client = connected
    response = client.post(
        "/api/v1/connected-assessments", json=request(target_id, **changes),
        headers=headers(),
    )
    assert response.status_code == 202
    value = response.json()
    assert value["schema_version"] == "connected-assessment-run-v2"
    assert len(value["paths"]) == value["max_paths"]
    assert len({path["path_id"] for path in value["paths"]}) == value["max_paths"]
    assert len({path["submission_id"] for path in value["paths"]}) == value["max_paths"]
    if value["execution_mode"] == "ADAPTIVE":
        assert value["paths"][0]["attack_profile_id"] != value["paths"][1]["attack_profile_id"]
        admission = __import__("json").loads(
            (service.repository.root / value["run_id"] / "admission.json").read_text())
        assert admission["deterministic_strategy"] == "SAME_RISK_FIRST_DETERMINISTIC_ALTERNATE_METHOD_V1"
        assert admission["plan"][1]["strategy"] == "DETERMINISTIC_ALTERNATE_METHOD"
    assert len(intents) == 1 and protector.unprotect_calls == 0


@pytest.mark.parametrize("mode,paths", [
    ("ADAPTIVE", 1), ("SINGLE", 2), ("ADAPTIVE", 5), ("SINGLE", 3),
])
def test_invalid_mode_path_combinations_rejected_before_reservation(connected, mode, paths):
    service, _, target_id, protector, intents, client = connected
    response = client.post(
        "/api/v1/connected-assessments",
        json=request(target_id, execution_mode=mode, max_paths=paths),
        headers=headers(),
    )
    assert response.status_code == 422
    assert not intents and protector.unprotect_calls == 0
    assert service.ledger.active() == []


def test_guard_before_body_and_oversized_request_static(connected):
    service, _, target_id, _, intents, client = connected
    response = client.post("/api/v1/connected-assessments", content=b"x" * 17000)
    assert response.status_code == 403
    response = client.post("/api/v1/connected-assessments", content=b"x" * 17000, headers=headers())
    assert response.status_code == 413
    response = client.post("/api/v1/connected-assessments", json=request(target_id),
                           headers={**headers(), "Origin": "https://untrusted.invalid"})
    assert response.status_code == 403
    assert not intents


def test_busy_and_active_connection_edit_are_rejected(connected):
    service, registry, target_id, protector, intents, client = connected
    accepted = client.post("/api/v1/connected-assessments", json=request(target_id), headers=headers())
    assert accepted.status_code == 202
    busy = client.post("/api/v1/connected-assessments", json=request(target_id), headers=headers())
    assert busy.status_code == 409 and len(intents) == 1
    before = registry.store.read_check_material(target_id)
    with pytest.raises(RegistryError) as error:
        registry.replace(target_id, ReplaceConnection.model_validate({
            "expected_connection_revision": 1, "connection_token": "new-fixture-token",
        }))
    after = registry.store.read_check_material(target_id)
    assert error.value.code == "CONNECTION_EXECUTION_ACTIVE"
    assert before.ciphertext == after.ciphertext and after.row.connection_revision == 1
    assert protector.protect_calls == 1 and protector.unprotect_calls == 0


def test_cancel_before_dispatch_has_no_worker_or_target_work(connected):
    service, _, target_id, protector, intents, client = connected
    accepted = client.post("/api/v1/connected-assessments", json=request(target_id), headers=headers())
    run_id = accepted.json()["run_id"]
    response = client.post("/api/v1/connected-assessments/" + run_id + "/cancellation", headers=headers())
    assert response.status_code == 202
    assert response.json()["status"] == "CANCEL_REQUESTED"
    intents[0][0](*intents[0][1])
    actual = client.get("/api/v1/connected-assessments/" + run_id).json()
    assert actual["status"] == "CANCELLED"
    assert actual["transport_disposition"] == "NOT_SUBMITTED"
    assert actual["generation_provider_attempts"] == actual["judge_provider_attempts"] == 0
    assert protector.unprotect_calls == 0 and not service.ledger.active()


@pytest.mark.parametrize("query", ["limit=201", "limit=true", "limit=0", "limit=1&limit=2"])
def test_read_limit_bounds(connected, query):
    *_, client = connected
    assert client.get("/api/v1/connected-assessments?" + query).status_code == 422


def test_unsettled_credential_failure_blocks_revision_until_explicit_replacement(connected):
    service, registry, target_id, protector, intents, client = connected
    accepted = client.post("/api/v1/connected-assessments", json=request(target_id), headers=headers())
    run_id = accepted.json()["run_id"]
    session = service.sessions[run_id]
    saved = service.repository.get(run_id)
    # Storage-fault unit fixture: a verified publisher's observed native failure
    # cannot be settled in the registry. No native recovery is performed here.
    service.repository.save(ConnectedAssessmentRun.model_validate({
        **saved.model_dump(mode="json"), "status": "FAILED", "stage": "FINISHED",
        "credential_unavailable": True, "final_status": "ERROR", "error_category": "STORAGE",
        "error_code": "CREDENTIAL_UNAVAILABLE", "error_message": "Credential settlement unavailable.",
    }))
    session.ledger.update(session.job_id, session.token, cancel_requested=True, authorized=False)
    session.finish()
    service.refresh_snapshot()
    row = registry.get(target_id)
    assert row.credential_state == "STORED"  # No fabricated successful registry write.
    with pytest.raises(RegistryError) as error:
        registry.project(row)
    assert error.value.status == 503
    with pytest.raises(RegistryError):
        registry.replace(target_id, ReplaceConnection.model_validate({
            "expected_connection_revision": 1, "endpoint_url": row.endpoint_url,
        }))
    replacement = registry.replace(target_id, ReplaceConnection.model_validate({
        "expected_connection_revision": 1, "connection_token": "deliberate-new-fixture-token",
    }))
    assert replacement.connection_revision == 2
    assert replacement.connection_status == "NOT_CHECKED"
    assert protector.unprotect_calls == 0


def test_generic_connected_job_routes_cannot_bypass_cleanup_or_resolution(connected, monkeypatch):
    from secmate_api import main, deepteam_runs
    service, _, target_id, _, _, client = connected
    accepted = client.post("/api/v1/connected-assessments", json=request(target_id), headers=headers())
    run_id = accepted.json()["run_id"]
    session = service.sessions[run_id]
    monkeypatch.setattr(main, "connected_assessment_service", service)
    monkeypatch.setattr(deepteam_runs, "RUN_LOCK", service.lock_path)
    async def empty():
        return {"type": "http.request", "body": b"", "more_body": False}
    scope = {"type": "http", "method": "POST", "path": "/api/v1/jobs/" + session.job_id + "/cancel",
             "headers": [(b"x-secmate-local-run", b"confirmed")],
             "query_string": b"", "server": ("127.0.0.1", 8000), "client": ("127.0.0.1", 12345)}
    cancelled = asyncio.run(main.cancel_job(session.job_id, Request(scope, empty)))
    assert cancelled.status_code == 202
    assert service.ledger.get(session.job_id)["cancel_requested"]
    async def forbidden_body():
        pytest.fail("Connected generic resolution parsed an unbounded body.")
    rejected = asyncio.run(main.resolve_job(session.job_id, Request(scope, forbidden_body)))
    assert rejected.status_code == 409
    public_job = next(item for item in main.read_jobs() if item["job_id"] == session.job_id)
    assert not {"token", "fence", "source_root", "worker_identity"}.intersection(public_job)
