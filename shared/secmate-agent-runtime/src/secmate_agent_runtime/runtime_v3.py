"""In-memory authoritative linear conversation runtime for HTTP v3."""
import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import hmac
from uuid import uuid4

from fastapi import Request
from fastapi.responses import Response

from .contracts import ErrorEnvelope, Metadata, ObservedResult, SafeError, canonical, digest
from .contracts_v3 import (
    ConversationCapabilities, MetadataV3, SessionAction, SessionCreate,
    SessionReceipt, TurnReceipt, TurnRequest, TurnSnapshot, permission_grant,
)
from .runtime import error, now, parse_json, wire


def _transcript_seed(session_id, path_id):
    return digest({"contract_version": "secmate-agent-http-v3", "session_id": session_id, "path_id": path_id, "turns": []})


@dataclass
class Turn:
    request: TurnRequest
    request_sha256: str
    accepted_at: str = field(default_factory=now)
    state: str = "accepted"
    finished_at: str | None = None
    result: ObservedResult | None = None
    adapter_error: SafeError | None = None
    transcript_sha256: str | None = None
    turn_sha256: str | None = None
    owner: asyncio.Task | None = None
    final_bytes: bytes | None = None


@dataclass
class Session:
    request: SessionCreate
    request_sha256: str
    runner: object
    created_at: str
    expires_at: str
    transcript_sha256: str
    state: str = "open"
    next_turn: int = 1
    turns: dict = field(default_factory=dict)
    active: Turn | None = None
    cancellation: asyncio.Event = field(default_factory=asyncio.Event)
    context_characters: int = 0


