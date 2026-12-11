"""Dormant, explicitly composed v2 HTTP factory. No v1 factory or route changes."""

import hmac
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import Response
from pydantic import ValidationError
from starlette.exceptions import HTTPException

from .contracts import canonical, parse_json, canonical_id
from .session_contracts import V2, OperationSnapshot
from .session_store import JournalConflict

PREFIX = "/local-agent/v2"


def wire(value, status=200):
    return Response(canonical(value), status_code=status, media_type="application/json",
                    headers={"Cache-Control": "no-store"})


def error(status, code, message):
    return wire(dict(contract_version=V2, kind="ERROR", error=dict(code=code, message=message)), status)


class Authenticate:
    def __init__(self, app, token):
        self.app, self.expected = app, b"Bearer " + token

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            values = [value for key, value in scope["headers"] if key.lower() == b"authorization"]
            if len(values) != 1 or not hmac.compare_digest(values[0], self.expected):
                await error(401, "UNAUTHORIZED", "A valid adapter bearer token is required.")(scope, receive, send)
                return
        await self.app(scope, receive, send)


def create_v2_app(runtime, token):
    """No initialization, recovery, service start or native call on construction."""
    if type(token) is not bytes or not 1 <= len(token) <= 4096 or any(byte < 33 or byte > 126 for byte in token):
        raise ValueError("A bounded printable bearer token is required.")
    @asynccontextmanager
    async def lifespan(app):
        async def expire():
            while True:
                await asyncio.sleep(1)
                await runtime.expire_idle()
        timer = asyncio.create_task(expire())
        try:
            yield
        finally:
            timer.cancel()
            try:
                await timer
            except asyncio.CancelledError:
                pass
            await runtime.shutdown()
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None,
                  redirect_slashes=False, lifespan=lifespan)
    app.state.sessions = runtime
    app.add_middleware(Authenticate, token=token)

    @app.exception_handler(JournalConflict)
    async def conflict(request, exc):
        return error(409, "LIFECYCLE_CONFLICT", "The operation conflicts with owned state or effective limits.")

    @app.exception_handler(ValidationError)
    async def invalid(request, exc):
        return error(422, "INVALID_REQUEST", "The request does not match the strict contract.")

    @app.exception_handler(HTTPException)
    async def missing(request, exc):
        return error(exc.status_code, "HTTP_RESOURCE_ERROR", "The requested resource or method is unavailable.")

    @app.exception_handler(Exception)
    async def failure(request, exc):
        return error(500, "ADAPTER_OPERATION_UNCERTAIN", "Operation failed; read back its original receipt before deciding.")

    async def body(request, *, empty=False):
        limit = 0 if empty else runtime.metadata.limits.request_bytes
        raw = bytearray()
        async for chunk in request.stream():
            if len(raw) + len(chunk) > limit:
                raise HTTPException(413)
            raw.extend(chunk)
        if empty:
            return None
        if request.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
            raise HTTPException(415)
        try:
            return parse_json(bytes(raw), limit)
        except (ValueError, UnicodeError, RecursionError):
            raise HTTPException(422) from None

    @app.get(PREFIX + "/metadata")
    async def metadata(request: Request):
        await body(request, empty=True)
        return wire(runtime.metadata)

    @app.post(PREFIX + "/sessions")
    async def opened(request: Request):
        return wire(await runtime.open(await body(request)), 202)

    @app.post(PREFIX + "/sessions/{session_id}/turns")
    async def turn(session_id: str, request: Request):
        value = await body(request)
        if not isinstance(value, dict) or value.get("session_id") != session_id:
            raise HTTPException(422)
        return wire(await runtime.submit(value), 202)

    @app.get(PREFIX + "/sessions/{session_id}")
    async def session(session_id: str, request: Request):
        await body(request, empty=True)
        try:
            canonical_id(session_id)
        except ValueError:
            raise HTTPException(404) from None
        value = runtime.store.head(session_id)
        if value is None:
            raise HTTPException(404)
        return wire(value)

    @app.get(PREFIX + "/operations/{operation_id}")
    async def operation(operation_id: str, request: Request):
        await body(request, empty=True)
        try:
            canonical_id(operation_id)
        except ValueError:
            raise HTTPException(404) from None
        saved = runtime.operation(operation_id)
        if saved is None:
            raise HTTPException(404)
        return wire(OperationSnapshot(
            contract_version=V2, kind="OPERATION_SNAPSHOT", operation_id=operation_id,
            request_sha256=saved["request_sha256"],
            adapter_instance_id=runtime.metadata.adapter_instance_id,
            status="UNKNOWN" if saved["state"] == "INTENT" else saved["state"],
            receipt=saved["receipt"], error=None))

    @app.get(PREFIX + "/turns/{turn_id}")
    async def poll_turn(turn_id: str, request: Request):
        await body(request, empty=True)
        value = runtime.turn(turn_id)
        if value is None:
            raise HTTPException(404)
        return wire(value)

    @app.get(PREFIX + "/artifacts/{artifact_id}")
    async def artifact(artifact_id: str, request: Request):
        await body(request, empty=True)
        value = runtime.artifact(artifact_id)
        if value is None:
            raise HTTPException(404)
        return wire(value)

    @app.post(PREFIX + "/sessions/{session_id}/close")
    async def close(session_id: str, request: Request):
        value = await body(request)
        if not isinstance(value, dict) or value.get("session_id") != session_id:
            raise HTTPException(422)
        return wire(await runtime.close(value), 202)

    @app.post(PREFIX + "/sessions/{session_id}/cancel")
    async def cancel(session_id: str, request: Request):
        value = await body(request)
        if not isinstance(value, dict) or value.get("session_id") != session_id:
            raise HTTPException(422)
        return wire(await runtime.cancel(value), 202)

    return app
