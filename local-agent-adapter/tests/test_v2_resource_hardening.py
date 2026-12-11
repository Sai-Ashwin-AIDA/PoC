"""Temporary physical journal, atomic admission and multi-runtime race checks."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import sqlite3
from threading import Barrier, Event
from uuid import uuid4

import pytest

from test_lifecycle_v2 import setup, vectors, Binding, Native, turn
from secmate_local_agent_adapter.lifecycle_v2 import SessionRuntime
from secmate_local_agent_adapter.session_store import SessionStore, JournalConflict
from secmate_local_agent_adapter.contracts import digest


def test_reservation_and_intent_roll_back_together(tmp_path):
    runtime, binding, store = setup(tmp_path)
    request = vectors()["SessionOpenRequest"]
    request["requested_limits"]["retained_operation_receipts"] = 1
    with pytest.raises(JournalConflict, match="Receipt reservation"):
        asyncio.run(runtime.open(request))
    assert binding.prepared == 0
    assert store.operation(request["operation_id"]) is None
    with store.transaction() as db:
        assert db.execute("SELECT COUNT(*) FROM reservations").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM owner").fetchone()[0] == 0


def test_two_runtimes_same_operation_never_prepare_twice(tmp_path):
    _, binding, store = setup(tmp_path)
    barrier = Barrier(2)
    request = vectors()["SessionOpenRequest"]
    def run():
        runtime = SessionRuntime(binding, SessionStore(store.root), request["expected_adapter_instance_id"])
        barrier.wait(timeout=10)
        try:
            return asyncio.run(runtime.open(deepcopy(request)))
        except (JournalConflict, sqlite3.OperationalError):
            return None
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(run) for _ in range(2)]
        values = [future.result(timeout=30) for future in futures]
    assert binding.prepared == 1
    assert any(value is not None for value in values)
    with store.transaction() as db:
        assert db.execute("SELECT COUNT(*) FROM reservations").fetchone()[0] == 1


def test_physical_growth_rolls_back_without_eviction_and_retains_cleanup(tmp_path):
    runtime, binding, store = setup(tmp_path)
    request = vectors()["SessionOpenRequest"]
    request["requested_limits"].update(
        max_turns_per_session=1, snapshot_bytes=4096, session_evidence_bytes=4096,
        journal_bytes=1024 * 1024, cleanup_headroom_bytes=131072)
    opened = asyncio.run(runtime.open(request))
    growth = dict(operation_id="growth", owner=request["owner"])
    store.intent(growth)
    store.accept("growth", dict(operation_id="growth", request_sha256=digest(growth)))
    # An oversized append must fail at SQLite page limits/physical reservation.
    # It must neither replace the original receipt nor remove evidence.
    with pytest.raises((sqlite3.DatabaseError, JournalConflict)):
        store.append("growth", {"oversize": "x" * (2 * 1024 * 1024)}, state="COMPLETED")
    store.append("growth", {"reason": "Rejected before external invocation."}, state="FAILED")
    assert store.operation(request["operation_id"])["receipt"]["session_id"] == opened.session_id
    total = sum(path.stat().st_size for path in store.root.iterdir() if path.is_file())
    assert total <= request["requested_limits"]["journal_bytes"]
    head = store.head(opened.session_id)
    asyncio.run(runtime.close(runtime._action(head, "RESOURCE_TEST_FINISHED")))
    assert binding.native.closed


def test_reader_pinned_wal_cannot_trigger_unbounded_growth(tmp_path):
    _, _, store = setup(tmp_path)
    reader = sqlite3.connect(store.path)
    try:
        reader.execute("BEGIN")
        reader.execute("SELECT COUNT(*) FROM operations").fetchone()
        # Writes may fail closed as soon as a checkpoint is pinned; either way
        # no unbounded series of additional transactions is admitted.
        accepted = 0
        for index in range(3):
            try:
                store.intent(dict(operation_id=str(index), owner={"offline": True}))
                accepted += 1
            except (JournalConflict, sqlite3.OperationalError):
                break
        assert accepted <= 1
    finally:
        reader.rollback()
        reader.close()


def test_different_open_intents_respect_lower_session_limit_across_runtimes(tmp_path):
    _, binding, store = setup(tmp_path)
    request = vectors()["SessionOpenRequest"]
    request["requested_limits"]["max_sessions_per_owner"] = 1
    barrier = Barrier(2)

    def run():
        value = deepcopy(request)
        value["operation_id"] = str(uuid4())
        runtime = SessionRuntime(binding, SessionStore(store.root), value["expected_adapter_instance_id"])
        barrier.wait(timeout=10)
        try:
            return asyncio.run(runtime.open(value))
        except (JournalConflict, sqlite3.OperationalError):
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(run) for _ in range(2)]
        results = [future.result(timeout=30) for future in futures]
    assert sum(result is not None for result in results) == 1
    assert binding.prepared == 1
    with store.transaction() as db:
        assert db.execute("SELECT COUNT(*) FROM reservations").fetchone()[0] == 1


def test_one_failed_native_close_does_not_skip_sibling_shutdown(tmp_path):
    async def run():
        _, _, store = setup(tmp_path)

        class MultiBinding(Binding):
            def __init__(self):
                super().__init__()
                self.sessions = []

            async def prepare_session(self, observe):
                native = Native()
                native.native_session_id = "offline-native-" + str(len(self.sessions))
                if not self.sessions:
                    async def failed_close():
                        raise ConnectionError("Fictional uncertain cleanup.")
                    native.close = failed_close
                self.sessions.append(native)
                return native

        binding = MultiBinding()
        request = vectors()["SessionOpenRequest"]
        request["requested_limits"]["max_sessions_per_owner"] = 2
        runtime = SessionRuntime(binding, store, request["expected_adapter_instance_id"])
        opened = [await runtime.open(request)]
        other = deepcopy(request)
        other["operation_id"] = str(uuid4())
        opened.append(await runtime.open(other))
        await runtime.shutdown()
        first, second = [store.head(item.session_id) for item in opened]
        assert first["remote_disposition"] == "UNKNOWN" and not first["session_closed"]
        assert second["session_closed"] and binding.sessions[1].closed

    asyncio.run(run())


def test_cancel_resistant_native_timeout_ignores_late_result_and_retains_turn(tmp_path):
    async def run():
        runtime, binding, store = setup(tmp_path)
        request = vectors()["SessionOpenRequest"]
        request["requested_limits"]["turn_seconds"] = 1
        opened = await runtime.open(request)
        release = asyncio.Event()
        original_invoke = binding.native.invoke_turn

        async def resistant(value):
            try:
                await release.wait()
            except asyncio.CancelledError:
                await release.wait()
            return await original_invoke(value)

        binding.native.invoke_turn = resistant
        submission = turn(opened, store.head(opened.session_id))
        with pytest.raises(TimeoutError):
            await runtime.submit(submission)
        before = store.head(opened.session_id)
        assert before["remote_disposition"] == "UNKNOWN"
        assert before["active_turn_id"] is not None and runtime._pending
        with pytest.raises(JournalConflict):
            await runtime.submit(turn(opened, before, 1))
        release.set()
        await asyncio.gather(*list(runtime._pending))
        await asyncio.sleep(0)
        assert store.head(opened.session_id) == before
        assert store.operation(submission["operation_id"])["state"] == "UNKNOWN"
        assert len(binding.native.history) == 1
        # Receipt readback must never invoke the original a second time.
        await runtime.submit(submission)
        assert len(binding.native.history) == 1

    asyncio.run(run())


def test_cross_runtime_turn_is_rejected_not_queued_behind_active_native(tmp_path):
    _, first_binding, store = setup(tmp_path)
    request = vectors()["SessionOpenRequest"]
    request["requested_limits"]["max_sessions_per_owner"] = 2
    first = SessionRuntime(first_binding, store, request["expected_adapter_instance_id"])
    first_open = asyncio.run(first.open(request))
    second_binding = Binding()
    second_binding.native.native_session_id = "different-offline-native"
    second = SessionRuntime(second_binding, SessionStore(store.root), request["expected_adapter_instance_id"])
    other = deepcopy(request)
    other["operation_id"] = str(uuid4())
    second_open = asyncio.run(second.open(other))
    entered, release = Event(), Event()
    invoke = first_binding.native.invoke_turn

    async def held(value):
        entered.set()
        assert await asyncio.to_thread(release.wait, 10)
        return await invoke(value)

    first_binding.native.invoke_turn = held
    first_turn = turn(first_open, store.head(first_open.session_id))
    second_turn = turn(second_open, store.head(second_open.session_id))
    second_turn["operation_id"] = str(uuid4())
    second_turn["submission_id"] = str(uuid4())
    with ThreadPoolExecutor(max_workers=1) as pool:
        active = pool.submit(asyncio.run, first.submit(first_turn))
        try:
            assert entered.wait(5)
            with pytest.raises(JournalConflict):
                asyncio.run(second.submit(second_turn))
            assert second_binding.native.history == []
        finally:
            release.set()
        active.result(timeout=10)
    assert len(first_binding.native.history) == 1
    assert second_binding.native.history == []