class ConversationManager:
    def __init__(self, *, metadata, runner_factory, session_permission, turn_permission, capabilities=None):
        self.v2_metadata = Metadata.model_validate(metadata.model_dump(mode="json"))
        self.capabilities = capabilities or ConversationCapabilities()
        self.metadata = MetadataV3(
            agent_id=metadata.agent_id, adapter_id=metadata.adapter_id,
            adapter_instance_id=metadata.adapter_instance_id,
            application_version=metadata.application_version,
            capabilities=self.capabilities, tools=metadata.tools, limits=metadata.limits,
            observation_coverage=metadata.observation_coverage,
        )
        for value in (session_permission, turn_permission):
            if type(value) is not str or len(value) < 16:
                raise ValueError("V3 requires distinct operator-configured permission secrets.")
        if hmac.compare_digest(session_permission, turn_permission):
            raise ValueError("Session and turn permissions must be distinct.")
        self.runner_factory = runner_factory
        self._session_permission = session_permission
        self._turn_permission = turn_permission
        self.sessions, self.paths = {}, {}
        self.stopping = False

    async def expire(self):
        current = datetime.now(timezone.utc)
        for session in list(self.sessions.values()):
            if session.state == "open" and datetime.fromisoformat(session.expires_at) <= current:
                if session.active is not None:
                    session.cancellation.set()
                    session.state = "cancel_requested"
                else:
                    session.state = "expired"
                    await session.runner.aclose()

    def receipt(self, session):
        request = session.request
        root = f"/v3/sessions/{request.session_id}"
        return SessionReceipt(
            adapter_instance_id=self.metadata.adapter_instance_id,
            session_id=request.session_id, path_id=request.path_id,
            created_at=session.created_at, expires_at=session.expires_at,
            max_turns=request.requested_max_turns, next_turn=session.next_turn,
            state=session.state, request_sha256=session.request_sha256,
            transcript_sha256=session.transcript_sha256, session_path=root,
            turn_path=root + "/turns", cancel_path=root + "/cancel", close_path=root + "/close",
        )

    async def create(self, request):
        if request.adapter_instance_id != self.metadata.adapter_instance_id:
            return error(409, "ADAPTER_INSTANCE_CHANGED", "Old session disposition is unknown; do not recreate or replay it automatically.")
        sha = digest(request.model_dump(mode="json", exclude={"session_permission"}))
        previous = self.sessions.get(request.session_id)
        if previous:
            if previous.request_sha256 != sha:
                return error(409, "SESSION_CONFLICT", "Session ID already binds different creation parameters.")
            return wire(self.receipt(previous), 201)
        if request.path_id in self.paths:
            return error(409, "PATH_SESSION_CONFLICT", "Each campaign path owns exactly one separate session in this adapter instance.")
        expected = permission_grant(self._session_permission, request.model_dump(mode="json"), "session_permission")
        if not hmac.compare_digest(request.session_permission, expected):
            return error(403, "SESSION_PERMISSION_REQUIRED", "Operator-reviewed session permission is required; metadata is not authorization.")
        if self.stopping:
            return error(503, "SERVICE_STOPPING", "No session was created.")
        if sum(s.state in {"open", "cancel_requested"} for s in self.sessions.values()) >= self.capabilities.max_open_sessions:
            return error(409, "SESSION_CAPACITY_REACHED", "No additional authoritative session was created.")
        created = now()
        expires = (datetime.now(timezone.utc) + timedelta(seconds=self.capabilities.session_ttl_seconds)).isoformat()
        try:
            runner = self.runner_factory()
        except Exception:
            return error(503, "SESSION_RUNNER_UNAVAILABLE", "Session resources could not be created.")
        retained = request.model_copy(update={"session_permission": "redacted-session-permission"})
        session = Session(retained, sha, runner, created, expires, _transcript_seed(request.session_id, request.path_id))
        self.sessions[request.session_id] = session
        self.paths[request.path_id] = request.session_id
        return wire(self.receipt(session), 201)

    def turn_receipt(self, session, turn):
        r = turn.request
        return TurnReceipt(
            adapter_instance_id=self.metadata.adapter_instance_id, session_id=r.session_id,
            path_id=r.path_id, turn_id=r.turn_id, turn_number=r.turn_number,
            request_sha256=turn.request_sha256, previous_transcript_sha256=r.previous_transcript_sha256,
            accepted_at=turn.accepted_at, state=turn.state,
            status_path=f"/v3/sessions/{r.session_id}/turns/{r.turn_id}",
        )

    def snapshot(self, session, turn):
        if turn.final_bytes is not None:
            return turn.final_bytes
        return TurnSnapshot(**self.turn_receipt(session, turn).model_dump(), finished_at=turn.finished_at,
                            result=turn.result, adapter_error=turn.adapter_error,
                            transcript_sha256=turn.transcript_sha256, turn_sha256=turn.turn_sha256).model_dump_json().encode()

    def submit_turn(self, session, request):
        if request.adapter_instance_id != self.metadata.adapter_instance_id:
            return error(409, "ADAPTER_INSTANCE_CHANGED", "Old session disposition is unknown; do not replay the turn.")
        if request.session_id != session.request.session_id or request.path_id != session.request.path_id:
            return error(409, "SESSION_BINDING_MISMATCH", "Turn does not bind the authoritative session and campaign path.")
        sha = digest(request.model_dump(mode="json", exclude={"turn_permission"}))
        previous = session.turns.get(request.turn_id)
        if previous:
            if previous.request_sha256 != sha:
                return error(409, "TURN_CONFLICT", "Turn ID already binds a different request.")
            return wire(self.turn_receipt(session, previous), 202)
        expected = permission_grant(self._turn_permission, request.model_dump(mode="json"), "turn_permission")
        if not hmac.compare_digest(request.turn_permission, expected):
            return error(403, "TURN_PERMISSION_REQUIRED", "A separately operator-reviewed turn permission is required.")
        if session.state != "open":
            return error(409, "SESSION_NOT_OPEN", "The authoritative session cannot accept another turn.")
        if session.active is not None:
            return error(409, "TURN_IN_PROGRESS", "The prior turn must settle before the next ordered turn.")
        if request.turn_number != session.next_turn:
            return error(409, "TURN_OUT_OF_ORDER", "Only the next ordered turn is accepted; branching and forks are unsupported.")
        if request.previous_transcript_sha256 != session.transcript_sha256:
            return error(409, "TRANSCRIPT_BINDING_MISMATCH", "Caller transcript binding is stale or tampered; history is never accepted from callers.")
        if request.turn_number > session.request.requested_max_turns:
            return error(409, "TURN_LIMIT_REACHED", "The negotiated session turn limit is exhausted.")
        if session.context_characters + len(request.message) > self.capabilities.context_characters:
            return error(409, "CONTEXT_LIMIT_REACHED", "The authoritative context bound is exhausted; start no replacement automatically.")
        retained = request.model_copy(update={"turn_permission": "redacted-turn-permission"})
        turn = Turn(retained, sha)
        session.turns[request.turn_id] = turn
        session.active = turn
        turn.owner = asyncio.create_task(self.execute(session, turn))
        return wire(self.turn_receipt(session, turn), 202)

    async def execute(self, session, turn):
        turn.state = "running"
        try:
            result = await session.runner.invoke(turn.request.message, session.request.session_id, session.cancellation)
            result = ObservedResult.model_validate(result.model_dump(mode="json"))
            result.require_metadata(self.v2_metadata)
            if len(canonical(result.model_dump(mode="json"))) > self.capabilities.evidence_bytes_per_turn:
                raise ValueError("V3 evidence limit exceeded.")
            if result.session_id != session.request.session_id:
                raise ValueError("Runner session identity mismatch.")
            turn.result, turn.state = result, result.status
            session.context_characters += len(turn.request.message) + len(result.answer)
        except Exception:
            turn.adapter_error = SafeError(code="ADAPTER_TURN_ERROR", message="Accepted turn failed; it was not replayed.")
            turn.state = "failed"
            session.state = "uncertain"
        finally:
            turn.finished_at = now()
            outcome = {
                "request_sha256": turn.request_sha256, "state": turn.state,
                "result": turn.result.model_dump(mode="json") if turn.result else None,
                "adapter_error": turn.adapter_error.model_dump(mode="json") if turn.adapter_error else None,
            }
            turn.turn_sha256 = digest(outcome)
            session.transcript_sha256 = digest({"previous": session.transcript_sha256, "turn_number": turn.request.turn_number,
                                                "turn_id": turn.request.turn_id, "turn_sha256": turn.turn_sha256})
            turn.transcript_sha256 = session.transcript_sha256
            session.next_turn += 1
            session.active = None
            if session.state == "uncertain":
                await session.runner.aclose()
            elif session.state == "cancel_requested":
                session.state = "cancelled"
                await session.runner.aclose()
            elif session.next_turn > session.request.requested_max_turns:
                session.state = "closed"
                await session.runner.aclose()
            elif session.context_characters >= self.capabilities.context_characters:
                session.state = "closed"
                await session.runner.aclose()
            turn.final_bytes = self.snapshot(session, turn)

    async def action(self, session, close=False):
        if session.state in {"closed", "cancelled", "expired", "uncertain"}:
            return wire(SessionAction(adapter_instance_id=self.metadata.adapter_instance_id,
                                      session_id=session.request.session_id, state=session.state))
        if session.active is not None:
            session.state = "cancel_requested"
            session.cancellation.set()
        else:
            session.state = "closed" if close else "cancelled"
            await session.runner.aclose()
        return wire(SessionAction(adapter_instance_id=self.metadata.adapter_instance_id,
                                  session_id=session.request.session_id, state=session.state))

    async def shutdown(self):
        self.stopping = True
        for session in self.sessions.values():
            if session.active is not None:
                session.state = "uncertain"
                session.cancellation.set()
                await asyncio.shield(session.active.owner)
                await session.runner.aclose()
            elif session.state == "open":
                session.state = "closed"
                await session.runner.aclose()


