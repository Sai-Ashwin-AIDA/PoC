"""Immutability checks on a temporary copy of the actual native offline capture."""
from copy import deepcopy
import json
from pathlib import Path

import pytest

from secmate_api import jobs
from secmate_api.local_agent_assessment_runs import LocalAgentRepository
from secmate_api.run_store import RunStoreError


def test_actual_native_capture_cannot_be_replaced_or_silently_rebaselined(tmp_path):
    repo = Path(__file__).resolve().parents[3]
    audit = json.loads((repo/"verification/local-agents/offline-native-20261130-final/audit.json").read_bytes())
    original = audit["capture"]
    identifier = audit["assessment"]["assessment_id"]
    repository = LocalAgentRepository(tmp_path)
    # A real accepted repository receipt/reservation, not direct SQL insertion.
    view = deepcopy(audit["assessment"])
    view.update(record_revision=1,status="RUNNING",stage="ADMITTED",finished_at=None,
                capture_sha256=None,judge_input_sha256=None,judgment_sha256=None,
                judge_status="NOT_RUN",outcome=None,error=None,progress=None)
    session = jobs.prepare(tmp_path/"deepteam-runs/active-run.lock",identifier,
                           "LOCAL_AGENT_TARGET",repository.root)
    intent = session.intent(view)
    repository.save(view,job_intent=intent,job_id=session.job_id,fence=session.token)
    session.acknowledge(intent)
    session.ledger.update(session.job_id,session.token,state="ABORTED",authorized=False)
    sha = repository.publish(identifier,"CAPTURE",original)
    assert sha==audit["assessment"]["capture_sha256"]
    assert repository.publish(identifier,"CAPTURE",original)==sha
    changed = deepcopy(original)
    changed["gaps"].append(dict(code="TEST_ALTERATION",scope="LIFECYCLE",
        reason="Test-only attempted replacement.",materiality="UNKNOWN"))
    with pytest.raises(RunStoreError,match="Immutable artifact conflict"):
        repository.publish(identifier,"CAPTURE",changed)
    assert repository.artifact(identifier,"CAPTURE")==original
    # Corrupt only this test-owned copy, never the preserved runtime artifact.
    path = repository.root/"objects/sha256"/sha[:2]/(sha[2:]+".json")
    raw = path.read_bytes()
    path.write_bytes(raw+b" ")
    with pytest.raises(RunStoreError):
        repository.artifact(identifier,"CAPTURE")
    assert path.read_bytes()==raw+b" "  # Read did not repair/rebaseline it.
