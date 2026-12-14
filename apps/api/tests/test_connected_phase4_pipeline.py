"""Connected admission and inert capability reads. Native pipeline is separate."""
from uuid import uuid4
import json

import pytest

from secmate_api import jobs, deepteam_catalog
from secmate_api.connected_assessment_contracts import ConnectedAssessmentError, StartConnectedAssessment, ConnectedAssessmentSelectionRequest
from test_connected_assessments import connected, headers, request


def test_entire_matrix_rejects_before_any_reservation_or_handoff(connected, monkeypatch):
    service, registry, target_id, protector, intents, _ = connected
    projection = service.capabilities()
    # The full snapshot has already passed the real API validator. Isolate the
    # exhaustive admission loop from repeated deserialization; freshness and
    # malformed-export rejection have independent endpoint tests below.
    monkeypatch.setattr(service, "capabilities", lambda: projection)
    def forbidden(*args, **kwargs):
        pytest.fail("Rejected pair crossed the admission side-effect boundary")
    # Admission now reads idempotency and the registration before applying its
    # reviewed-profile-aware policy. Reads are permitted; reservation/dispatch
    # must still be unreachable for every rejected legacy matrix pair.
    monkeypatch.setattr(jobs.RequestCache, "reserve", forbidden)
    monkeypatch.setattr(jobs, "prepare", forbidden)
    projected = registry.project(registry.get(target_id))
    monkeypatch.setattr(registry, "project", lambda row: projected)
    monkeypatch.setattr(service, "_handoff", forbidden)
    monkeypatch.setattr(service, "_launch", forbidden)
    monkeypatch.setattr(service, "_execute_judge", forbidden)
    counts = {"S": 0, "U": 0, "B": 0}
    for pair in projection.pairs:
        value = request(target_id, attack_profile_id=pair.attack_profile_id,
                        vulnerability_profile_id=pair.vulnerability_profile_id)
        counts[pair.disposition] += 1
        if pair.disposition == "S":
            admitted = service._selection_admission(StartConnectedAssessment.model_validate(value))
            assert admitted["plan"][0]["selection"]["attack_profile_id"] == pair.attack_profile_id
            assert admitted["plan"][0]["selection"]["vulnerability_profile_id"] == pair.vulnerability_profile_id
            assert admitted["plan"][0]["selection"]["assessment_spec_sha256"] == pair.assessment_spec_sha256
            assert admitted["worker_source_hashes"] == service.models.worker_hashes(2)
        else:
            with pytest.raises(ConnectedAssessmentError) as error:
                service.start(value, str(uuid4()))
            assert error.value.code == pair.reason_code
    assert counts == {"S": 176, "U": 2143, "B": 1056}
    assert not intents and protector.unprotect_calls == 0
    with service.ledger.connection() as db:
        assert db.execute("SELECT count(*) FROM requests").fetchone()[0] == 0
        assert db.execute("SELECT count(*) FROM jobs").fetchone()[0] == 0


def test_capability_get_never_exports_or_queries_ownership(connected, monkeypatch):
    service, _, _, protector, intents, client = connected
    def forbidden(*args, **kwargs):
        pytest.fail("Read-only capability route launched or queried execution")
    monkeypatch.setattr(deepteam_catalog, "get_deepteam_catalog", forbidden)
    monkeypatch.setattr(jobs.JobLedger, "active", forbidden)
    monkeypatch.setattr(jobs, "prepare", forbidden)
    result = client.get("/api/v1/connected-assessments/capabilities")
    assert result.status_code == 200
    assert result.headers["cache-control"] == "no-store"
    data = result.json()
    assert data["schema_version"] == "connected-assessment-capabilities-v1"
    assert len(data["pairs"]) == 3375 and data["synthetic"] is False
    assert not intents and protector.unprotect_calls == 0


