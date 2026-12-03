import hashlib
import json
import os
import sqlite3

import pytest

from secmate_worker import job_runtime as runtime


ID = "11111111-1111-4111-8111-111111111111"
RUN = "22222222-2222-4222-8222-222222222222"


@pytest.fixture
def gate(monkeypatch):
    value = {
        "job_id": "job-cleanup", "run_id": "connected-assessment-" + ID,
        "kind": "CONNECTED_TARGET", "token": 1, "state": "RUNNING",
        "authorized": True, "cancel_requested": False, "worker_pid": os.getpid(),
        "worker_identity": "worker-test", "lease_monotonic_until": 130,
        "lease_clock": "perf_counter", "pipeline_deadline_perf_counter": 580.0,
    }
    monkeypatch.setenv("SECMATE_JOB_ID", value["job_id"])
    monkeypatch.setenv("SECMATE_JOB_FENCE", "1")
    monkeypatch.setattr(runtime, "job", lambda: value)
    monkeypatch.setattr(runtime, "identity", lambda: "worker-test")
    monkeypatch.setattr(runtime.time, "perf_counter", lambda: 100.0)
    monkeypatch.setattr(runtime, "_connected_intent", None)
    monkeypatch.setattr(runtime, "_connected_target_run", RUN)
    monkeypatch.setattr(runtime, "_inputs", {})
    return value


@pytest.mark.parametrize("operation", ["PROVIDER", "TARGET_METADATA", "TARGET_SUBMIT"])
def test_cleanup_never_authorizes_generation_or_new_submission(gate, operation):
    gate.update(cancel_requested=True, cleanup_deadline_perf_counter=120.0)
    with pytest.raises(RuntimeError, match="operation denied"):
        runtime.require_permission(operation)


@pytest.mark.parametrize("operation", ["WATCHDOG", "CAPTURE", "CAPTURE_SEAL", "TARGET_POLL", "TARGET_CANCEL"])
def test_cleanup_only_fixed_owned_operations(gate, operation):
    gate.update(cancel_requested=True, cleanup_deadline_perf_counter=120.0)
    runtime.require_permission(operation, RUN if operation.startswith("TARGET_") else None)


@pytest.mark.parametrize("remote", [None, ID, "guessed-run"])
@pytest.mark.parametrize("operation", ["TARGET_POLL", "TARGET_CANCEL"])
def test_cleanup_wrong_or_unknown_run_denied(gate, operation, remote):
    gate.update(cancel_requested=True, cleanup_deadline_perf_counter=120.0)
    with pytest.raises(RuntimeError, match="exact owned"):
        runtime.require_permission(operation, remote)


@pytest.mark.parametrize("deadline", [100.0, 99.0, 121.0, float("inf")])
def test_cleanup_deadline_expired_or_extended_denies_even_watchdog(gate, deadline):
    gate.update(cancel_requested=True, cleanup_deadline_perf_counter=deadline)
    with pytest.raises(RuntimeError):
        runtime.require_permission("WATCHDOG")


@pytest.mark.parametrize("operation", ["PROVIDER", "WATCHDOG", "CAPTURE", "CAPTURE_SEAL", "TARGET_CANCEL"])
def test_judge_cancel_never_gains_target_cleanup(gate, operation):
    gate.update(kind="CONNECTED_JUDGE", cancel_requested=True, cleanup_deadline_perf_counter=120.0)
    with pytest.raises(RuntimeError):
        runtime.require_permission(operation, RUN)


@pytest.mark.parametrize("kind", ["SYNTHETIC", "GENERATION", "JUDGE", "CRITIC", "TARGET_SMOKE"])
def test_legacy_jobs_keep_immediate_cancel_revocation(gate, kind):
    gate.update(kind=kind, cancel_requested=True, cleanup_deadline_perf_counter=120.0)
    with pytest.raises(RuntimeError, match="revoked"):
        runtime.require_permission("WATCHDOG")


@pytest.mark.parametrize("version", ["connected-assessment-input-v1", "connected-assessment-input-v2"])
def test_bind_one_frozen_submission_and_racing_ack(gate, monkeypatch, version):
    monkeypatch.setattr(runtime, "_connected_target_run", None)
    monkeypatch.setattr(runtime, "_inputs", {"public": json.dumps({
        "schema_version": version,
        "run_id": gate["run_id"], "submission_id": ID,
    }).encode("ascii")})
    digest = hashlib.sha256(b"exact prompt").hexdigest()
    runtime.bind_connected_submission(ID, ID, digest)
    with pytest.raises(RuntimeError, match="unavailable"):
        runtime.bind_connected_submission(ID, ID, digest)
    # A received ack is evidence, not new-run permission. Retain it during cancel.
    gate.update(cancel_requested=True, cleanup_deadline_perf_counter=120.0)
    runtime.bind_connected_target_receipt({
        "adapter_instance_id": ID, "submission_id": ID,
        "request_sha256": digest, "run_id": RUN,
    })
    runtime.require_permission("TARGET_POLL", RUN)
    with pytest.raises(RuntimeError):
        runtime.require_permission("TARGET_SUBMIT")
    with pytest.raises(RuntimeError, match="binding mismatch"):
        runtime.bind_connected_target_receipt({
            "adapter_instance_id": ID, "submission_id": ID,
            "request_sha256": digest, "run_id": ID,
        })


def test_no_target_identity_without_frozen_matching_submission(gate, monkeypatch):
    monkeypatch.setattr(runtime, "_connected_target_run", None)
    with pytest.raises(RuntimeError, match="binding mismatch"):
        runtime.bind_connected_target_receipt({
            "adapter_instance_id": ID, "submission_id": ID,
            "request_sha256": "a" * 64, "run_id": RUN,
        })


@pytest.mark.parametrize("kind,deadline,allowed", [
    ("CONNECTED_TARGET", 120.0, True),
    ("CONNECTED_TARGET", 99.0, False),
    ("CONNECTED_JUDGE", 120.0, False),
    ("SYNTHETIC", 120.0, False),
])
def test_completion_seal_is_cleanup_scoped_not_cancel_success(gate, monkeypatch, tmp_path, kind, deadline, allowed):
    gate.update(kind=kind, cancel_requested=True, cleanup_deadline_perf_counter=deadline)
    database = tmp_path / "jobs.sqlite3"
    with sqlite3.connect(database) as connection:
        connection.execute("CREATE TABLE jobs(job_id TEXT, token INTEGER, state TEXT, payload TEXT)")
        connection.execute("INSERT INTO jobs VALUES(?,?,?,?)",
                           (gate["job_id"], 1, "RUNNING", json.dumps(gate)))
    monkeypatch.setenv("SECMATE_JOB_DB", str(database))
    marker = {"job_id": gate["job_id"], "token": 1, "files": {}, "returncode": 1}
    if allowed:
        runtime.seal_completion(marker)
        assert marker["connected_cleanup_only"] is True
        with sqlite3.connect(database) as connection:
            stored = json.loads(connection.execute("SELECT payload FROM jobs").fetchone()[0])
        assert stored["worker_completion"] is True
        assert stored["cancel_requested"] is True
        assert stored["state"] == "RUNNING"  # Not remote settlement/publication/release.
    else:
        with pytest.raises(RuntimeError, match="revoked"):
            runtime.seal_completion(marker)
