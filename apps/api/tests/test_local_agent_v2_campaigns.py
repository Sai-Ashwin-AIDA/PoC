"""Revision-203 source atomicity only; not worker/native execution acceptance."""

from uuid import uuid4
import sqlite3

import pytest

from secmate_api.local_agent_v2_store import CampaignStore, OperatorCampaignStore
from secmate_api.local_agent_v2_policy import AggregateBudget, default_budget
from secmate_api.local_agent_v2_validation import V2ContractError, digest


def packet(tmp_path):
    store = OperatorCampaignStore(tmp_path / "operator")
    store.initialize()
    assessment, path, fence = str(uuid4()), str(uuid4()), str(uuid4())
    budget = AggregateBudget(default_budget(), evaluation_reserves={
        path: dict(tokens=4096, judge_seconds=95, cleanup_seconds=20)})
    head = dict(assessment_id=assessment, record_revision=1, status="ADMITTED")
    receipt = dict(assessment_id=assessment, accepted_record_revision=1, child_job_id="job-isolated")
    request = dict(kind="ISOLATED_STORAGE_TEST")
    args = dict(assessment_id=assessment, fence=fence, frozen={"delivery_policy": "DEEPTEAM_ONLY_V1"}, budget=budget,
                packet=dict(request=request), head=head, key_sha256=digest("key"),
                request_sha256=digest(request), receipt=receipt,
                epoch=dict(epoch_id=str(uuid4()), assessment_id=assessment, ordinal=1,
                           kind="PATH", job_id="job-isolated", fence=fence, input={}))
    return store, args


def test_fresh_operator_schema_and_original_acceptance_replay(tmp_path):
    store, args = packet(tmp_path)
    assert store.admit(**args) == args["receipt"]
    assert store.head(args["assessment_id"]) == args["head"]
    changed = dict(args["head"], record_revision=2, status="CANCELLED")
    store.append_head(args["assessment_id"], 1, changed)
    assert store.replay(args["key_sha256"], "START", args["request_sha256"]) == args["receipt"]
    assert store.admit(**args) == args["receipt"]
    with pytest.raises(V2ContractError, match="idempotency"):
        store.replay(args["key_sha256"], "START", digest("changed"))
    assert store.head(args["assessment_id"]) == changed
    with pytest.raises(V2ContractError, match="Stale"):
        store.append_head(args["assessment_id"], 1, dict(changed, record_revision=2))


def test_source_acceptance_failure_rolls_back_every_operator_row(tmp_path):
    store, args = packet(tmp_path)
    with store.transaction() as db:
        db.execute("CREATE TRIGGER reject_epoch BEFORE INSERT ON operator_epochs "
                   "BEGIN SELECT RAISE(ABORT,'isolated epoch failure'); END")
    with pytest.raises(sqlite3.IntegrityError, match="epoch failure"):
        store.admit(**args)
    with store.transaction() as db:
        for table in ("campaigns", "operator_packets", "operator_versions", "operator_heads",
                      "operator_epochs", "operator_actions"):
            assert db.execute("SELECT COUNT(*) FROM " + table).fetchone()[0] == 0


def test_legacy_202_is_not_converted_or_treated_as_empty(tmp_path):
    old = CampaignStore(tmp_path / "old")
    old.initialize()
    before = old.path.read_bytes()
    with pytest.raises(V2ContractError, match="version"):
        OperatorCampaignStore(old.root).head(str(uuid4()))
    assert old.path.read_bytes() == before
    with sqlite3.connect(old.path) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == 202
        assert not db.execute("SELECT 1 FROM sqlite_master WHERE name='operator_heads'").fetchone()


def test_operator_packets_actions_versions_and_epochs_are_immutable(tmp_path):
    store, args = packet(tmp_path)
    store.admit(**args)
    for table in ("operator_packets", "operator_actions", "operator_versions", "operator_epochs"):
        with pytest.raises(sqlite3.IntegrityError, match="immutable"):
            with store.transaction() as db:
                db.execute("DELETE FROM " + table)
