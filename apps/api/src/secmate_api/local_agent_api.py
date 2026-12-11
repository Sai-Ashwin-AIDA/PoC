"""Explicit universal API boundary. No discovery or implicit target checks."""

import re

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute

from .local_agent_contracts import R, A, ContractError, parse_json
from .local_agent_store import LocalStoreError

MESSAGES = {
    "LOCAL_CONFIRMATION_REQUIRED":"Trusted local confirmation is required.",
    "METHOD_NOT_ALLOWED":"The HTTP method is not supported for this resource.",
    "UNSUPPORTED_MEDIA_TYPE":"A JSON request body requires application/json.",
    "INVALID_REQUEST":"The request does not match the approved contract.",
    "INVALID_QUERY":"The query does not match the approved contract.",
    "BODY_TOO_LARGE":"The request body exceeds its approved bound.",
    "REGISTRATION_NOT_FOUND":"The registration was not found.",
    "REGISTRY_UNAVAILABLE":"Universal registration storage is unavailable.",
    "CONNECTION_CHECK_BUSY":"Connection or execution ownership is active.",
    "LOCAL_AGENT_API_ERROR":"The universal API operation failed safely.",
    "TARGET_UNAVAILABLE":"The target metadata endpoint is unavailable. Start the registered agent and check its connection. No assessment was created.",
    "TARGET_NOT_READY":"The target is running but execution is disabled. Complete its current owner-local startup acknowledgment and check its connection. No assessment was created.",
    "EXECUTION_NOT_IMPLEMENTED":"Batch A is planning groundwork only. Registered-agent v2 execution is not implemented. No assessment was created.",
    "TARGET_CONTEXT_REVIEW_REQUIRED":"A separate owner-local target context approval is required.",
    "TARGET_CONTEXT_STALE":"The approved target context or configuration has changed. Review the current context locally.",
    "UNKNOWN_CATALOGUE_ID":"The selected method or risk is not in the current catalogue.",
    "INVALID_TURN_CONFIGURATION":"The selected method does not support this turn configuration.",
    "CATALOGUE_UNAVAILABLE":"The isolated worker catalogue is unavailable. No execution plan or assessment was admitted.",
    "ASSESSMENT_IDENTITY_CONFLICT":"The assessment identifier exists in conflicting sources. No source was selected.",
    "EVIDENCE_UNAVAILABLE":"Saved assessment evidence is unavailable or failed verification.",
    "STALE_ASSESSMENT_CURSOR":"Assessment list changed. Restart pagination without a cursor.",
    "PLANNING_RESOURCES_UNAVAILABLE":"Offline planning resources are missing or stale. Regenerate and review them offline; no exporter was executed.",
    "VERIFIED_METADATA_REQUIRED":"Explicitly verify the registration's current v2 metadata before approving context.",
    "REGISTRATION_IDENTITY_CONFLICT":"The registration identifier conflicts with its explicit source or stored identity.",
    "ADMISSION_IDEMPOTENCY_CONFLICT":"This configuration-recording key was accepted with a different request.",
    "ADMISSION_REVISION_CONFLICT":"The recorded configuration revision is conflicting or stale.",
    "ADMISSION_INPUT_CONFLICT":"Material configuration inputs changed. Resolve and review the current plan before recording.",
    "ADMISSION_CONFIGURATION_UNAVAILABLE":"This configuration cannot be recorded under its current capability, resource or implementation blockers.",
    "ADMISSION_ENVELOPE_INVALID":"The logical configuration envelope does not fit the selected limits. No capacity was reserved.",
    "ADMISSION_RECORD_UNAVAILABLE":"Configuration recording is unavailable or unconfirmed. No execution was permitted; inspect or replay the same recording key.",
    "ADMISSION_NOT_FOUND":"The recorded configuration was not found.",
}


def error(marker, status, code, headers=None):
    return JSONResponse(status_code=status,
        content=dict(schema_version=marker, kind="ERROR",
                     error=dict(code=code, message=MESSAGES.get(code, "The universal operation was rejected safely."))),
        headers={"Cache-Control":"no-store", **(headers or {})})


def admission_error(status, code, headers=None):
    from .local_agent_v2_validation import HOST
    return JSONResponse(status_code=status, headers={"Cache-Control":"no-store", **(headers or {})},
        content=dict(schema_version=HOST, kind="ADMISSION_ERROR", admission_state="RECORDED_NOT_EXECUTABLE",
                     execution_permitted=False, recording_confirmed=False,
                     error=dict(code=code, message=MESSAGES.get(code,"Configuration recording was rejected safely."))))


class ApiFailure(Exception):
    def __init__(self, status, code):
        self.status, self.code = status, code


