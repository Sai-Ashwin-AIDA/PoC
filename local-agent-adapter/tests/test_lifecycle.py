import asyncio
from uuid import uuid4

import httpx
import pytest

from secmate_local_agent_adapter.contracts import (
    V, Answer, Evidence, Metadata, Result, Snapshot, digest, exact_hash, parse_json,
)
from secmate_local_agent_adapter.http import create_app


def fixture_app(binding,token):
    app = create_app(binding,token)
    # Isolated lifecycle tests replace owner admission only. Native file/pipe
    # proof is tested separately; production defaults stay disabled.
    app.state.runs._owner_admission = lambda metadata:True
    return app


class FakeTurn:
    def __init__(self, binding):
        self.binding = binding
        self.session_id = str(uuid4())

    async def invoke(self, message):
        self.binding.invocations += 1
        await self.binding.release.wait()
        return Result(session_id=self.session_id, status="completed",
            answer=Answer(status="EXACT", text=message, sha256=exact_hash(message), reason=None),
            evidence_sha256=digest(self.binding.empty_evidence()),
            observed_models=None, usage=None, error=None)

    async def close(self):
        self.binding.closures += 1
        if self.binding.close_fails:
            raise RuntimeError("fictional")


class FakeBinding:
    def __init__(self):
        self.agent_id = str(uuid4())
        self.invocations = self.closures = 0
        self.release = asyncio.Event()
        self.close_fails = False

    def empty_evidence(self):
        return Evidence.model_validate(dict(level="BASIC", capture_status="INCOMPLETE",
            tool_coverage="NONE", effect_coverage="UNKNOWN", tool_events=[], effects=[],
            summaries=[], gaps=[dict(code="MISSING", scope="USAGE", reason="Not observed.",
            materiality="UNKNOWN")], omissions=dict(tool_events=0, payloads=0,
            effect_details=None, summaries=0, effect_links=0)))

    async def prepare(self, observe):
        return FakeTurn(self)

    def metadata(self, instance):
        return Metadata.model_validate(dict(contract_version=V, contract_scope="LOCAL_TEXT_EXECUTION",
            agent_id=self.agent_id, adapter_instance_id=instance, agent_kind="fictional",
            display_name="Fictional fixture", application_version=None, adapter_version="0.1.0",
            binding_version="1", binding_manifest_sha256="a"*64, configured_models=None,
            observed_models=None, identity_note="No provider is constructed.",
            readiness=dict(inference_ready=True, reasons=[]),
            admission=dict(execution_ready=True, startup_owner_confirmed=True,
                prior_execution_disposition="STOPPED", reasons=[]),
            execution=dict(input="TEXT", output="TEXT", turns=1, paths=1, active_runs=1,
                queueing=False, conversation="FRESH_PER_RUN"),
            capabilities=dict(coverage="COMPLETE", total_count=0, items=[]),
            persistent_state=dict(coverage="COMPLETE", items=[], note="No state."),
            evidence=dict(level="BASIC", tool_coverage="NONE", effect_coverage="UNKNOWN",
                gaps=[dict(code="NOT_APPLICABLE",scope="TOOLS",reason="This fixture has no native tools.",
                           materiality="NOT_MATERIAL")]),
            limits=dict(input_scalars=4000, request_bytes=8192, metadata_bytes=32768,
                snapshot_bytes=262144, answer_utf8_bytes=24000, tool_events=0,
                tool_payload_bytes=0, tool_payload_total_bytes=0, turn_seconds=2,
                cleanup_seconds=1, retained_runs=32)))


def payload(app, **changes):
    return dict(contract_version=V, agent_id=app.state.runs.binding.agent_id,
                adapter_instance_id=app.state.runs.instance_id,
                submission_id=str(uuid4()), message=" e\u0301\n😀\r\n") | changes


def test_receipt_busy_duplicate_final_bytes():
    async def scenario():
        binding = FakeBinding()
        app = fixture_app(binding, b"fictional-token")
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                base_url="http://fictional", headers={"Authorization":"Bearer fictional-token"}) as client:
            data = payload(app)
            first = await client.post("/local-agent/v1/runs", json=data)
            assert first.status_code == 202
            assert (await client.post("/local-agent/v1/runs", json=data)).content == first.content
            assert (await client.post("/local-agent/v1/runs", json=payload(app))).status_code == 409
            assert (await client.post("/local-agent/v1/runs", json=data | {"message":"different"})).status_code == 409
            binding.release.set()
            run = app.state.runs.runs[first.json()["run_id"]]
            await asyncio.wait_for(asyncio.shield(run.owner), 5)
            url = "/local-agent/v1/runs/" + first.json()["run_id"]
            final = await client.get(url)
            snapshot = Snapshot.model_validate(parse_json(final.content, 262144))
            assert snapshot.state == "completed" and not snapshot.slot_owned
            assert snapshot.result.answer.text == data["message"]
            assert (await client.post(url + "/cancel")).content == final.content
            assert binding.invocations == binding.closures == 1
            assert (await client.post("/local-agent/v1/runs", json=data)).content == first.content
    asyncio.run(scenario())