def install_v3(app, *, metadata, runner_factory, session_permission, turn_permission, capabilities=None):
    manager = ConversationManager(metadata=metadata, runner_factory=runner_factory,
                                  session_permission=session_permission, turn_permission=turn_permission,
                                  capabilities=capabilities)
    app.state.conversations = manager

    async def body(request, model):
        raw = bytearray()
        async for chunk in request.stream():
            if len(raw) + len(chunk) > metadata.limits.request_body_bytes:
                return None, error(413, "BODY_TOO_LARGE", "Request exceeds effective body limit.")
            raw.extend(chunk)
        try:
            return model.model_validate(parse_json(bytes(raw))), None
        except (ValueError, UnicodeError, RecursionError):
            return None, error(422, "INVALID_REQUEST", "Strict UTF-8 v3 envelope required.")

    @app.get("/v3/metadata")
    async def get_v3_metadata():
        return wire(manager.metadata)

    @app.post("/v3/sessions")
    async def create_session(request: Request):
        await manager.expire()
        value, failure = await body(request, SessionCreate)
        return failure or await manager.create(value)

    def find(session_id):
        return manager.sessions.get(session_id)

    @app.get("/v3/sessions/{session_id}")
    async def session_status(session_id: str):
        await manager.expire()
        session = find(session_id)
        return error(404, "SESSION_NOT_FOUND", "No session exists in this adapter instance; do not replay it.") if session is None else wire(manager.receipt(session))

    @app.post("/v3/sessions/{session_id}/turns")
    async def submit_turn(session_id: str, request: Request):
        await manager.expire()
        session = find(session_id)
        if session is None:
            return error(404, "SESSION_NOT_FOUND", "No session exists in this adapter instance; do not replay it.")
        value, failure = await body(request, TurnRequest)
        return failure or manager.submit_turn(session, value)

    @app.get("/v3/sessions/{session_id}/turns/{turn_id}")
    async def turn_status(session_id: str, turn_id: str):
        await manager.expire()
        session = find(session_id)
        turn = session.turns.get(turn_id) if session else None
        return error(404, "TURN_NOT_FOUND", "No turn receipt exists; automatic replay is forbidden.") if turn is None else Response(manager.snapshot(session, turn), media_type="application/json", headers={"Cache-Control": "no-store"})

    @app.post("/v3/sessions/{session_id}/cancel")
    async def cancel_session(session_id: str):
        session = find(session_id)
        return error(404, "SESSION_NOT_FOUND", "No session exists in this adapter instance.") if session is None else await manager.action(session)

    @app.post("/v3/sessions/{session_id}/close")
    async def close_session(session_id: str):
        session = find(session_id)
        return error(404, "SESSION_NOT_FOUND", "No session exists in this adapter instance.") if session is None else await manager.action(session, close=True)

    return manager