async def body(request, *, empty=False):
    raw = bytearray()
    async for chunk in request.stream():
        if empty and chunk:
            raise ApiFailure(422, "INVALID_REQUEST")
        if len(raw)+len(chunk) > 16384:
            raise ApiFailure(413, "BODY_TOO_LARGE")
        raw.extend(chunk)
    if empty:
        return None
    if raw and request.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
        raise ApiFailure(415, "UNSUPPORTED_MEDIA_TYPE")
    return parse_json(bytes(raw), 16384)


def make_registration_router(registry, checks, guard, *, reviewed_spec=None, start_intent_review=None,
                              reviewed_context=None, resolve_plan=None, v2=None, v2_checks=None):
    def failure(request, status, code):
        if getattr(request.state, "host_v2", False):
            from .local_agent_v2_validation import HOST
            return JSONResponse(status_code=status, headers={"Cache-Control":"no-store"}, content=dict(
                schema_version=HOST, kind="ERROR", action_id=None, requires_explicit_resolution=False,
                error=dict(code=code, message=MESSAGES.get(code, "The v2 operation was rejected safely."))))
        return error(R, status, code)

    def selected(request, value=None):
        from .local_agent_v2_validation import HOST
        chosen = getattr(request.state, "host_v2", False) or (
            type(value) is dict and value.get("schema_version") == HOST)
        if chosen:
            request.state.host_v2 = True
            if v2 is None:
                raise ApiFailure(503, "REGISTRY_UNAVAILABLE")
        return chosen

    class SafeRoute(APIRoute):
        def get_route_handler(self):
            original = super().get_route_handler()
            async def handle(request):
                try:
                    if request.method != "GET":
                        guard(request)
                    sources = request.query_params.getlist("source")
                    if sources and sources != ["host-v2"]:
                        raise ApiFailure(400, "INVALID_QUERY")
                    request.state.host_v2 = bool(sources)
                    response = await original(request)
                    response.headers["Cache-Control"] = "no-store"
                    return response
                except HTTPException:
                    return failure(request, 403, "LOCAL_CONFIRMATION_REQUIRED")
                except ApiFailure as exc:
                    return failure(request, exc.status, exc.code)
                except ContractError as exc:
                    return failure(request, exc.status, exc.code)
                except (ValueError, TypeError):
                    return failure(request, 422, "INVALID_REQUEST")
                except LocalStoreError:
                    return failure(request, 503, "REGISTRY_UNAVAILABLE")
                except Exception:
                    return failure(request, 503 if getattr(request.state,"host_v2",False) else 500, "LOCAL_AGENT_API_ERROR")
            return handle
    router = APIRouter(prefix="/api/v1/local-agent-registrations", route_class=SafeRoute)

    @router.get("")
    async def listing(request: Request):
        await body(request, empty=True)
        pairs = list(request.query_params.multi_items())
        if len({k for k,v in pairs}) != len(pairs) or any(k not in {"limit","cursor","source"} for k,v in pairs):
            raise ApiFailure(400, "INVALID_QUERY")
        try:
            value = request.query_params.get("limit", "32")
            if not re.fullmatch(r"[1-9][0-9]?", value):
                raise ValueError()
            target = v2 if selected(request) else registry
            return target.page(limit=int(value), cursor=request.query_params.get("cursor"))
        except ValueError:
            raise ApiFailure(400, "INVALID_QUERY") from None

    @router.post("", status_code=201)
    async def create(request: Request):
        value = await body(request)
        if selected(request, value):
            return v2.create(value)
        with checks.mutex:
            checks.idle()
            return registry.create(value)

    @router.get("/{identifier}")
    async def get(identifier: str, request: Request):
        await body(request, empty=True)
        result = (v2 if selected(request) else registry).get(identifier)
        if result is None:
            raise ApiFailure(404, "REGISTRATION_NOT_FOUND")
        return result

    @router.post("/{identifier}/connection")
    async def replace(identifier: str, request: Request):
        value = await body(request)
        if selected(request, value):
            return v2.replace(identifier, value)
        with checks.mutex:
            checks.idle()
            return registry.replace(identifier, value)

    @router.post("/{identifier}/connection-check")
    async def check(identifier: str, request: Request):
        await body(request, empty=True)
        if selected(request):
            if v2_checks is None:
                raise ApiFailure(503,"REGISTRY_UNAVAILABLE")
            return await v2_checks.check(identifier)
        return await checks.check(identifier)

    @router.get("/{identifier}/assessment-spec")
    async def specification(identifier: str,request: Request):
        await body(request,empty=True)
        if request.query_params:
            raise ApiFailure(400,"INVALID_QUERY")
        if reviewed_spec is None:
            raise ApiFailure(503,"ASSESSMENT_NOT_READY")
        return reviewed_spec(identifier)

    @router.get("/{identifier}/start-intents/{key}")
    async def intent_review(identifier: str,key: str,request: Request):
        await body(request,empty=True)
        if request.query_params:
            raise ApiFailure(400,"INVALID_QUERY")
        if start_intent_review is None:
            raise ApiFailure(503,"ASSESSMENT_NOT_READY")
        return start_intent_review(identifier,key)

    @router.get("/{identifier}/assessment-context")
    async def context(identifier: str, request: Request):
        await body(request, empty=True)
        if selected(request):
            if set(request.query_params) != {"source"}:
                raise ApiFailure(400,"INVALID_QUERY")
            return v2.reviewed_context(identifier)
        if request.query_params:
            raise ApiFailure(400, "INVALID_QUERY")
        if reviewed_context is None:
            raise ApiFailure(503, "TARGET_CONTEXT_REVIEW_REQUIRED")
        return reviewed_context(identifier)

    @router.post("/{identifier}/assessment-plans")
    async def planning(identifier: str, request: Request):
        if set(request.query_params) - {"source"}:
            raise ApiFailure(400, "INVALID_QUERY")
        value = await body(request)
        if selected(request, value):
            from .local_agent_v2_plans import resolve_plan as resolve_v2
            return resolve_v2(v2, identifier, value)
        if resolve_plan is None:
            raise ApiFailure(503, "EXECUTION_NOT_IMPLEMENTED")
        return resolve_plan(identifier, value)

    @router.post("/{identifier}/context-approval")
    async def approve_context(identifier: str, request: Request):
        value = await body(request)
        if not selected(request, value):
            raise ApiFailure(422,"INVALID_REQUEST")
        return v2.contexts.approve(v2, identifier, value)

    return router