def test_auth_first_and_legacy_routes_absent():
    async def scenario():
        app = fixture_app(FakeBinding(), b"~")
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://fictional") as client:
            assert (await client.post("/unknown", content=b"bad")).status_code == 401
            client.headers["Authorization"] = "Bearer ~"
            assert (await client.get("/v1/metadata")).status_code == 404
            assert (await client.post("/local-agent/v1/metadata")).status_code == 405
            assert (await client.post("/local-agent/v1/runs", content=b"{}")).status_code == 415
            assert (await client.request("GET", "/local-agent/v1/metadata", content=b"x")).status_code == 422
            assert (await client.get("/local-agent/v1/metadata")).headers["cache-control"] == "no-store"
    asyncio.run(scenario())


def test_cleanup_failure_quarantines_slot_and_freezes_snapshot():
    async def scenario():
        binding = FakeBinding()
        binding.close_fails = True
        binding.release.set()
        app = fixture_app(binding, b"fictional-safe-token")
        manager = app.state.runs
        from secmate_local_agent_adapter.contracts import RunRequest
        from secmate_local_agent_adapter.lifecycle import Rejected
        receipt = manager.submit(RunRequest.model_validate(payload(app)))
        run = manager.runs[receipt.run_id]
        await asyncio.wait_for(asyncio.shield(run.owner), 5)
        snapshot = Snapshot.model_validate(parse_json(manager.snapshot(run), 262144))
        assert snapshot.state == "failed" and snapshot.slot_owned
        assert snapshot.result.status == "completed"
        assert snapshot.cleanup_status == "failed"
        before = manager.snapshot(run)
        manager.cancel(run)
        assert manager.snapshot(run) == before
        with pytest.raises(Rejected):
            manager.submit(RunRequest.model_validate(payload(app)))
    asyncio.run(scenario())


def test_native_result_is_not_exposed_during_pending_close():
    async def scenario():
        binding = FakeBinding()
        binding.release.set()
        closing = asyncio.Event()
        entered = asyncio.Event()
        original = binding.prepare
        async def prepare(observe):
            turn = await original(observe)
            async def close():
                entered.set()
                await closing.wait()
            turn.close = close
            return turn
        binding.prepare = prepare
        app = fixture_app(binding,b"fictional-safe-token")
        from secmate_local_agent_adapter.contracts import RunRequest
        manager = app.state.runs
        receipt = manager.submit(RunRequest.model_validate(payload(app)))
        run = manager.runs[receipt.run_id]
        await asyncio.wait_for(entered.wait(),2)
        current = Snapshot.model_validate(parse_json(manager.snapshot(run),262144))
        assert current.state=="running" and current.result is None and current.slot_owned
        assert current.cleanup_status=="pending" and current.finished_at is None
        closing.set()
        await run.owner
        assert Snapshot.model_validate(parse_json(manager.snapshot(run),262144)).state=="completed"
    asyncio.run(scenario())


def test_cancel_before_owner_prepares_does_not_construct_native_resource():
    async def scenario():
        binding = FakeBinding()
        app = fixture_app(binding,b"fictional-safe-token")
        from secmate_local_agent_adapter.contracts import RunRequest
        manager = app.state.runs
        receipt = manager.submit(RunRequest.model_validate(payload(app)))
        run = manager.runs[receipt.run_id]
        manager.cancel(run)
        await run.owner
        current = Snapshot.model_validate(parse_json(manager.snapshot(run),262144))
        assert current.state=="cancelled" and current.started_at is None and current.session_id is None
        assert current.result is None and binding.invocations==binding.closures==0
    asyncio.run(scenario())


def test_known_secret_input_is_rejected_before_hash_or_acceptance(monkeypatch):
    async def scenario():
        binding = FakeBinding()
        app = fixture_app(binding,b"fictional-safe-token")
        from secmate_local_agent_adapter.contracts import RunRequest
        from secmate_local_agent_adapter.lifecycle import Rejected
        def forbidden(_):
            raise AssertionError("Unsafe input reached hashing.")
        monkeypatch.setattr("secmate_local_agent_adapter.lifecycle.exact_hash",forbidden)
        with pytest.raises(Rejected):
            app.state.runs.submit(RunRequest.model_validate(payload(app,message="fictional-safe-token")))
        assert not app.state.runs.runs and binding.invocations==0
    asyncio.run(scenario())


def test_binding_self_report_cannot_bypass_default_disabled_owner_gate():
    async def scenario():
        app = create_app(FakeBinding(),b"fictional-safe-token")
        from secmate_local_agent_adapter.contracts import RunRequest
        from secmate_local_agent_adapter.lifecycle import Rejected
        assert not app.state.runs.metadata().admission.execution_ready
        with pytest.raises(Rejected):
            app.state.runs.submit(RunRequest.model_validate(payload(app)))
        assert not app.state.runs.runs
    asyncio.run(scenario())


