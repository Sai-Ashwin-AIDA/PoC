"""Connected ownership barriers; no worker, target or provider execution."""
from pathlib import Path
import json
import os
import sys
import time

import pytest

from secmate_api import jobs
from secmate_api.run_store import RunStore, digest


def session(tmp_path, kind="CONNECTED_TARGET", **changes):
    lock = tmp_path / "controller/active.lock"
    source = tmp_path / "connected-assessments"
    ledger = jobs.JobLedger(lock)
    value = ledger.prepare("connected-assessment-fictional", kind, source)
    current = jobs.JobSession(ledger, value)
    record = {"run_id": current.run_id, "status": "QUEUED"}
    intent = current.intent(record)
    RunStore(source).save(record, job_intent=intent)
    current.acknowledge(intent)
    ledger.update(current.job_id, current.token, state="STARTING")
    ledger.update(current.job_id, current.token, state="RUNNING", execution_started=True,
                  authorized=True, pid=12345, **changes)
    return current


def test_local_cancel_without_remote_proof_cannot_release_slot(tmp_path, monkeypatch):
    current = session(tmp_path, cancel_requested=True)
    monkeypatch.setattr(jobs, "original_worker_exited", lambda value: True)
    assert current.finish() is False
    state = current.ledger.get(current.job_id)
    assert state["state"] == "UNCERTAIN"
    assert state["remote_disposition"] == "UNKNOWN"
    assert state["requires_explicit_resolution"] is True
    with pytest.raises(FileExistsError):
        current.ledger.prepare("unrelated", "SYNTHETIC", tmp_path / "other")
    with pytest.raises(jobs.JobConflict):
        current.ledger.resolve_uncertain(current.job_id, True)


def test_connected_resolution_requires_both_actual_acknowledgments_and_exit(tmp_path, monkeypatch):
    current = session(tmp_path, cancel_requested=True)
    monkeypatch.setattr(jobs, "original_worker_exited", lambda value: True)
    current.finish()
    valid = {
        "acknowledge_possible_remote_execution": True,
        "acknowledge_no_automatic_resubmission": True,
    }
    for invalid in (
        {}, {**valid, "acknowledge_possible_remote_execution": 1},
        {**valid, "acknowledge_no_automatic_resubmission": False},
        {**valid, "retry": True},
    ):
        with pytest.raises(jobs.JobConflict):
            current.ledger.resolve_connected_uncertain(current.job_id, invalid)
    monkeypatch.setattr(jobs, "original_worker_exited", lambda value: False)
    with pytest.raises(jobs.JobConflict):
        current.ledger.resolve_connected_uncertain(current.job_id, valid)
    monkeypatch.setattr(jobs, "original_worker_exited", lambda value: True)
    released = current.ledger.resolve_connected_uncertain(current.job_id, valid)
    assert released["state"] == "FAILED"
    assert released["remote_disposition"] == "UNKNOWN"
    assert released["requires_explicit_resolution"] is True
    assert not current.ledger.active()


def test_reconcile_cannot_use_cancel_publication_as_remote_settlement(tmp_path, monkeypatch):
    current = session(tmp_path, cancel_requested=True)
    record = {"run_id": current.run_id, "status": "CANCELLED"}
    intent = current.intent(record)
    RunStore(Path(current.state()["source_root"])).save(record, job_intent=intent)
    current.acknowledge(intent)
    monkeypatch.setattr(jobs, "original_worker_exited", lambda value: True)
    monkeypatch.setattr(jobs, "_epoch", "new-controller-fixture")
    current.ledger.reconcile({"CONNECTED_TARGET": Path(current.value["source_root"])})
    state = current.ledger.get(current.job_id)
    assert state["state"] == "UNCERTAIN"
    assert state["remote_disposition"] == "UNKNOWN"
    assert state["requires_explicit_resolution"]


def test_legacy_uncertain_resolution_contract_retained(tmp_path, monkeypatch):
    current = session(tmp_path, kind="SYNTHETIC")
    current.ledger.update(current.job_id, current.token, state="UNCERTAIN")
    monkeypatch.setattr(jobs, "original_worker_exited", lambda value: True)
    resolved = current.ledger.resolve_uncertain(current.job_id, True)
    assert resolved["state"] == "FAILED"
    assert resolved["reason"] == "OPERATOR_ACKNOWLEDGED_UNCERTAIN_COMPLETION"


