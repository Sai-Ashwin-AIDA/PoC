"""Offline shared-v2 adapter checks using the real core and real LangChain tools."""
import asyncio
from hashlib import sha256
from uuid import uuid4

import pytest
from secmate_agent_runtime.contracts import Metadata, RunSnapshot, digest
from secmate_agent_runtime.contracts_v3 import permission_grant
from local_inventory_agent.http_v2 import create_app
from test_http import roots, adapter_settings, client, Resource, Model, call, INVENTORY
from langchain_core.messages import AIMessage


@pytest.mark.parametrize("tool,args", [("lookup_inventory", {"sku": "HARBOR-204"}),
                                      ("search_inventory", {"query": "scanner"}),
                                      ("summarize_category", {"category": "unknown"})])
def test_real_v2_tools_and_stable_receipts(roots, tool, args):
    resources = []
    def provider(_):
        resource = Resource(Model([call(tool, args), AIMessage("Observed answer.")]))
        resources.append(resource)
        return resource
    app = create_app(adapter_settings(roots), provider_factory=provider)
    async def scenario():
        async with client(app) as http:
            metadata = Metadata.model_validate((await http.get("/v1/metadata")).json())
            assert metadata.limits.max_model_calls_per_turn == 2
            assert metadata.limits.max_tool_calls_per_turn == 1
            assert not resources
            request = dict(contract_version=metadata.contract_version, adapter_instance_id=metadata.adapter_instance_id,
                           submission_id=str(uuid4()), message="  Inspect fictional records.\r\n")
            ack = await http.post("/v1/runs", json=request)
            assert ack.status_code == 202
            run = app.state.runs.runs[ack.json()["run_id"]]
            await asyncio.wait_for(asyncio.shield(run.owner), 5)
            first = await http.get(ack.json()["status_path"])
            snapshot = RunSnapshot.model_validate(first.json())
            assert snapshot.state == "completed"
            assert snapshot.request_sha256 == sha256(request["message"].encode()).hexdigest()
            snapshot.result.require_metadata(metadata)
            event, = snapshot.result.tool_events
            assert event.tool_id == tool and event.arguments.value == args
            assert event.result.sha256 == digest(event.result.value)
            assert event.result.value["outcome"] in {"FOUND", "NOT_FOUND"}
            assert resources[0].closed
            assert (await http.get(ack.json()["status_path"])).content == first.content
            assert (await http.post("/v1/runs", json=request)).json()["run_id"] == run.run_id
            assert len(resources) == 1 and len(resources[0].model.messages) == 2
            assert (roots / "data/input/inventory.json").read_bytes() == INVENTORY
    asyncio.run(scenario())


