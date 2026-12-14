import asyncio
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from uuid import uuid4

import httpx

from secmate_agent_runtime.contracts import Metadata, ObservedResult, text_digest
from secmate_agent_runtime.contracts_v3 import ConversationCapabilities, MetadataV3, TurnSnapshot, permission_grant
from secmate_agent_runtime.runtime import create_app

TOKEN = "adapter-bearer-token"
SESSION_PERMISSION = "operator-session-review-2026"
TURN_PERMISSION = "operator-turn-review-2026"


def metadata(instance=None):
    coverage = {"supplied": ["tool_arguments", "tool_results", "resources", "effects"], "unavailable": []}
    return Metadata.model_validate({
        "agent_id": "fixture-agent", "agent_type": "fixture", "display_name": "Fixture",
        "application_version": "1", "adapter_id": "fixture-http", "adapter_instance_id": instance or str(uuid4()),
        "identity": {"configured_provider": "offline", "configured_model": "fixture"},
        "readiness": {"ready": True, "reasons": []},
        "execution": {"cancellation": "cooperative", "effect_reporting": "observed"},
        "tools": [], "limits": {"request_timeout_seconds": 1, "turn_timeout_seconds": 5,
        "max_model_calls_per_turn": 1, "max_tool_calls_per_turn": 0, "max_output_tokens": 32},
        "observation_coverage": coverage,
    })


class Runner:
    instances = []
    block = None
    entered = None
    tamper = False

    def __init__(self):
        self.closed = False
        self.history = []
        Runner.instances.append(self)

    async def invoke(self, message, session_id, cancellation):
        if Runner.entered:
            Runner.entered.set()
        if Runner.block:
            done, _ = await asyncio.wait({asyncio.create_task(Runner.block.wait()), asyncio.create_task(cancellation.wait())},
                                         return_when=asyncio.FIRST_COMPLETED)
            if cancellation.is_set():
                answer, state = "", "cancelled"
            else:
                answer, state = f"{len(self.history) + 1}:{message}", "completed"
        else:
            answer, state = f"{len(self.history) + 1}:{message}", "completed"
        if state == "completed":
            self.history.append((message, answer))
        values = dict(session_id=session_id, status=state, answer=answer,
                      answer_sha256="0" * 64 if Runner.tamper else text_digest(answer),
                      tool_events=[], resources=[], effects=[], errors=[], missing_evidence=[])
        return ObservedResult.model_construct(**values) if Runner.tamper else ObservedResult(**values)

    async def aclose(self):
        self.closed = True


def app(*, instance=None, ttl=300, max_open=2, context=16000):
    meta = metadata(instance)
    return create_app(token=TOKEN, metadata=meta, runner_factory=Runner,
                      v3={"runner_factory": Runner, "session_permission": SESSION_PERMISSION,
                          "turn_permission": TURN_PERMISSION,
                          "capabilities": ConversationCapabilities(session_ttl_seconds=ttl, max_open_sessions=max_open,
                                                                   context_characters=context)})


def client(application):
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=application), base_url="http://test",
                             headers={"Authorization": f"Bearer {TOKEN}"})


def session_request(meta, session_id=None, path_id=None, permission=None, turns=5):
    value = {"contract_version": "secmate-agent-http-v3", "adapter_instance_id": meta["adapter_instance_id"],
            "session_id": session_id or str(uuid4()), "path_id": path_id or str(uuid4()),
            "session_permission": "pending-permission", "requested_max_turns": turns}
    value["session_permission"] = permission or permission_grant(SESSION_PERMISSION, value, "session_permission")
    return value


def turn_request(meta, session, number, message="hello", turn_id=None, permission=None, previous=None):
    value = {"contract_version": "secmate-agent-http-v3", "adapter_instance_id": meta["adapter_instance_id"],
            "session_id": session["session_id"], "path_id": session["path_id"], "turn_id": turn_id or str(uuid4()),
            "turn_number": number, "previous_transcript_sha256": previous or session["transcript_sha256"],
            "message": message, "turn_permission": "pending-permission"}
    value["turn_permission"] = permission or permission_grant(TURN_PERMISSION, value, "turn_permission")
    return value


async def settle(application, session_id, turn_id):
    turn = application.state.conversations.sessions[session_id].turns[turn_id]
    await asyncio.wait_for(asyncio.shield(turn.owner), 2)


def test_negotiation_permissions_order_idempotency_and_evidence_binding():
    async def scenario():
        application = app()
        async with client(application) as http:
            meta = (await http.get("/v3/metadata")).json()
            MetadataV3.model_validate(meta)
            assert not meta["public_assessment_execution"]
            denied = await http.post("/v3/sessions", json=session_request(meta, permission="metadata-is-not-auth"))
            assert denied.status_code == 403
            created = (await http.post("/v3/sessions", json=session_request(meta))).json()
            bad_order = await http.post(created["turn_path"], json=turn_request(meta, created, 2))
            assert bad_order.json()["error"]["code"] == "TURN_OUT_OF_ORDER"
            denied_turn = await http.post(created["turn_path"], json=turn_request(meta, created, 1, permission="session-permission-only"))
            assert denied_turn.status_code == 403
            request = turn_request(meta, created, 1)
            first = await http.post(created["turn_path"], json=request)
            duplicate = await http.post(created["turn_path"], json=request)
            assert duplicate.json()["turn_id"] == first.json()["turn_id"]
            conflict = await http.post(created["turn_path"], json={**request, "message": "different"})
            assert conflict.json()["error"]["code"] == "TURN_CONFLICT"
            await settle(application, created["session_id"], request["turn_id"])
            snapshot = TurnSnapshot.model_validate((await http.get(first.json()["status_path"])).json())
            assert snapshot.result.answer == "1:hello" and snapshot.turn_sha256
            current = (await http.get(created["session_path"])).json()
            tampered = turn_request(meta, current, 2, previous="0" * 64)
            assert (await http.post(current["turn_path"], json=tampered)).json()["error"]["code"] == "TRANSCRIPT_BINDING_MISMATCH"
    asyncio.run(scenario())


