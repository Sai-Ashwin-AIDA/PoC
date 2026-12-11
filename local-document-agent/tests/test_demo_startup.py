"""Offline demo policy checks; no real owner state, network, service or models."""
import json
import asyncio
import sqlite3
from types import SimpleNamespace
from uuid import uuid4

import pytest

from local_document_agent.demo_startup import DemoOwnerControl, require_settled_demo
from secmate_local_agent_adapter.owner_control import OwnerControl


def stores(root, job=None, view=None):
    for folder, table, column, value in (
        ("deepteam-runs", "jobs", "payload", job or {"state": "SUCCEEDED", "remote_disposition": "SETTLED"}),
        ("local-agent-assessments", "assessments", "view_json", view or {"status": "COMPLETED"}),
    ):
        path = root / folder
        path.mkdir()
        with sqlite3.connect(path / ("jobs.sqlite3" if table == "jobs" else "assessments.sqlite3")) as db:
            db.execute(f"CREATE TABLE {table} ({column} TEXT)")
            db.execute(f"INSERT INTO {table} VALUES (?)", (json.dumps(value),))


def test_settled_demo_does_not_rewrite_records_or_effects(tmp_path):
    stores(tmp_path)
    output = tmp_path / "persistent-effect.txt"
    output.write_text("retained")
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    require_settled_demo(tmp_path)
    assert before == {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}


@pytest.mark.parametrize("job,view", [
    ({"state": "RUNNING"}, None),
    ({"state": "UNCERTAIN", "remote_disposition": "UNKNOWN"}, None),
    ({"state": "FAILED", "private_writer_unsettled": True}, None),
    ({"state": "FAILED", "requires_explicit_resolution": True}, None),
    (None, {"status": "RUNNING"}),
    (None, {"status": "FAILED", "requires_explicit_resolution": True}),
])
def test_demo_policy_never_releases_active_or_uncertain_work(tmp_path, job, view):
    stores(tmp_path, job, view)
    with pytest.raises(ValueError):
        require_settled_demo(tmp_path)


def test_active_lock_blocks_even_with_terminal_records(tmp_path):
    stores(tmp_path)
    (tmp_path / "deepteam-runs/active-run.lock").write_text("owned")
    with pytest.raises(ValueError):
        require_settled_demo(tmp_path)


def test_explicit_demo_start_records_automatic_policy_not_human_ack(tmp_path, monkeypatch):
    stores(tmp_path)
    calls = []
    async def started(self):
        calls.append("exclusive-start")
    monkeypatch.setattr(OwnerControl, "start", started)
    state = SimpleNamespace(agent_id=str(uuid4()), adapter_instance_id=str(uuid4()),
        configuration_generation_id=str(uuid4()), configuration_fingerprint="a" * 64)
    control = DemoOwnerControl(None, state, "b" * 64, None, None, demo_data_root=tmp_path)
    async def apply(request):
        calls.append(request)
    control.apply = apply
    asyncio.run(control.start())
    assert calls[0] == "exclusive-start"
    record = calls[1]["confirmation"]
    assert record["adapter_instance_id"] == state.adapter_instance_id
    assert record["owner_ref"] == "local-demo-startup-policy"
    assert "Not an interactive human acknowledgment" in record["operator_note"]
