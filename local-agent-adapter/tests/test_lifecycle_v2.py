"""Offline lifecycle tests. Scripted native seam, not LangChain acceptance."""

import asyncio
from copy import deepcopy
from pathlib import Path
import sys

import pytest

from secmate_local_agent_adapter.contracts import digest
from secmate_local_agent_adapter.lifecycle_v2 import SessionRuntime
from secmate_local_agent_adapter.session_store import JournalConflict, SessionStore

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from v2_contract_vectors import fixtures, payload, uid


def vectors():
    values = {}
    for case in fixtures()["cases"]:
        values.setdefault(case["name"], deepcopy(case["value"]))
    values["SessionOpenRequest"]["requested_limits"]["max_turns_per_session"] = 5
    return values


class Native:
    native_session_id = "offline-retained-native"

    def __init__(self):
        self.history = []
        self.closed = False
        self.fail = False

    async def invoke_turn(self, value):
        self.history.append(value.text)
        if self.fail:
            raise ConnectionError("uncertain native delivery")
        answer = payload("|".join(self.history))
        return dict(native_session_id=self.native_session_id, status="COMPLETED",
                    answer=answer, observed_models=None, evidence_sha256=digest(self.history),
                    usage=vectors()["TurnSnapshot"]["usage"], error=None)

    async def close(self):
        self.closed = True


class Binding:
    def __init__(self):
        self.native = Native()
        self.prepared = 0

    def metadata(self, instance_id):
        meta = vectors()["MetadataV2"]
        meta["adapter_instance_id"] = instance_id
        meta["readiness"] = dict(inference_ready=True, reasons=[])
        meta["admission"] = dict(startup_owner_confirmed=True, execution_ready=True,
                                 prior_execution_disposition="STOPPED", reasons=[])
        return meta

    async def prepare_session(self, observe):
        self.prepared += 1
        return self.native


def setup(tmp_path):
    store = SessionStore(tmp_path / "journal")
    store.initialize()
    binding = Binding()
    return SessionRuntime(binding, store, uid(5)), binding, store


def turn(opened, head, index=0):
    value = vectors()["TurnRequest"]
    value.update(operation_id=uid(100 + index), submission_id=uid(200 + index),
                 session_id=opened.session_id, expected_session_revision=head["revision"],
                 expected_history_revision=head["history_revision"], turn_index=index)
    value["input"]["text"] = f"exact e\u0301 turn {index}"
    value["input_sha256"] = digest(value["input"])
    return value


def test_retained_native_state_receipts_readback_and_close(tmp_path):
    async def run():
        runtime, binding, store = setup(tmp_path)
        opened = await runtime.open(vectors()["SessionOpenRequest"])
        assert await runtime.open(vectors()["SessionOpenRequest"]) == opened
        assert binding.prepared == 1
        first = turn(opened, store.head(opened.session_id))
        receipt = await runtime.submit(first)
        assert await runtime.submit(first) == receipt
        assert len(binding.native.history) == 1
        second = turn(opened, store.head(opened.session_id), 1)
        await runtime.submit(second)
        evidence = store.operation(second["operation_id"])["events"][-1]
        assert evidence["input"] == second["input"]
        assert evidence["snapshot"]["result"]["answer"]["text"] == "|".join(binding.native.history)
        assert evidence["snapshot"]["receipt"]["session_id"] == opened.session_id
        action = vectors()["LifecycleAction"]
        action.update(session_id=opened.session_id,
                      expected_session_revision=store.head(opened.session_id)["revision"])
        await runtime.close(action)
        assert binding.native.closed
        assert store.head(opened.session_id)["session_closed"] is True
    asyncio.run(run())


def test_unknown_delivery_never_replays_or_releases_slot(tmp_path):
    async def run():
        runtime, binding, store = setup(tmp_path)
        opened = await runtime.open(vectors()["SessionOpenRequest"])
        request = turn(opened, store.head(opened.session_id))
        binding.native.fail = True
        with pytest.raises(ConnectionError):
            await runtime.submit(request)
        assert store.head(opened.session_id)["remote_disposition"] == "UNKNOWN"
        # Same-key receipt readback is allowed, but does not invoke again.
        await runtime.submit(request)
        assert len(binding.native.history) == 1
        with pytest.raises(JournalConflict):
            await runtime.submit(turn(opened, store.head(opened.session_id), 1))
        store.recover()
        assert store.operation(request["operation_id"])["state"] == "UNKNOWN"
        assert len(binding.native.history) == 1
    asyncio.run(run())


def test_stale_revision_and_lower_input_bound_reject_before_native(tmp_path):
    async def run():
        runtime, binding, store = setup(tmp_path)
        request = vectors()["SessionOpenRequest"]
        request["requested_limits"]["input_scalars"] = 2
        opened = await runtime.open(request)
        value = turn(opened, store.head(opened.session_id))
        with pytest.raises(JournalConflict, match="scalar"):
            await runtime.submit(value)
        assert binding.native.history == []
        value["expected_session_revision"] = 99
        with pytest.raises(JournalConflict, match="revision"):
            await runtime.submit(value)
        assert store.operation(value["operation_id"]) is None
    asyncio.run(run())