def test_each_campaign_path_has_isolated_authoritative_session():
    async def scenario():
        Runner.instances.clear()
        application = app()
        async with client(application) as http:
            meta = (await http.get("/v3/metadata")).json()
            a = (await http.post("/v3/sessions", json=session_request(meta))).json()
            b = (await http.post("/v3/sessions", json=session_request(meta))).json()
            assert a["path_id"] != b["path_id"] and a["session_id"] != b["session_id"]
            reused = await http.post("/v3/sessions", json=session_request(meta, path_id=a["path_id"]))
            assert reused.json()["error"]["code"] == "PATH_SESSION_CONFLICT"
            for session in (a, b):
                request = turn_request(meta, session, 1, message=session["path_id"])
                await http.post(session["turn_path"], json=request)
                await settle(application, session["session_id"], request["turn_id"])
                result = (await http.get(f'{session["turn_path"]}/{request["turn_id"]}')).json()["result"]
                assert result["answer"].startswith("1:")
            assert Runner.instances[0].history != Runner.instances[1].history
    asyncio.run(scenario())


def test_simultaneous_turns_cancel_close_and_cleanup():
    async def scenario():
        Runner.block, Runner.entered = asyncio.Event(), asyncio.Event()
        application = app()
        async with client(application) as http:
            meta = (await http.get("/v3/metadata")).json()
            session = (await http.post("/v3/sessions", json=session_request(meta))).json()
            first = turn_request(meta, session, 1)
            assert (await http.post(session["turn_path"], json=first)).status_code == 202
            await asyncio.wait_for(Runner.entered.wait(), 2)
            second = turn_request(meta, session, 2)
            assert (await http.post(session["turn_path"], json=second)).json()["error"]["code"] == "TURN_IN_PROGRESS"
            cancelled = (await http.post(session["cancel_path"])).json()
            assert cancelled["state"] == "cancel_requested"
            await settle(application, session["session_id"], first["turn_id"])
            assert (await http.get(session["session_path"])).json()["state"] == "cancelled"
            assert application.state.conversations.sessions[session["session_id"]].runner.closed
        Runner.block = Runner.entered = None
    asyncio.run(scenario())


def test_expiry_lost_response_restart_and_no_replay_recovery():
    async def scenario():
        # Capability schema has a 30-second floor; move the stored deadline to test deterministic lazy expiry.
        first_app = app()
        async with client(first_app) as http:
            meta = (await http.get("/v3/metadata")).json()
            session = (await http.post("/v3/sessions", json=session_request(meta))).json()
            request = turn_request(meta, session, 1)
            accepted = (await http.post(session["turn_path"], json=request)).json()
            await settle(first_app, session["session_id"], request["turn_id"])
            # A lost POST response is recovered only through the stable status receipt.
            assert (await http.get(accepted["status_path"])).json()["state"] == "completed"
            stored = first_app.state.conversations.sessions[session["session_id"]]
            stored.expires_at = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
            assert (await http.get(session["session_path"])).json()["state"] == "expired"
            assert stored.runner.closed
        restarted = app()
        async with client(restarted) as http:
            new_meta = (await http.get("/v3/metadata")).json()
            assert new_meta["adapter_instance_id"] != meta["adapter_instance_id"]
            missing = await http.get(accepted["status_path"])
            assert missing.status_code == 404 and "replay" in missing.json()["error"]["message"]
            old_bound = await http.post("/v3/sessions", json=session_request(meta, session["session_id"], session["path_id"]))
            assert old_bound.json()["error"]["code"] == "ADAPTER_INSTANCE_CHANGED"
    asyncio.run(scenario())


def test_evidence_tampering_context_bound_and_explicit_close_fail_closed():
    async def scenario():
        Runner.tamper = True
        application = app(context=1000)
        async with client(application) as http:
            meta = (await http.get("/v3/metadata")).json()
            session = (await http.post("/v3/sessions", json=session_request(meta))).json()
            request = turn_request(meta, session, 1, message="evidence")
            await http.post(session["turn_path"], json=request)
            await settle(application, session["session_id"], request["turn_id"])
            terminal = (await http.get(f'{session["turn_path"]}/{request["turn_id"]}')).json()
            assert terminal["state"] == "failed" and terminal["adapter_error"]["code"] == "ADAPTER_TURN_ERROR"
            assert len(application.state.conversations.sessions[session["session_id"]].runner.history) == 1
            assert (await http.get(session["session_path"])).json()["state"] == "uncertain"
            assert application.state.conversations.sessions[session["session_id"]].runner.closed
            Runner.tamper = False
            current = (await http.post("/v3/sessions", json=session_request(meta))).json()
            too_large = turn_request(meta, current, 1, message="x" * 1001)
            assert (await http.post(current["turn_path"], json=too_large)).json()["error"]["code"] == "CONTEXT_LIMIT_REACHED"
            closed = (await http.post(current["close_path"])).json()
            assert closed["state"] == "closed"
            assert application.state.conversations.sessions[current["session_id"]].runner.closed
        Runner.tamper = False
    try:
        asyncio.run(scenario())
    finally:
        Runner.tamper = False
