from copy import deepcopy

import pytest

from secmate_local_agent_adapter.contracts import digest
from secmate_local_agent_adapter.session_store import JournalConflict, SessionStore


def request():
    return dict(operation_id="operation-one", owner=dict(assessment_id="offline-owner"), input="exact e\u0301")


def test_explicit_initialization_and_immutable_receipts(tmp_path):
    store = SessionStore(tmp_path / "isolated")
    assert not store.root.exists()
    store.initialize()
    value = request()
    assert store.intent(value)["new"] is True
    assert store.intent(value) == dict(new=False, state="INTENT", receipt=None)
    receipt = dict(operation_id=value["operation_id"], request_sha256=digest(value), accepted="original")
    store.accept(value["operation_id"], receipt)
    assert store.intent(value)["receipt"] == receipt
    with pytest.raises(JournalConflict):
        store.accept(value["operation_id"], receipt | {"accepted": "changed"})
    with pytest.raises(JournalConflict):
        store.intent(value | {"input": "normalized or changed"})
    store.append(value["operation_id"], {"native_result": "offline test datum"}, state="COMPLETED")
    with pytest.raises(JournalConflict):
        store.append(value["operation_id"], {}, state="ACCEPTED")


def test_restart_never_replays_and_holds_idle_native_owner(tmp_path):
    root = tmp_path / "isolated"
    first = SessionStore(root)
    first.initialize()
    value = request()
    first.intent(value)
    recovered = SessionStore(root)
    assert recovered.recover() == 1
    assert recovered.intent(value)["state"] == "UNKNOWN"
    with pytest.raises(JournalConflict):
        recovered.intent(value | {"operation_id": "new-operation"})
    with pytest.raises(JournalConflict):
        recovered.accept(value["operation_id"], dict(operation_id=value["operation_id"],
                                                    request_sha256=digest(value)))


def test_capacity_does_not_evict_receipts(tmp_path):
    store = SessionStore(tmp_path / "isolated")
    store.initialize()
    value = request()
    store.intent(value, receipt_capacity=1)
    with pytest.raises(JournalConflict):
        store.intent(value | {"operation_id": "second"}, receipt_capacity=1)
    assert store.intent(value, receipt_capacity=1)["new"] is False


def test_session_heads_compare_and_swap_and_verify_integrity(tmp_path):
    store = SessionStore(tmp_path / "isolated")
    store.initialize()
    initial = dict(revision=1, remote_disposition="ACTIVE")
    store.save_head("session-one", initial, expected_revision=0)
    assert store.head("session-one") == initial
    with pytest.raises(JournalConflict):
        store.save_head("session-one", initial, expected_revision=0)
    updated = initial | {"revision": 2}
    store.save_head("session-one", updated, expected_revision=1)
    assert store.head("session-one") == updated
    with store.transaction() as db:
        db.execute("UPDATE session_heads SET head_json=? WHERE session_id=?",
                   ('{"revision":2,"remote_disposition":"SETTLED"}', "session-one"))
    with pytest.raises(JournalConflict, match="integrity"):
        store.head("session-one")


def test_one_active_turn_across_multiple_open_session_heads(tmp_path):
    store = SessionStore(tmp_path / "isolated")
    store.initialize()
    for session in ("one", "two"):
        store.save_head(session, dict(revision=1, remote_disposition="ACTIVE"), expected_revision=0)
    store.save_head("one", dict(revision=2, remote_disposition="ACTIVE"),
                    expected_revision=1, active_turn_id="first-turn")
    with pytest.raises(JournalConflict, match="active"):
        store.save_head("two", dict(revision=2, remote_disposition="ACTIVE"),
                        expected_revision=1, active_turn_id="second-turn")
    assert store.head("two")["revision"] == 1  # Conflict rolled back the entire update.
    store.save_head("one", dict(revision=3, remote_disposition="SETTLED"), expected_revision=2)
    store.save_head("two", dict(revision=2, remote_disposition="ACTIVE"),
                    expected_revision=1, active_turn_id="second-turn")
    assert store.head("two")["revision"] == 2


def test_unknown_turn_keeps_durable_slot_across_reopen(tmp_path):
    root = tmp_path / "isolated"
    store = SessionStore(root)
    store.initialize()
    store.save_head("one", dict(revision=1, remote_disposition="ACTIVE"),
                    expected_revision=0, active_turn_id="uncertain-turn")
    store.save_head("one", dict(revision=2, remote_disposition="UNKNOWN"), expected_revision=1)
    reopened = SessionStore(root)
    reopened.recover()
    with pytest.raises(JournalConflict, match="active"):
        reopened.save_head("two", dict(revision=1, remote_disposition="ACTIVE"),
                           expected_revision=0, active_turn_id="new-turn")
    assert reopened.head("two") is None
    assert reopened.head("one")["remote_disposition"] == "UNKNOWN"