class RegistrationMethods:
    """Guard method mismatches too; Starlette's default 405 has the wrong envelope."""
    def __init__(self, app, guard):
        self.app, self.guard = app, guard

    async def __call__(self, scope, receive, send):
        path = scope.get("path", "")
        prefix = next((p for p in ("/api/v1/local-agent-registrations","/api/v1/local-agent-assessments")
                       if path==p or path.startswith(p+"/")),None)
        if scope["type"] != "http" or prefix is None:
            return await self.app(scope, receive, send)
        suffix = path[len(prefix):]
        marker = R if prefix.endswith("registrations") else A
        def route_error(status, code, headers=None):
            if marker == A and (suffix == "/admissions" or suffix.startswith("/admissions/")):
                return admission_error(status, code, headers)
            return error(marker, status, code, headers)
        methods = None
        if suffix == "":
            methods = {"GET", "POST"}
        elif marker==A and suffix=="/admissions":
            methods = {"POST"}
        elif marker==A and re.fullmatch(r"/admissions/[^/]+", suffix):
            methods = {"GET"}
        elif re.fullmatch(r"/[^/]+", suffix):
            methods = {"GET"}
        elif marker==R and re.fullmatch(r"/[^/]+/(connection|connection-check|context-approval)", suffix):
            methods = {"POST"}
        elif marker==A and re.fullmatch(r"/[^/]+/(cancellation|resolution)",suffix):
            methods = {"POST"}
        elif marker==A and re.fullmatch(r"/[^/]+/(audit|report-data)",suffix):
            methods = {"GET"}
        elif marker==R and re.fullmatch(r"/[^/]+/(assessment-spec|assessment-context)",suffix):
            methods = {"GET"}
        elif marker==R and re.fullmatch(r"/[^/]+/assessment-plans",suffix):
            methods = {"POST"}
        elif marker==R and re.fullmatch(r"/[^/]+/start-intents/[^/]+",suffix):
            methods = {"GET"}
        if methods is None:
            try:
                if scope["method"]!="GET":
                    self.guard(Request(scope))
            except HTTPException:
                return await route_error(403,"LOCAL_CONFIRMATION_REQUIRED")(scope,receive,send)
            return await route_error(404,"REGISTRATION_NOT_FOUND" if marker==R else "ASSESSMENT_NOT_FOUND")(scope,receive,send)
        if methods and scope["method"] not in methods:
            try:
                if scope["method"] != "GET":
                    self.guard(Request(scope))
            except HTTPException:
                return await route_error(403, "LOCAL_CONFIRMATION_REQUIRED")(scope, receive, send)
            return await route_error(405, "METHOD_NOT_ALLOWED",
                               {"Allow":", ".join(sorted(methods))})(scope, receive, send)
        return await self.app(scope, receive, send)


