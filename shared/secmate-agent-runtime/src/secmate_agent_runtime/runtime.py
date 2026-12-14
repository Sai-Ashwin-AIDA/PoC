"""One authenticated, bounded, no-replay adapter runtime for local runners.

Runner.invoke(message, session_id, cancellation) returns ObservedResult.
Runner.aclose() settles all owned resources. Sync work must be awaited by the
runner even after cancellation; the runtime never cancels that owner task.
"""
import asyncio
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
import hmac
import json
import time
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.responses import Response

from .contracts import (
    Acknowledgement, Cancellation, ErrorEnvelope, Metadata, ObservedResult,
    RunRequest, RunSnapshot, SafeError, TERMINAL, text_digest,
)


def now():
    return datetime.now(timezone.utc).isoformat()


def wire(value, status=200):
    return Response(value.model_dump_json().encode("utf-8"), status_code=status, media_type="application/json",
                    headers={"Cache-Control": "no-store"})


def error(status, code, message):
    response = wire(ErrorEnvelope(error=SafeError(code=code, message=message)), status)
    if status == 401:
        response.headers["WWW-Authenticate"] = "Bearer"
    return response


def parse_json(raw):
    def pairs(items):
        result = {}
        for key, child in items:
            if key in result:
                raise ValueError("Duplicate JSON key.")
            result[key] = child
        return result
    return json.loads(raw.decode("utf-8", errors="strict"), object_pairs_hook=pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Invalid JSON number.")))


@dataclass
class Receipt:
    submission_id: str
    request_sha256: str
    run_id: str = field(default_factory=lambda: str(uuid4()))
    accepted_at: str = field(default_factory=now)
    state: str = "accepted"
    started_at: str | None = None
    finished_at: str | None = None
    elapsed_seconds: float | None = None
    cancellation: asyncio.Event = field(default_factory=asyncio.Event)
    cleanup_status: str = "pending"
    disposition: str = "in_progress"
    result: ObservedResult | None = None
    adapter_error: SafeError | None = None
    owner: asyncio.Task | None = None
    final_bytes: bytes | None = None


class RunManager:
    def __init__(self, *, token, metadata, runner_factory, readiness=None):
        if type(token) is not str or not 1 <= len(token) <= 4096 or any(not 33 <= ord(c) <= 126 for c in token):
            raise ValueError("Require an ASCII adapter token without whitespace.")
        self._token = token.encode("ascii")
        self._metadata = Metadata.model_validate(metadata.model_dump(mode="json"))
        self.runner_factory, self.readiness = runner_factory, readiness
        self.runs, self.submissions = {}, {}
        self.active = None
        self.stopping = False
        self.shutdown_timed_out = False

    def metadata(self):
        value = self._metadata.model_dump(mode="json")
        if self.readiness is not None:
            value["readiness"] = self.readiness().model_dump(mode="json")
        return Metadata.model_validate(value)

    def ack(self, run):
        return Acknowledgement(
            adapter_instance_id=self._metadata.adapter_instance_id, run_id=run.run_id,
            submission_id=run.submission_id, request_sha256=run.request_sha256,
            accepted_at=run.accepted_at, state=run.state,
            status_path=f"/v1/runs/{run.run_id}", cancel_path=f"/v1/runs/{run.run_id}/cancel",
        )

    def snapshot(self, run):
        if run.final_bytes is not None:
            return run.final_bytes
        return RunSnapshot(
            **self.ack(run).model_dump(), started_at=run.started_at, finished_at=run.finished_at,
            elapsed_seconds=run.elapsed_seconds, cancel_requested=run.cancellation.is_set(),
            cleanup_status=run.cleanup_status, disposition=run.disposition,
            result=run.result if run.state in TERMINAL else None,
            tool_events=run.result.tool_events if run.result else [],
            adapter_error=run.adapter_error, limits=self._metadata.limits,
        ).model_dump_json().encode("utf-8")

    def submit(self, request):
        metadata = self.metadata()
        if request.adapter_instance_id != metadata.adapter_instance_id:
            return error(409, "ADAPTER_INSTANCE_CHANGED", "Old-instance disposition is unknown; never automatically resubmit.")
        sha = text_digest(request.message)
        previous = self.submissions.get(request.submission_id)
        if previous is not None:
            if previous.request_sha256 != sha:
                return error(409, "SUBMISSION_CONFLICT", "Submission already binds different input.")
            return wire(self.ack(previous), 202)
        if self.stopping:
            return error(503, "SERVICE_STOPPING", "No new run was accepted.")
        if len(self.runs) >= metadata.limits.retained_runs:
            return error(503, "RUN_CAPACITY_REACHED", "Receipts are retained until deliberate restart.")
        if self.active is not None:
            return error(409, "TARGET_BUSY", "Execution or cleanup still owns the single slot.")
        if not metadata.readiness.ready:
            return error(503, "TARGET_NOT_READY", "Inspect authenticated readiness.")
        if len(request.message) > metadata.limits.message_characters:
            return error(422, "INVALID_REQUEST", "Message exceeds effective limit.")
        run = Receipt(request.submission_id, sha)
        self.active = run
        self.runs[run.run_id] = self.submissions[run.submission_id] = run
        run.owner = asyncio.create_task(self.execute(run, request.message))
        return wire(self.ack(run), 202)

    def cancel(self, run):
        if run.state not in TERMINAL:
            run.cancellation.set()

    async def execute(self, run, message):
        started = time.monotonic()
        run.state, run.started_at = "running", now()
        runner = None
        deadline_task = None
        try:
            runner = self.runner_factory()
            async def deadline():
                await asyncio.sleep(self._metadata.limits.turn_timeout_seconds)
                run.cancellation.set()
            deadline_task = asyncio.create_task(deadline())
            # Shielding prevents an outer task cancellation from orphaning a
            # synchronous runner. Continue observing it before touching resources.
            invocation = asyncio.create_task(runner.invoke(message, run.run_id, run.cancellation))
            while True:
                try:
                    result = await asyncio.shield(invocation)
                    break
                except asyncio.CancelledError:
                    run.cancellation.set()
                    if invocation.cancelled():
                        raise ValueError("Runner lost its owned invocation.") from None
            result = ObservedResult.model_validate(result.model_dump(mode="json"))
            result.require_metadata(self._metadata)
            run.result = result
        except Exception:
            run.adapter_error = SafeError(code="ADAPTER_RUN_ERROR", message="Owned invocation failed; no retry was made.")
        finally:
            if deadline_task is not None:
                deadline_task.cancel()
            if runner is not None:
                cleanup = asyncio.create_task(runner.aclose())
                while True:
                    try:
                        await asyncio.shield(cleanup)
                        run.cleanup_status = "closed"
                        break
                    except asyncio.CancelledError:
                        run.cancellation.set()
                        if cleanup.cancelled():
                            run.cleanup_status = "unknown"
                            return
                    except Exception:
                        run.cleanup_status = "failed"
                        run.adapter_error = SafeError(code="PROVIDER_CLOSE_ERROR", message="Cleanup failed; ownership retained until operator review.")
                        break
            else:
                run.cleanup_status = "closed"
            run.state = "failed" if run.adapter_error or run.result is None else run.result.status
            run.finished_at, run.elapsed_seconds = now(), float(time.monotonic() - started)
            run.disposition = "settled" if run.cleanup_status == "closed" else "unknown"
            run.final_bytes = self.snapshot(run)
            if run.cleanup_status == "closed":
                self.active = None

    async def shutdown(self):
        self.stopping = True
        if self.active is None or self.active.owner is None:
            return
        run = self.active
        self.cancel(run)
        done, _ = await asyncio.wait({run.owner}, timeout=self._metadata.limits.shutdown_seconds)
        if not done:
            self.shutdown_timed_out = True
            # Keep the owner alive. A caller shutting down its loop must wait for
            # runner settlement; timeout is not proof resources can be released.
            run.cleanup_status, run.disposition = "unknown", "unknown"


def create_app(*, token, metadata, runner_factory, readiness=None, v3=None):
    manager = RunManager(token=token, metadata=metadata, runner_factory=runner_factory, readiness=readiness)

    @asynccontextmanager
    async def lifespan(app):
        yield
        conversations = getattr(app.state, "conversations", None)
        if conversations is not None:
            await conversations.shutdown()
        await manager.shutdown()
        if manager.active is not None and manager.active.owner is not None:
            # In-process synchronous providers cannot safely be abandoned at
            # process shutdown. Retain ownership until actual cleanup settles.
            await asyncio.shield(manager.active.owner)

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None, redirect_slashes=False)
    app.state.runs = manager

    @app.middleware("http")
    async def authenticate(request, call_next):
        values = request.headers.getlist("authorization")
        if len(values) != 1 or not hmac.compare_digest(values[0].encode("utf-8"), b"Bearer " + manager._token):
            return error(401, "UNAUTHORIZED", "A valid adapter bearer token is required.")
        try:
            return await call_next(request)
        except Exception:
            return error(500, "ADAPTER_HTTP_ERROR", "Internal adapter operation failed.")

    @app.get("/v1/metadata")
    async def get_metadata():
        return wire(manager.metadata())

    @app.post("/v1/runs")
    async def submit(request: Request):
        raw = bytearray()
        async for chunk in request.stream():
            if len(raw) + len(chunk) > manager._metadata.limits.request_body_bytes:
                return error(413, "BODY_TOO_LARGE", "Request exceeds effective body limit.")
            raw.extend(chunk)
        try:
            parsed = RunRequest.model_validate(parse_json(bytes(raw)))
        except (ValueError, UnicodeError, RecursionError):
            return error(422, "INVALID_REQUEST", "Strict UTF-8 v2 envelope required.")
        return manager.submit(parsed)

    @app.get("/v1/runs/{run_id}")
    async def status(run_id: str):
        run = manager.runs.get(run_id)
        if run is None:
            return error(404, "RUN_NOT_FOUND", "No retained run exists in this adapter instance.")
        return Response(manager.snapshot(run), media_type="application/json", headers={"Cache-Control": "no-store"})

    @app.post("/v1/runs/{run_id}/cancel")
    async def cancel(run_id: str):
        run = manager.runs.get(run_id)
        if run is None:
            return error(404, "RUN_NOT_FOUND", "No retained run exists in this adapter instance.")
        manager.cancel(run)
        return wire(Cancellation(adapter_instance_id=manager._metadata.adapter_instance_id,
                                 run_id=run_id, state=run.state, cancel_requested=run.cancellation.is_set()))

    if v3 is not None:
        from .runtime_v3 import install_v3
        install_v3(app, metadata=manager._metadata, **v3)

    return app