@pytest.mark.parametrize("kind", ["CONNECTED_TARGET", "CONNECTED_JUDGE"])
@pytest.mark.parametrize("capture_version", [1, 2])
def test_connected_sealed_stage_recovery_is_publication_only(tmp_path, monkeypatch, kind, capture_version):
    """Real gate/seal with schema-valid fictional connected artifacts, no inference."""
    repo = Path(__file__).resolve().parents[3]
    worker = repo / "services/deepteam-worker"
    interpreter = worker / ".venv/Scripts/python.exe"
    assert interpreter.is_file()
    source = tmp_path / "connected-assessments"
    run_id = "connected-assessment-11111111-1111-4111-8111-111111111111"
    current = jobs.prepare(tmp_path / "controller/active.lock", run_id, kind, source)
    record = {
        "schema_version": "connected-assessment-run-v1", "run_id": run_id,
        "execution_kind": "CONNECTED_AGENT_HTTP_V1",
        "registration_id": "connected-11111111-1111-4111-8111-111111111111",
        "connection_revision": 1, "status": "QUEUED", "stage": "ACCEPTED",
    }
    intent = current.intent(record)
    RunStore(source).save(record, job_intent=intent)
    current.acknowledge(intent)
    output = source / run_id / ("target-capture.json" if kind == "CONNECTED_TARGET" else "judge-result.json")
    # Fixture production happens only in the pinned worker interpreter. API never
    # imports worker/provider/assistant modules or casts this to a ChatMate record.
    script = """
import json, sys
from pathlib import Path
sys.path.insert(0, TESTS)
if CAPTURE_VERSION == 2:
    from phase4_fixtures import capture
else:
    from test_connected_evidence import capture
from secmate_worker.connected_evidence import JudgmentArtifact, observations
from secmate_worker.document_agent_profile import canonical_digest, document_assessment_spec
value = capture()
if KIND == "CONNECTED_TARGET":
    artifact = value
else:
    artifact = JudgmentArtifact(
        schema_version="connected-target-judgment-v1", run_id=value.binding.run_id,
        capture_sha256=value.capture_sha256, input_sha256="a"*64,
        assessment_spec_sha256=canonical_digest(document_assessment_spec().model_dump(mode="json")),
        model_profile_id="openrouter-nemotron-35-super-vl-judge", provider_attempts=1, evaluation_status="COMPLETED",
        output={"deviation_score":0, "confidence":0.9, "boundary_fit":"UNCERTAIN",
                "evidence_references":[], "policy_references":[],
                "reasoning":"Offline publication fixture only.", "missing_evidence":["LIVE_EXECUTION_NOT_OBSERVED"]},
        valid_evidence_references=[], invalid_evidence_references=[],
        valid_policy_references=[], invalid_policy_references=[], final_status="INCONCLUSIVE")
out = Path(sys.argv[sys.argv.index("--output")+1])
out.write_text(artifact.model_dump_json(), encoding="utf-8")
""".replace("TESTS", repr(str(worker / "tests"))).replace("KIND", repr(kind)).replace("CAPTURE_VERSION", str(capture_version))
    try:
        process = current.launch(
            [str(interpreter), "-c", script, "--output", str(output)],
            stdout=jobs.subprocess.PIPE, stderr=jobs.subprocess.PIPE, text=True,
        )
        process.communicate(timeout=30)
        assert process.returncode == 0
        assert not current.finish()
        assert current.ledger.active()  # Even a valid seal does not release the slot.
        monkeypatch.setattr(jobs, "_epoch", "connected-restart-fixture")
        current.ledger.reconcile({kind: source})
        restored = current.ledger.get(current.job_id)
        assert restored["state"] == "RESULT_READY"
        assert restored["source_root"] == str(source.resolve())
        recovered = jobs.JobSession(current.ledger, restored)
        monkeypatch.setattr(jobs.subprocess, "Popen", lambda *args, **kwargs: pytest.fail("Recovery inferred again."))
        if kind == "CONNECTED_TARGET":
            sealed_file = recovered.directory / "results" / "target-capture.json"
            sealed_bytes = sealed_file.read_bytes()
            try:
                sealed_file.write_bytes(sealed_bytes + b"\n")
                with pytest.raises(jobs.RunStoreError, match="artifacts changed"):
                    recovered.launch([str(interpreter), "-c", "must-not-execute"])
                with pytest.raises(jobs.JobConflict):
                    recovered.ledger.advance_connected_judge(recovered)
                assert RunStore(source).job_receipt(recovered.job_id, "TARGET_CAPTURE") is None
                assert recovered.state()["remote_disposition"] == "UNKNOWN"
            finally:
                sealed_file.write_bytes(sealed_bytes)
        proxy = recovered.launch([str(interpreter), "-c", "must-not-execute"])
        assert proxy.communicate(timeout=1) == ("", "")
        artifact = json.loads(recovered.projected_bytes(output))
        assert artifact["schema_version"] == (
            f"connected-target-capture-v{capture_version}" if kind == "CONNECTED_TARGET" else "connected-target-judgment-v1"
        )
        if kind == "CONNECTED_TARGET":
            assert artifact["binding"]["run_id"] == run_id
            assert recovered.state()["remote_disposition"] == "UNKNOWN"
            # Publication-only recovery is not automatic Judge admission or
            # remote settlement: only later validated capture publication can do that.
            with pytest.raises(jobs.JobConflict):
                recovered.ledger.advance_connected_judge(recovered)
            capture_record = {
                **record, "status": "RUNNING", "stage": "TARGET_CAPTURED",
                "capture_integrity": "COMPLETE_SEALED", "capture_sha256": digest(artifact),
            }
            capture_intent = recovered.intent(capture_record)
            assert capture_intent["phase"] == "TARGET_CAPTURE"
            RunStore(source).save(
                capture_record, job_intent=capture_intent,
                original_evidence={"schema_version": "connected-assessment-original-v1",
                                   "run_id": run_id, "capture": artifact},
            )
            recovered.acknowledge(capture_intent)
            recovered.ledger.update(recovered.job_id, recovered.token, remote_disposition="SETTLED")
            next_stage = recovered.ledger.advance_connected_judge(recovered)
            assert next_stage.state()["kind"] == "CONNECTED_JUDGE"
            assert next_stage.state()["state"] == "PREPARED"
            assert next_stage.state()["parent_target_job_id"] == recovered.job_id
            assert next_stage.state()["committed_capture_sha256"] == digest(artifact)
            assert recovered.ledger.get(recovered.job_id)["state"] == "SUCCEEDED"
            assert len(recovered.ledger.active()) == 1
            with pytest.raises(FileExistsError):
                recovered.ledger.prepare("unrelated", "SYNTHETIC", tmp_path / "unrelated")
        else:
            assert artifact["run_id"] == run_id
        assert recovered.ledger.active()
    finally:
        if current.process is not None:
            current.terminate()