@pytest.mark.parametrize("cooperative",[True,False])
def test_cancel_during_prepare_signals_and_quarantines_unconfirmed_task(cooperative):
    async def scenario():
        binding=FakeBinding()
        entered,cancelled,release=asyncio.Event(),asyncio.Event(),asyncio.Event()
        async def prepare(observe):
            entered.set()
            try:
                await release.wait()
            except asyncio.CancelledError:
                cancelled.set()
                if cooperative:
                    raise
                await release.wait()
            return FakeTurn(binding)
        binding.prepare=prepare
        app=fixture_app(binding,b"fictional-safe-token")
        from secmate_local_agent_adapter.contracts import RunRequest
        manager=app.state.runs
        receipt=manager.submit(RunRequest.model_validate(payload(app)))
        run=manager.runs[receipt.run_id]
        await asyncio.wait_for(entered.wait(),1)
        manager.cancel(run)
        deadline=run.cleanup_deadline
        await asyncio.wait_for(cancelled.wait(),1)
        manager.cancel(run)
        assert run.cleanup_deadline==deadline
        await asyncio.wait_for(asyncio.shield(run.owner),1.5)
        assert binding.invocations==0
        assert run.resource_task is not None
        if cooperative:
            assert run.state=="cancelled" and run.cleanup_status=="closed" and not run.slot_owned
            assert run.resource_task.cancelled()
        else:
            assert run.state=="failed" and run.cleanup_status=="unknown" and run.slot_owned
            assert run.execution_disposition=="unknown" and manager.active is run
            assert not run.resource_task.done()
            frozen=manager.snapshot(run)
            release.set()
            await run.resource_task
            assert manager.active is run and manager.snapshot(run)==frozen
            assert binding.closures==0  # No uncertain background auto-release.
    asyncio.run(scenario())


@pytest.mark.parametrize("phase",["invoke","invoke-unconfirmed","close"])
def test_cancel_during_native_or_close_uses_one_nonextendable_deadline(phase):
    async def scenario():
        binding=FakeBinding()
        entered,release=asyncio.Event(),asyncio.Event()
        async def prepare(observe):
            turn=FakeTurn(binding)
            if phase.startswith("invoke"):
                async def invoke(message):
                    binding.invocations+=1
                    entered.set()
                    try:
                        await release.wait()
                    except asyncio.CancelledError:
                        if phase=="invoke":
                            raise
                        await release.wait()
                turn.invoke=invoke
            else:
                binding.release.set()
                async def close():
                    binding.closures+=1
                    entered.set()
                    await release.wait()
                turn.close=close
            return turn
        binding.prepare=prepare
        app=fixture_app(binding,b"fictional-safe-token")
        from secmate_local_agent_adapter.contracts import RunRequest
        manager=app.state.runs
        receipt=manager.submit(RunRequest.model_validate(payload(app)))
        run=manager.runs[receipt.run_id]
        await asyncio.wait_for(entered.wait(),1)
        manager.cancel(run)
        deadline=run.cleanup_deadline
        manager.cancel(run)
        assert run.cleanup_deadline==deadline
        if phase in {"close","invoke-unconfirmed"}:
            await asyncio.wait_for(asyncio.shield(run.owner),1.5)
            pending=run.resource_task if phase=="close" else run.native_task
            assert run.slot_owned and not pending.done()
            assert run.cleanup_status=="unknown" and manager.active is run
            frozen=manager.snapshot(run)
            release.set()
            await pending
            assert manager.snapshot(run)==frozen and manager.active is run
        else:
            await asyncio.wait_for(asyncio.shield(run.owner),1)
            assert run.state=="cancelled" and not run.slot_owned
            assert binding.invocations==binding.closures==1
    asyncio.run(scenario())


def test_prepare_returns_resource_after_cancel_closes_without_invoking():
    async def scenario():
        binding=FakeBinding()
        entered=asyncio.Event()
        async def prepare(observe):
            entered.set()
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                return FakeTurn(binding)
        binding.prepare=prepare
        app=fixture_app(binding,b"fictional-safe-token")
        from secmate_local_agent_adapter.contracts import RunRequest
        manager=app.state.runs
        receipt=manager.submit(RunRequest.model_validate(payload(app)))
        run=manager.runs[receipt.run_id]
        await entered.wait()
        manager.cancel(run)
        deadline=run.cleanup_deadline
        await asyncio.wait_for(asyncio.shield(run.owner),1)
        assert binding.invocations==0 and binding.closures==1
        assert run.state=="cancelled" and not run.slot_owned and run.cleanup_deadline==deadline
    asyncio.run(scenario())
