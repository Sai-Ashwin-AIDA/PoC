"""Actual ready/PID/pipe/lease/completion gate; no inference or adapter listener."""

import json
import sys
import time

import pytest

from secmate_api import jobs
from secmate_api.local_agent_v2_execution import V2ExecutionOwner
from secmate_api.run_store import RunStore, digest


def accepted(tmp_path):
    ledger = jobs.JobLedger(tmp_path / "worker.lock")
    ledger.initialize_v2_ownership()
    public = {"selection": {"method": "base64-v1", "risk": "PromptLeakage:instructions"}}
    owner = V2ExecutionOwner(ledger, "campaign", "fence",
                             {"input_sha256": digest(public)}, active_seconds=450)
    value = ledger.prepare("campaign", "REGISTERED_V2_PATH", tmp_path / "receipts",
                           v2_owner=("campaign", "fence"))
    session = jobs.JobSession(ledger, value)
    payload = {"run_id": "campaign", "status": "QUEUED"}
    intent = session.intent(payload)
    RunStore(tmp_path / "receipts").save(payload, job_intent=intent)
    session.acknowledge(intent)
    path = tmp_path / "input.json"
    path.write_text(json.dumps(public), encoding="ascii")
    return owner, session, path


def test_managed_kind_cannot_bypass_global_owner(tmp_path):
    ledger = jobs.JobLedger(tmp_path / "worker.lock")
    ledger.initialize_v2_ownership()
    with pytest.raises(jobs.JobConflict):
        ledger.prepare("campaign", "REGISTERED_V2_PATH", tmp_path / "receipts")
    with pytest.raises(jobs.JobConflict):
        ledger.prepare("campaign", "REGISTERED_V2_PATH", tmp_path / "receipts",
                       v2_owner=("absent", "wrong"))
    assert ledger.active() == []


def test_actual_worker_gate_binds_frozen_input_private_pipe_and_completion(tmp_path):
    owner, session, path = accepted(tmp_path)
    script = r'''
import hashlib,json,os,sys
job_runtime = sys.modules["secmate_worker.job_runtime"]
value = job_runtime.job()
frame = json.loads(sys.stdin.buffer.readline(65536))
assert frame == {"job_id":value["job_id"], "token":value["token"],
                 "worker_pid":os.getpid(), "worker_identity":job_runtime.identity(),
                 "frozen_sha256":value["v2_frozen_sha256"],
                 "v2_campaign_id":value["v2_campaign_id"], "v2_fence":value["v2_fence"]}
job_runtime.bind_registered_v2_private(frame)
public = json.loads(job_runtime.read_frozen(sys.argv[sys.argv.index("--input")+1]))
assert public["selection"]["method"] == "base64-v1"
job_runtime.require_permission("TARGET_SUBMIT")
'''

    def handoff(state, stream):
        frame = {key: state[key] for key in (
            "job_id", "token", "worker_pid", "worker_identity", "v2_campaign_id", "v2_fence")}
        frame["frozen_sha256"] = state["v2_frozen_sha256"]
        stream.write(json.dumps(frame).encode("ascii") + b"\n")
        stream.flush()

    try:
        process = session.launch([sys.executable, "-c", script, "--input", str(path)],
                                 private_handoff=handoff)
        process.communicate(timeout=30)
        assert process.returncode == 0
        assert session.state()["worker_completion"]
        session.completion()
        assert session.ledger.has_v2_ownership()
        payload = {"run_id": "campaign", "status": "COMPLETED"}
        intent = session.intent(payload)
        RunStore(tmp_path / "receipts").save(payload, job_intent=intent)
        session.acknowledge(intent)
        session.ledger.update(session.job_id, session.token, remote_disposition="SETTLED")
        assert session.finish()
        # Finishing a managed stage does not release its parent/global owner.
        assert session.ledger.has_v2_ownership()
        owner.check()
    finally:
        session.terminate()
        session.finish()


def test_private_handoff_is_mandatory_and_unknown_cannot_dispatch(tmp_path):
    owner, session, path = accepted(tmp_path)
    try:
        with pytest.raises(jobs.RunStoreError, match="private handoff"):
            session.launch([sys.executable, "-c", "raise AssertionError('never')"])
        owner.unknown()
        with pytest.raises(jobs.JobConflict):
            session.ledger.prepare("replacement", "REGISTERED_V2_PATH", tmp_path / "other",
                                   v2_owner=("campaign", "fence"))
    finally:
        session.finish()


def test_live_worker_loses_permission_when_parent_hold_becomes_unknown(tmp_path):
    owner, session, path = accepted(tmp_path)
    script = r'''
import json,sys,time
from pathlib import Path
frame = json.loads(sys.stdin.buffer.readline(65536))
Path(sys.argv[sys.argv.index("--output")+1]).write_text("entered")
time.sleep(60)
raise AssertionError("Revoked worker must never resume.")
'''

    def handoff(state, stream):
        stream.write(b'{"fictional":"private-frame"}\n')
        stream.flush()

    try:
        child = session.launch([sys.executable, "-c", script,
                                "--input", str(path), "--output", str(tmp_path / "entered.json")],
                               private_handoff=handoff)
        entered = session.directory / "results/entered.json"
        end = time.perf_counter() + 10
        while not entered.exists() and time.perf_counter() < end:
            time.sleep(0.01)
        assert entered.exists()
        owner.unknown()
        child.communicate(timeout=10)
        assert child.returncode != 0
        assert not session.ledger.get(session.job_id).get("worker_completion")
        assert not session.finish()
        assert session.ledger.has_v2_ownership()
        assert session.ledger.get(session.job_id)["state"] == "UNCERTAIN"
        with pytest.raises(jobs.JobConflict):
            session.ledger.prepare("replacement", "REGISTERED_V2_PATH", tmp_path / "other",
                                   v2_owner=("campaign", "fence"))
    finally:
        session.terminate()
        session.finish()