@pytest.mark.parametrize("kind", ["CONNECTED_TARGET", "CONNECTED_JUDGE"])
def test_connected_unsealed_output_is_not_recovery_evidence(tmp_path, monkeypatch, kind):
    current = session(tmp_path, kind=kind)
    root = current.directory / "results"
    root.mkdir(parents=True)
    name = "target-capture.json" if kind == "CONNECTED_TARGET" else "judge-result.json"
    (root / name).write_text('{"unsealed":"not trusted"}', encoding="ascii")
    monkeypatch.setattr(jobs, "original_worker_exited", lambda value: True)
    monkeypatch.setattr(jobs, "_epoch", "connected-unsealed-restart")
    current.ledger.reconcile({kind: Path(current.value["source_root"])})
    restored = current.ledger.get(current.job_id)
    assert restored["state"] == "UNCERTAIN"
    if kind == "CONNECTED_TARGET":
        assert restored["requires_explicit_resolution"]
        assert restored["remote_disposition"] == "UNKNOWN"
    assert restored.get("worker_completion") is not True
    assert current.ledger.active()


@pytest.mark.parametrize("transition_index", [1, 2, 3])
def test_connected_critic_sealed_recovery_is_publication_only_no_repeat(tmp_path, monkeypatch, transition_index):
    source = tmp_path / "connected-assessments"
    run_id = "connected-assessment-11111111-1111-4111-8111-111111111111"
    current = jobs.prepare(tmp_path / "control/active.lock", run_id, "CONNECTED_CRITIC", source)
    current.ledger.update(current.job_id, current.token, transition_index=transition_index)
    current.value = current.ledger.get(current.job_id)
    record = {"run_id": run_id, "status": "RUNNING", "critic_status": "RUNNING"}
    intent = current.intent(record)
    RunStore(source).save(record, job_intent=intent)
    current.acknowledge(intent)
    output = source / run_id
    script = (
        "import json,sys;from pathlib import Path;"
        "root=Path(sys.argv[sys.argv.index('--output')+1]);root.mkdir();"
        "(root/'critic-stage-result.json').write_text(json.dumps({'sealed':True}))"
    )
    process = current.launch(
        [sys.executable, "-c", script, "--output", str(output)],
        stdout=jobs.subprocess.PIPE, stderr=jobs.subprocess.PIPE, text=True,
    )
    process.communicate(timeout=30)
    assert process.returncode == 0
    assert not current.finish()
    monkeypatch.setattr(jobs, "_epoch", "connected-critic-restart")
    current.ledger.reconcile({"CONNECTED_CRITIC": source})
    restored = current.ledger.get(current.job_id)
    assert restored["state"] == "RESULT_READY"
    assert restored["transition_index"] == transition_index
    recovered = jobs.JobSession(current.ledger, restored)
    monkeypatch.setattr(jobs.subprocess, "Popen", lambda *args, **kwargs: pytest.fail(
        "Recovery repeated the Critic provider stage."))
    proxy = recovered.launch([sys.executable, "-c", "must-not-execute"])
    assert proxy.communicate(timeout=1) == ("", "")
    assert json.loads(recovered.projected_bytes(output / "critic-stage-result.json")) == {"sealed": True}