def make_assessment_router(service,guard, *, v2_status=None, v2_admissions=None):
    def failure(request, status, code):
        if request.url.path.startswith("/api/v1/local-agent-assessments/admissions"):
            return admission_error(status, code)
        return error(A,status,code)
    class SafeRoute(APIRoute):
        def get_route_handler(self):
            original = super().get_route_handler()
            async def handle(request):
                try:
                    if request.method!="GET":
                        guard(request)
                    result = await original(request)
                    result.headers["Cache-Control"] = "no-store"
                    return result
                except HTTPException:
                    return failure(request,403,"LOCAL_CONFIRMATION_REQUIRED")
                except ApiFailure as exc:
                    return failure(request,exc.status,exc.code)
                except ContractError as exc:
                    return failure(request,exc.status,exc.code)
                except (ValueError,TypeError):
                    return failure(request,422,"INVALID_REQUEST")
                except Exception:
                    return failure(request,503,"ADMISSION_RECORD_UNAVAILABLE" if "/admissions" in request.url.path else "EVIDENCE_UNAVAILABLE")
            return handle
    router = APIRouter(prefix="/api/v1/local-agent-assessments",route_class=SafeRoute)

    @router.post("/admissions",status_code=201)
    async def record_configuration(request: Request):
        if request.query_params:
            raise ApiFailure(400,"INVALID_QUERY")
        value = await body(request)
        keys = request.headers.getlist("idempotency-key")
        if len(keys)!=1:
            raise ContractError()
        if v2_admissions is None:
            raise ContractError("ADMISSION_RECORD_UNAVAILABLE",503)
        return v2_admissions.record(value,keys[0])

    @router.get("/admissions/{identifier}")
    async def read_configuration(identifier: str,request: Request):
        await body(request,empty=True)
        if list(request.query_params.multi_items()) != [("source","host-v2")]:
            raise ApiFailure(400,"INVALID_QUERY")
        if v2_admissions is None:
            raise ContractError("ADMISSION_RECORD_UNAVAILABLE",503)
        result = v2_admissions.get(identifier)
        if result is None:
            raise ContractError("ADMISSION_NOT_FOUND",404)
        return result

    @router.post("",status_code=202)
    async def start(request: Request):
        value = await body(request)
        keys = request.headers.getlist("idempotency-key")
        if len(keys)!=1:
            raise ContractError()
        return await service.start_checked(value,keys[0])

    @router.get("")
    async def listing(request: Request):
        await body(request,empty=True)
        pairs = list(request.query_params.multi_items())
        if len({k for k,v in pairs})!=len(pairs) or any(k not in {"limit","cursor","source"} for k,v in pairs):
            raise ApiFailure(400,"INVALID_QUERY")
        source = request.query_params.get("source")
        if source is not None and source != "host-v2":
            raise ApiFailure(400,"INVALID_QUERY")
        value = request.query_params.get("limit","32")
        if not re.fullmatch(r"[1-9][0-9]?",value):
            raise ApiFailure(400,"INVALID_QUERY")
        if source == "host-v2":
            if v2_status is None:
                raise ContractError("EVIDENCE_UNAVAILABLE",503)
            return v2_status.page(int(value),request.query_params.get("cursor"),
                                  legacy_path=service.repository.store.path)
        return service.repository.page(int(value),request.query_params.get("cursor"))

    @router.get("/{identifier}")
    async def get(identifier: str,request: Request):
        await body(request,empty=True)
        # Resolve both identities before choosing a source. Neither can shadow
        # the other, including a malformed v2 candidate.
        v2 = v2_status.get(identifier, legacy_path=service.repository.store.path) if v2_status is not None else None
        if v2 is not None:
            # The legacy identity probe is a participant in the same verification
            # fence, not an independent observation after v2 verification.
            return v2
        result = service.repository.get(identifier)
        if result is None:
            from .local_agent_purge import purged_view
            removed=purged_view(service.root,identifier)
            if removed is not None:
                return removed
            raise ContractError("ASSESSMENT_NOT_FOUND",404)
        return result

    @router.get("/{identifier}/audit")
    @router.get("/{identifier}/report-data")
    async def audit(identifier: str,request: Request):
        await body(request,empty=True)
        if "source" in request.query_params:
            pairs = list(request.query_params.multi_items())
            if len(pairs) != 1 or pairs[0] != ("source","host-v2"):
                raise ApiFailure(400,"INVALID_QUERY")
            if v2_status is None:
                raise ContractError("EVIDENCE_UNAVAILABLE",503)
            result = v2_status.audit(identifier, legacy_path=service.repository.store.path,
                                     report=request.url.path.endswith("/report-data"))
            if result is None:
                raise ContractError("ASSESSMENT_NOT_FOUND",404)
            return result
        if service.repository.get(identifier) is None:
            from .local_agent_purge import read_purge
            if read_purge(service.root,identifier) is not None:
                raise ContractError("ASSESSMENT_PURGED",410)
        return service.audit(identifier)

    @router.post("/{identifier}/cancellation",status_code=202)
    async def cancel(identifier: str,request: Request):
        await body(request,empty=True)
        return service.cancel(identifier)

    @router.post("/{identifier}/resolution")
    async def resolve(identifier: str,request: Request):
        return service.resolve(identifier,await body(request))

    return router