@pytest.mark.parametrize("failure", ["missing", "stale", "incomplete"])
def test_missing_or_drifted_snapshot_has_no_get_or_start_fallback(connected, monkeypatch, failure):
    service, _, target_id, protector, intents, client = connected
    if failure == "missing":
        service.catalog_snapshot = None
    elif failure == "stale":
        service.catalog_snapshot.connected_compatibility["source_hashes"]["connected_selection.py"] = "0" * 64
    else:
        service.catalog_snapshot.connected_compatibility["pairs"].pop()
    def forbidden(*args, **kwargs):
        pytest.fail("Unavailable capabilities attempted export/reservation")
    monkeypatch.setattr(deepteam_catalog, "get_deepteam_catalog", forbidden)
    monkeypatch.setattr(jobs, "prepare", forbidden)
    response = client.get("/api/v1/connected-assessments/capabilities")
    assert response.status_code == 503 and response.json()["code"] == "CONNECTED_CATALOGUE_UNAVAILABLE"
    response = client.post("/api/v1/connected-assessments", json=request(target_id), headers=headers())
    assert response.status_code == 503 and not intents and protector.unprotect_calls == 0


@pytest.mark.parametrize("changes,code", [
    ({"attack_profile_id": "unavailable"}, "CONNECTED_SELECTION_INVALID"),
    ({"vulnerability_profile_id": "unavailable"}, "CONNECTED_SELECTION_INVALID"),
    ({"execution_mode": "ADAPTIVE", "max_paths": 1}, "INVALID_REQUEST"),
    ({"turn_mode": "MULTI"}, "CONNECTED_MODE_UNSUPPORTED"),
])
def test_rejection_codes_precede_reservation(connected, changes, code):
    service, _, target_id, protector, intents, client = connected
    response = client.post("/api/v1/connected-assessments", json=request(target_id, **changes), headers=headers())
    assert response.status_code == 422 and response.json()["code"] == code
    assert not intents and protector.unprotect_calls == 0


def test_frozen_admission_is_bound_before_launch(connected):
    service, _, target_id, protector, intents, client = connected
    response = client.post("/api/v1/connected-assessments", json=request(target_id), headers=headers())
    assert response.status_code == 202
    record = service.get(response.json()["run_id"])
    session = service.sessions[record.run_id]
    value = service._target_input(record, session)
    assert value.schema_version == "connected-assessment-input-v2"
    assert value.selection.attack_profile_id == record.attack_profile_id == "base64-v1"
    assert value.assessment_spec_sha256 == record.assessment_spec_sha256
    assert value.worker_source_hashes == service.models.worker_hashes(2)
    value.verify_sources()
    assert value.output_name == "phase4-" + record.run_id[21:].replace("-", "") + ".md"
    assert len(intents) == 1 and protector.unprotect_calls == 0


def test_changed_admission_cannot_reach_launch_or_handoff(connected, monkeypatch):
    service, _, target_id, protector, intents, client = connected
    response = client.post("/api/v1/connected-assessments", json=request(target_id), headers=headers())
    run_id = response.json()["run_id"]
    path = service.repository.root / run_id / "admission.json"
    data = json.loads(path.read_bytes())
    data["assessment_spec"]["target_purpose"] += " altered"
    service._write(path, data)
    def forbidden(*args, **kwargs):
        pytest.fail("Altered admission reached launch/handoff")
    monkeypatch.setattr(service, "_launch", forbidden)
    monkeypatch.setattr(service, "_handoff", forbidden)
    intents[0][0](*intents[0][1])
    result = service.get(run_id)
    assert result.status == "FAILED" and result.judge_provider_attempts == 0
    assert result.submission_attempted is False and protector.unprotect_calls == 0


def test_selection_envelope_rejects_invalid_engine2_path_combination():
    value = request("connected-11111111-1111-4111-8111-111111111111", execution_mode="ADAPTIVE", max_paths=1)
    with pytest.raises(ValueError):
        ConnectedAssessmentSelectionRequest.model_validate(value)