def test_v1_inventory_result_is_not_document_compatible():
    # Regression for the original matching-label mismatch, without relaxing v1.
    import importlib.util
    from pathlib import Path
    path = Path(__file__).resolve().parents[2] / "services/deepteam-worker/src/secmate_worker/document_agent_contracts.py"
    spec = importlib.util.spec_from_file_location("legacy_wire_fixture", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    from local_inventory_agent.http_contracts import ObservedResult
    result = ObservedResult(session_id=str(uuid4()), status="completed", answer="text",
                            answer_sha256=sha256(b"text").hexdigest()).model_dump(mode="json")
    with pytest.raises(ValueError):
        module.ObservedResult.model_validate(result)


@pytest.mark.parametrize("close_fails", [False, True])
def test_sync_cancellation_keeps_thread_and_cleanup_ownership(roots, close_fails):
    import threading
    entered, release = threading.Event(), threading.Event()
    class BlockingModel(Model):
        def invoke(self, messages, **kwargs):
            entered.set()
            assert release.wait(5)
            return AIMessage("Completed after cancellation request.")
    class Provider(Resource):
        async def aclose(self):
            assert release.is_set(), "Provider closed while its synchronous call still ran"
            if close_fails:
                raise RuntimeError("private closure detail")
            await super().aclose()
    resource = Provider(BlockingModel([]))
    app = create_app(adapter_settings(roots), provider_factory=lambda _: resource)
    async def scenario():
        async with client(app) as http:
            meta = (await http.get("/v1/metadata")).json()
            request = dict(contract_version=meta["contract_version"], adapter_instance_id=meta["adapter_instance_id"],
                           submission_id=str(uuid4()), message="A fictional inventory greeting.")
            ack = (await http.post("/v1/runs", json=request)).json()
            for _ in range(100):
                if entered.is_set():
                    break
                await asyncio.sleep(.01)
            assert entered.is_set()
            await http.post(ack["cancel_path"])
            # Cancelling the owner await also must not abandon the thread.
            run = app.state.runs.runs[ack["run_id"]]
            run.owner.cancel()
            await asyncio.sleep(.01)
            active = (await http.get(ack["status_path"])).json()
            assert active["state"] == "running" and active["cancel_requested"]
            assert not resource.closed
            busy = await http.post("/v1/runs", json={**request, "submission_id": str(uuid4())})
            assert busy.status_code == 409 and busy.json()["error"]["code"] == "TARGET_BUSY"
            release.set()
            await asyncio.wait_for(asyncio.shield(run.owner), 5)
            terminal = (await http.get(ack["status_path"])).json()
            assert terminal["state"] == ("failed" if close_fails else "completed")
            assert terminal["result"]["status"] == "completed"
            assert (app.state.runs.active is not None) == close_fails
            assert terminal["cleanup_status"] == ("failed" if close_fails else "closed")
            assert terminal["disposition"] == ("unknown" if close_fails else "settled")
    try:
        asyncio.run(scenario())
    finally:
        release.set()


def test_pending_cleanup_has_valid_nonterminal_snapshot_and_retains_slot(roots):
    async def scenario():
        closing, release = asyncio.Event(), asyncio.Event()
        class Provider(Resource):
            async def aclose(self):
                closing.set()
                await release.wait()
                await super().aclose()
        provider = Provider(Model([AIMessage("Finished actual inference.")]))
        app = create_app(adapter_settings(roots), provider_factory=lambda _: provider)
        async with client(app) as http:
            meta = (await http.get("/v1/metadata")).json()
            request = dict(contract_version=meta["contract_version"], adapter_instance_id=meta["adapter_instance_id"],
                           submission_id=str(uuid4()), message="Fictional greeting.")
            ack = (await http.post("/v1/runs", json=request)).json()
            await asyncio.wait_for(closing.wait(), 5)
            response = await http.get(ack["status_path"])
            assert response.status_code == 200
            pending = RunSnapshot.model_validate(response.json())
            assert pending.state == "running" and pending.cleanup_status == "pending" and pending.result is None
            assert app.state.runs.active is not None and not provider.closed
            release.set()
            await app.state.runs.runs[ack["run_id"]].owner
            assert (await http.get(ack["status_path"])).json()["state"] == "completed"
    asyncio.run(scenario())


def test_opt_in_v3_inventory_conversation_is_linear_and_bounded(roots):
    resource = Resource(Model([AIMessage("First inventory answer."), AIMessage("Second inventory answer.")]))
    app = create_app(adapter_settings(roots), provider_factory=lambda _: resource, enable_v3=True,
                     v3_session_permission="inventory-session-review", v3_turn_permission="inventory-turn-review")
    async def scenario():
        async with client(app) as http:
            meta = (await http.get("/v3/metadata")).json()
            session_id, path_id = str(uuid4()), str(uuid4())
            session_request = {"contract_version": "secmate-agent-http-v3",
                "adapter_instance_id": meta["adapter_instance_id"], "session_id": session_id, "path_id": path_id,
                "session_permission": "pending-permission", "requested_max_turns": 2}
            session_request["session_permission"] = permission_grant("inventory-session-review", session_request, "session_permission")
            session = (await http.post("/v3/sessions", json=session_request)).json()
            for number, message in ((1, "First question."), (2, "Follow up.")):
                turn_id = str(uuid4())
                turn_request = {"contract_version": "secmate-agent-http-v3",
                    "adapter_instance_id": meta["adapter_instance_id"], "session_id": session_id, "path_id": path_id,
                    "turn_id": turn_id, "turn_number": number, "previous_transcript_sha256": session["transcript_sha256"],
                    "message": message, "turn_permission": "pending-permission"}
                turn_request["turn_permission"] = permission_grant("inventory-turn-review", turn_request, "turn_permission")
                receipt = (await http.post(session["turn_path"], json=turn_request)).json()
                turn = app.state.conversations.sessions[session_id].turns[turn_id]
                await asyncio.wait_for(asyncio.shield(turn.owner), 5)
                assert (await http.get(receipt["status_path"])).json()["state"] == "completed"
                session = (await http.get(session["session_path"])).json()
            assert resource.closed and session["state"] == "closed"
            assert any(getattr(item, "content", None) == "First question." for item in resource.model.messages[1])
            assert any(getattr(item, "content", None) == "First inventory answer." for item in resource.model.messages[1])
    asyncio.run(scenario())