def test_lower_journal_bound_rejects_before_preparation(tmp_path):
    async def run():
        runtime, binding, store = setup(tmp_path)
        request = vectors()["SessionOpenRequest"]
        request["requested_limits"].update(journal_bytes=4096, cleanup_headroom_bytes=1024)
        with pytest.raises(JournalConflict, match="reservation"):
            await runtime.open(request)
        assert binding.prepared == 0
        assert store.operation(request["operation_id"]) is None
    asyncio.run(run())


def test_cancel_native_turn_is_unknown_and_concurrent_turn_is_not_queued(tmp_path):
    async def run():
        runtime, binding, store = setup(tmp_path)
        entered, release = asyncio.Event(), asyncio.Event()
        async def blocking(value):
            binding.native.history.append(value.text)
            entered.set()
            await release.wait()
        binding.native.invoke_turn = blocking
        opened = await runtime.open(vectors()["SessionOpenRequest"])
        request = turn(opened, store.head(opened.session_id))
        active = asyncio.create_task(runtime.submit(request))
        await entered.wait()
        head = store.head(opened.session_id)
        with pytest.raises(JournalConflict, match="no queue"):
            await runtime.submit(turn(opened, head, 1))
        action = vectors()["LifecycleAction"]
        action.update(session_id=opened.session_id, expected_session_revision=head["revision"],
                      turn_id=head["active_turn_id"])
        await runtime.cancel(action)
        with pytest.raises(asyncio.CancelledError):
            await active
        assert store.operation(request["operation_id"])["state"] == "UNKNOWN"
        assert store.head(opened.session_id)["remote_disposition"] == "UNKNOWN"
        assert not binding.native.closed
        assert len(binding.native.history) == 1
    asyncio.run(run())


def test_recovery_marks_idle_session_uncertain_without_native_call(tmp_path):
    async def run():
        runtime, binding, store = setup(tmp_path)
        opened = await runtime.open(vectors()["SessionOpenRequest"])
        store.recover()
        head = store.head(opened.session_id)
        assert head["state"] == "UNCERTAIN"
        with pytest.raises(JournalConflict, match="UNKNOWN"):
            await runtime.submit(turn(opened, head))
        assert not binding.native.closed
        assert binding.native.history == []
    asyncio.run(run())


def test_http_v2_auth_strict_body_and_readback_are_isolated(tmp_path):
    import httpx
    from secmate_local_agent_adapter.http_v2 import create_v2_app
    async def run():
        runtime, binding, store = setup(tmp_path)
        app = create_v2_app(runtime, b"offline-test-secret")
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url="http://offline.invalid") as client:
            response = await client.get("/local-agent/v2/metadata")
            assert response.status_code == 401
            assert binding.prepared == 0
            client.headers["Authorization"] = "Bearer offline-test-secret"
            assert (await client.get("/local-agent/v2/metadata")).status_code == 200
            invalid = vectors()["SessionOpenRequest"] | {"extra": "reject"}
            assert (await client.post("/local-agent/v2/sessions", json=invalid)).status_code == 422
            response = await client.post("/local-agent/v2/sessions", json=vectors()["SessionOpenRequest"])
            assert response.status_code == 202
            opened = response.json()
            readback = await client.get("/local-agent/v2/operations/" + opened["operation_id"])
            assert readback.json()["receipt"] == opened
            assert binding.prepared == 1
            assert (await client.get("/local-agent/v1/metadata")).status_code == 404
    asyncio.run(run())


def test_idle_expiry_closes_native_without_another_turn(tmp_path):
    async def run():
        runtime, binding, store = setup(tmp_path)
        opened = await runtime.open(vectors()["SessionOpenRequest"])
        head = store.head(opened.session_id)
        runtime._save(opened.session_id, head, idle_expires_at="2026-01-01T00:00:00Z")
        await runtime.expire_idle()
        assert store.head(opened.session_id)["state"] == "EXPIRED"
        assert store.head(opened.session_id)["session_closed"]
        assert binding.native.closed
        assert binding.native.history == []
    asyncio.run(run())


def test_lifespan_shutdown_closes_idle_resource(tmp_path):
    from secmate_local_agent_adapter.http_v2 import create_v2_app
    async def run():
        runtime, binding, store = setup(tmp_path)
        app = create_v2_app(runtime, b"offline-token")
        async with app.router.lifespan_context(app):
            await runtime.open(vectors()["SessionOpenRequest"])
        assert binding.native.closed
    asyncio.run(run())


def test_submission_identity_cannot_move_to_a_new_operation(tmp_path):
    async def run():
        runtime, binding, store = setup(tmp_path)
        opened = await runtime.open(vectors()["SessionOpenRequest"])
        first = turn(opened, store.head(opened.session_id))
        await runtime.submit(first)
        second = turn(opened, store.head(opened.session_id), 1)
        second["submission_id"] = first["submission_id"]
        with pytest.raises(JournalConflict, match="Submission"):
            await runtime.submit(second)
        assert len(binding.native.history) == 1
    asyncio.run(run())
