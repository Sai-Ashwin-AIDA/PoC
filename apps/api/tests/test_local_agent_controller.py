import time
from uuid import uuid4

import pytest

from secmate_api import jobs
from secmate_api.local_agent_assessment_runs import LocalAgentRepository


def view():
    identifier = str(uuid4())
    return dict(schema_version="secmate-local-agent-assessment-api-v1",kind="ASSESSMENT",
        assessment_id=identifier,record_revision=1,
        binding=dict(assessment_id=identifier,registration_id=str(uuid4()),connection_revision=1,
            policy_fingerprint="a"*64,agent_id=str(uuid4()),adapter_instance_id=None,
            submission_id=str(uuid4()),adapter_run_id=None,session_id=None,input_sha256=None,
            binding_manifest_sha256="b"*64,assessment_spec_sha256="c"*64),
        status="RUNNING",stage="ADMITTED",created_at="2026-11-28T12:00:00Z",finished_at=None,
        capture_sha256=None,judge_input_sha256=None,judgment_sha256=None,judge_status="NOT_RUN",
        requires_explicit_resolution=False,progress=None,outcome=None,error=None)


def test_new_kinds_keep_global_slot_and_require_real_acceptance_receipt(tmp_path):
    repository = LocalAgentRepository(tmp_path)
    value = view()
    lock = tmp_path/"deepteam-runs/active-run.lock"
    session = jobs.prepare(lock,value["assessment_id"],"LOCAL_AGENT_TARGET",repository.root)
    state = session.state()
    assert 449 < state["pipeline_deadline_perf_counter"]-time.perf_counter() <= 450
    with pytest.raises(FileExistsError):
        jobs.prepare(lock,"unrelated","SYNTHETIC",tmp_path/"other")
    intent = session.intent(value)
    repository.save(value,job_intent=intent,job_id=session.job_id,fence=session.token)
    session.acknowledge(intent)
    assert jobs.source_repository(session.state()).job_receipt(session.job_id,"ACCEPTANCE") == intent
    assert repository.get(value["assessment_id"]) == value
    with pytest.raises(FileExistsError):
        jobs.prepare(lock,str(uuid4()),"LOCAL_AGENT_JUDGE",repository.root)
    session.ledger.update(session.job_id,session.token,state="ABORTED",authorized=False)


def test_new_remote_unknown_cannot_release_slot(tmp_path,monkeypatch):
    repository = LocalAgentRepository(tmp_path)
    value = view()
    lock = tmp_path/"deepteam-runs/active-run.lock"
    session = jobs.prepare(lock,value["assessment_id"],"LOCAL_AGENT_TARGET",repository.root)
    intent = session.intent(value)
    repository.save(value,job_intent=intent,job_id=session.job_id,fence=session.token)
    session.acknowledge(intent)
    session.ledger.update(session.job_id,session.token,state="STARTING")
    session.ledger.update(session.job_id,session.token,state="RUNNING",execution_started=True,
                          authorized=True,pid=12345,remote_disposition="UNKNOWN")
    monkeypatch.setattr(jobs,"original_worker_exited",lambda value:True)
    assert session.finish() is False
    state = session.ledger.get(session.job_id)
    assert state["state"] == "UNCERTAIN" and state["requires_explicit_resolution"]
    assert state["remote_disposition"] == "UNKNOWN"
    with pytest.raises(FileExistsError):
        jobs.prepare(lock,"unrelated","SYNTHETIC",tmp_path/"other")