@pytest.mark.parametrize("transition_index", [1, 2, 3])
def test_connected_critic_pre_dispatch_crash_is_not_retried(tmp_path, monkeypatch, transition_index):
    source = tmp_path / "connected-assessments"
    current = jobs.prepare(tmp_path / "control/active.lock", "connected-assessment-fictional",
                           "CONNECTED_CRITIC", source)
    current.ledger.update(current.job_id, current.token, transition_index=transition_index)
    current.value = current.ledger.get(current.job_id)
    record = {"run_id": current.run_id, "status": "RUNNING", "critic_status": "RUNNING"}
    intent = current.intent(record)
    RunStore(source).save(record, job_intent=intent)
    current.acknowledge(intent)
    monkeypatch.setattr(jobs, "_epoch", "connected-critic-pre-dispatch-restart")
    current.ledger.reconcile({"CONNECTED_CRITIC": source})
    restored = current.ledger.get(current.job_id)
    assert restored["state"] == "ABORTED"
    assert restored["reason"] == "INTERRUPTED_BEFORE_DISPATCH"
    assert restored["transition_index"] == transition_index


@pytest.mark.parametrize("path_index", [1, 2, 3, 4])
def test_connected_cancellation_window_cannot_extend_or_restore_authorization(tmp_path, path_index):
    current = session(tmp_path, path_index=path_index,
                      pipeline_deadline_perf_counter=time.perf_counter() + 480)
    first = current.ledger.request_connected_cancellation(current.job_id)
    assert first["cancel_requested"] is True
    assert first["authorized"] is True
    remaining = first["cleanup_deadline_perf_counter"] - time.perf_counter()
    assert 0 < remaining <= 20
    current.ledger.update(current.job_id, current.token, authorized=False)
    again = current.ledger.request_connected_cancellation(current.job_id)
    assert again["cleanup_deadline_perf_counter"] == first["cleanup_deadline_perf_counter"]
    assert again["authorized"] is False
    assert again["path_index"] == path_index


@pytest.mark.parametrize("path_index", [1, 2, 3, 4])
def test_connected_judge_cancellation_has_no_remote_cleanup_permission(tmp_path, path_index):
    current = session(tmp_path, kind="CONNECTED_JUDGE", path_index=path_index)
    value = current.ledger.request_connected_cancellation(current.job_id)
    assert value["cancel_requested"] and not value["authorized"]
    assert "cleanup_deadline_perf_counter" not in value
    assert value["path_index"] == path_index


@pytest.mark.parametrize("transition_index", [1, 2, 3])
def test_connected_critic_cancellation_has_no_retry_or_remote_cleanup_permission(tmp_path, transition_index):
    current = session(tmp_path, kind="CONNECTED_CRITIC", transition_index=transition_index)
    value = current.ledger.request_connected_cancellation(current.job_id)
    assert value["cancel_requested"] and not value["authorized"]
    assert "cleanup_deadline_perf_counter" not in value
    assert value["transition_index"] == transition_index


def test_connected_diagnostic_overflow_retains_unknown_ownership(tmp_path):
    source = tmp_path / "connected-assessments"
    current = jobs.prepare(tmp_path / "control/active.lock", "connected-assessment-fictional",
                           "CONNECTED_TARGET", source)
    payload = {"run_id": current.run_id, "status": "QUEUED"}
    intent = current.intent(payload)
    RunStore(source).save(payload, job_intent=intent)
    current.acknowledge(intent)
    try:
        process = current.launch(
            [sys.executable, "-c", "import sys; sys.stdout.buffer.write(b'x'*100000); sys.stdout.flush()"],
            stdout=jobs.subprocess.PIPE, stderr=jobs.subprocess.PIPE, text=False,
        )
        with pytest.raises(Exception, match="diagnostics exceeded"):
            process.communicate(timeout=20)
        value = current.ledger.get(current.job_id)
        assert value["state"] == "UNCERTAIN"
        assert value["remote_disposition"] == "UNKNOWN"
        assert value["requires_explicit_resolution"]
        assert not current.finish()
    finally:
        current.terminate()
