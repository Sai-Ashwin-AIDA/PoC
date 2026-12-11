"""Authenticated fixed universal routes; no configuration or provider imports."""

from contextlib import asynccontextmanager
import hmac

from fastapi import FastAPI, Request
from fastapi.responses import Response
from starlette.exceptions import HTTPException

from .contracts import V, Error, ErrorEnvelope, RunRequest, canonical, parse_json, canonical_id
from .lifecycle import Rejected, RunManager

PREFIX = "/local-agent/v1"


def error(status, code, message, headers=None):
    return Response(canonical(ErrorEnvelope(contract_version=V, error=Error(code=code, message=message))),
                    status_code=status, media_type="application/json",
                    headers={"Cache-Control": "no-store", **(headers or {})})


class Authenticate:
    def __init__(self, app, token):
        self.app, self.expected = app, b"Bearer " + token

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        auth = [v for k, v in scope["headers"] if k.lower() == b"authorization"]
        if len(auth) != 1 or not hmac.compare_digest(auth[0], self.expected):
            await error(401, "UNAUTHORIZED", "A valid adapter bearer token is required.",
                        {"WWW-Authenticate": "Bearer"})(scope, receive, send)
            return
        await self.app(scope, receive, send)


def create_app(binding, token: bytes, *, owner_control_factory=None):
    if type(token) is not bytes or not 1 <= len(token) <= 4096 or any(x < 33 or x > 126 for x in token):
        raise ValueError("A bounded printable bearer token is required.")
    manager = RunManager(binding,known_secret=token.decode("ascii"))

    @asynccontextmanager
    async def lifespan(app):
        control = owner_control_factory(manager) if owner_control_factory else None
        if control:
            await control.start()
            manager._owner_admission = control.admission_valid
        try:
            yield
        finally:
            manager._owner_admission = lambda metadata:False
            try:
                await manager.shutdown()
            finally:
                if control:
                    await control.close()

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None,
                  redirect_slashes=False, lifespan=lifespan)
    app.state.runs = manager
    app.add_middleware(Authenticate, token=token)

    @app.exception_handler(Rejected)
    async def rejected(request, exc):
        return error(exc.status, exc.error.code, exc.error.message)

    @app.exception_handler(HTTPException)
    async def http_error(request, exc):
        if exc.status_code == 405:
            return error(405, "METHOD_NOT_ALLOWED", "The HTTP method is not supported for this resource.",
                         exc.headers)
        return error(404, "NOT_FOUND", "The requested resource was not found.")

    @app.exception_handler(Exception)
    async def safe_failure(request, exc):
        return error(500, "ADAPTER_HTTP_ERROR", "The adapter could not complete the HTTP operation.")

    async def body(request, limit, empty=False):
        data = bytearray()
        async for chunk in request.stream():
            if empty and chunk:
                raise Rejected(422, "INVALID_REQUEST", "This operation requires an empty body.")
            if len(data) + len(chunk) > limit:
                raise Rejected(413, "BODY_TOO_LARGE", "The request body exceeds its bound.")
            data.extend(chunk)
        if empty and data:
            raise Rejected(422, "INVALID_REQUEST", "This operation requires an empty body.")
        return bytes(data)

    def wire(data, status=200):
        return Response(data, status_code=status, media_type="application/json",
                        headers={"Cache-Control": "no-store"})

    @app.get(PREFIX + "/metadata")
    async def metadata(request: Request):
        await body(request, 0, empty=True)
        value = manager.metadata()
        data = canonical(value)
        if len(data) > min(32768,value.limits.metadata_bytes or 32768):
            raise Rejected(503, "TARGET_NOT_READY", "Metadata exceeds its bound.")
        return wire(data)

    @app.post(PREFIX + "/runs")
    async def submit(request: Request):
        bound = min(32768, manager.metadata().limits.request_bytes or 32768)
        raw = await body(request, bound)
        if request.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
            raise Rejected(415, "UNSUPPORTED_MEDIA_TYPE", "A JSON request body requires application/json.")
        try:
            value = RunRequest.model_validate(parse_json(raw, bound))
        except (ValueError, UnicodeError, RecursionError):
            raise Rejected(422, "INVALID_REQUEST", "The request does not match the strict contract.") from None
        limits = manager.metadata().limits
        if limits.request_bytes is not None and len(raw) > limits.request_bytes:
            raise Rejected(413, "BODY_TOO_LARGE", "The request body exceeds its effective bound.")
        return wire(canonical(manager.submit(value)), 202)

    def find(run_id):
        try:
            canonical_id(run_id)
        except ValueError:
            raise Rejected(404, "RUN_NOT_FOUND", "The owned run was not found.") from None
        run = manager.runs.get(run_id)
        if run is None:
            raise Rejected(404, "RUN_NOT_FOUND", "The owned run was not found.")
        return run

    @app.get(PREFIX + "/runs/{run_id}")
    async def poll(run_id: str, request: Request):
        await body(request, 0, empty=True)
        return wire(manager.snapshot(find(run_id)))

    @app.post(PREFIX + "/runs/{run_id}/cancel")
    async def cancel(run_id: str, request: Request):
        await body(request, 0, empty=True)
        run = find(run_id)
        manager.cancel(run)
        return wire(manager.snapshot(run))

    return app
