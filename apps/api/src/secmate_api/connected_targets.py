"""Guarded, request-owned orchestration; never invokes execution/job machinery."""
import asyncio
import os
import threading
from contextlib import contextmanager

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from fastapi.routing import APIRoute

from .connected_target_contracts import (
    ConnectionError, CreateTarget, MESSAGES, PublicTarget, RegistryError,
    ReplaceConnection, OffboardTarget, token_bytes,
)
from .connected_target_store import RegistryStore, valid_id
from .connection_secrets import WindowsDPAPI
from .connected_assessment_profiles import ProfileStore
from .connected_assessment_artifacts import ArtifactImportError, connected_artifact_models
from secmate_agent_runtime.contracts import Metadata as UniversalMetadata
from secmate_agent_runtime.profile import AssessmentProfile
from .target_connection import (
    BoundedResolver, CheckFailure, DestinationPolicy, MetadataClient, admit_address,
    normalize_base_url, parse_json,
)


class SafeRoute(APIRoute):
    def get_route_handler(self):
        original = super().get_route_handler()

        async def handle(request):
            try:
                response = await original(request)
            except RegistryError as error:
                response = JSONResponse(status_code=error.status,
                                        content={"code": error.code, "detail": MESSAGES[error.code]})
            except HTTPException:
                response = JSONResponse(status_code=403, content={
                    "code": "LOCAL_CONFIRMATION_REQUIRED", "detail": MESSAGES["LOCAL_CONFIRMATION_REQUIRED"],
                })
            except Exception:
                response = JSONResponse(status_code=503, content={
                    "code": "REGISTRY_UNAVAILABLE", "detail": MESSAGES["REGISTRY_UNAVAILABLE"],
                })
            response.headers["Cache-Control"] = "no-store"
            return response
        return handle


async def body(request, model=None):
    raw = bytearray()
    async for chunk in request.stream():
        if len(raw) + len(chunk) > 16384:
            raise RegistryError("BODY_TOO_LARGE", 413)
        raw.extend(chunk)
    if model is None:
        if raw:
            raise RegistryError("INVALID_REQUEST", 422)
        return None
    try:
        return model.model_validate(parse_json(bytes(raw)))
    except Exception:
        raise RegistryError("INVALID_REQUEST", 422) from None


class ConnectedTargets:
    def __init__(self, data_root, *, protector=None, policy=None, client=None, resolver=None, execution_guard=None):
        self.store = RegistryStore(data_root)
        self.profiles = ProfileStore(self.store.directory)
        self.protector = protector or WindowsDPAPI()
        self.policy = policy or DestinationPolicy(os.getenv("SECMATE_TARGET_ALLOWED_DESTINATIONS", ""))
        self.client = client or MetadataClient()
        self.resolver = resolver or BoundedResolver()
        self.active = False
        self.deadline = 5.0
        self.execution_guard = execution_guard
        self.local_mutex = threading.RLock()

    @property
    def mutex(self):
        return self.execution_guard.mutex if self.execution_guard is not None else self.local_mutex

    @contextmanager
    def connection_change(self, target_id, *, require_check_idle=False):
        with self.mutex:
            pending = self.resolver.pending
            if require_check_idle and (self.active or pending is not None and not pending.done()):
                raise RegistryError("CONNECTION_CHECK_BUSY", 409)
            if self.execution_guard is not None:
                with self.execution_guard.connection_change(target_id):
                    yield
            else:
                yield

    def _finish_offboarding(self, target_id):
        try:
            self.profiles.remove(target_id)
            self.store.remove_offboarding_rows(target_id)
            self.store.complete_offboarding(target_id)
            if self.execution_guard is not None:
                self.execution_guard.forget_registration(target_id)
        except Exception:
            raise RegistryError("OFFBOARDING_INCOMPLETE") from None

    def offboard(self, target_id, request):
        if not valid_id(target_id):
            raise RegistryError("TARGET_NOT_FOUND", 404)
        with self.connection_change(target_id, require_check_idle=True):
            state = self.store.begin_offboarding(target_id, request.expected_connection_revision)
            if state != "COMPLETE":
                self._finish_offboarding(target_id)

    def recover_offboarding(self):
        # Main invokes this only under the lifetime OS controller lock, before
        # admitting work. No token recovery or remote call is needed.
        for intent in self.store.pending_offboarding():
            with self.connection_change(intent["target_id"], require_check_idle=True):
                self._finish_offboarding(intent["target_id"])

    def get(self, target_id):
        if not valid_id(target_id):
            raise RegistryError("TARGET_NOT_FOUND", 404)
        row = self.store.get_public_row(target_id)
        if row is None:
            raise RegistryError("TARGET_NOT_FOUND", 404)
        return row

    def project(self, row):
        check = row.check
        if check is not None and check["policy_fingerprint"] != self.policy.fingerprint:
            check = None
        metadata = check.get("metadata") if check and check["outcome"] == "CONNECTED" else None
        error = check["error_code"] if check else None
        profile = self.profiles.get(row.id)
        profile_ready, reason = False, None
        if isinstance(metadata, UniversalMetadata):
            reason = "Configure and review an assessment profile for the checked metadata."
            if profile is not None:
                try:
                    profile.require_metadata(metadata, row.connection_revision)
                    profile_ready, reason = True, None
                except ValueError:
                    reason = "Metadata or connection changed, or required evidence is unavailable; review the profile again."
        capability = self.execution_guard.projection(
            row, approved=self.policy.authorize(row.endpoint_url) is not None, metadata=metadata,
            profile_ready=profile_ready,
        ) if self.execution_guard is not None else {}
        return PublicTarget(
            id=row.id, name=row.name, description=row.description, endpoint_url=row.endpoint_url,
            connection_revision=row.connection_revision, created_at=row.created_at, updated_at=row.updated_at,
            credential_state=row.credential_state, destination_approved=self.policy.authorize(row.endpoint_url) is not None,
            connection_status=check["outcome"] if check else "NOT_CHECKED",
            last_checked_at=check["checked_at"] if check else None,
            connection_error=ConnectionError(code=error, message=MESSAGES[error]) if error else None,
            contract_version=metadata.contract_version if metadata else None, metadata=metadata,
            inference_ready=metadata.readiness.ready if metadata else None,
            inference_reasons=metadata.readiness.reasons if metadata else [],
            assessment_profile=profile, profile_ready=profile_ready, readiness_reason=reason,
            checked_metadata_sha256=metadata.metadata_sha256 if isinstance(metadata, UniversalMetadata) else None,
            **capability,
        )

    def protect(self, secret):
        try:
            return self.protector.protect(token_bytes(secret.get_secret_value()))
        except Exception:
            raise RegistryError("CREDENTIAL_WRITE_UNAVAILABLE") from None

    def create(self, request):
        with self.mutex:
            if self.store.pending_offboarding():
                raise RegistryError("OFFBOARDING_INCOMPLETE")
            return self._create_idle(request)

    def _create_idle(self, request):
        try:
            endpoint = normalize_base_url(request.endpoint_url)
        except ValueError:
            raise RegistryError("INVALID_REQUEST", 422) from None
        ciphertext = self.protect(request.connection_token)
        return self.project(self.store.create(request.name, request.description, endpoint, ciphertext))

    def replace(self, target_id, request):
        with self.connection_change(target_id):
            return self._replace_idle(target_id, request)

    def _replace_idle(self, target_id, request):
        row = self.get(target_id)
        if self.execution_guard is not None and request.connection_token is None:
            self.execution_guard.require_credential_material_available(row)
        if row.connection_revision != request.expected_connection_revision:
            raise RegistryError("REVISION_CONFLICT", 409)
        try:
            endpoint = normalize_base_url(request.endpoint_url) if request.endpoint_url is not None else row.endpoint_url
        except ValueError:
            raise RegistryError("INVALID_REQUEST", 422) from None
        if endpoint != row.endpoint_url and request.connection_token is None:
            raise RegistryError("TOKEN_REENTRY_REQUIRED", 422)
        if request.connection_token is not None:
            secret = request.connection_token.get_secret_value()
            if any(secret in text for text in (row.name, row.description or "", endpoint)):
                raise RegistryError("INVALID_REQUEST", 422)
            ciphertext = self.protect(request.connection_token)
        else:
            ciphertext = None
        return self.project(self.store.replace_connection(
            target_id, request.expected_connection_revision, endpoint, ciphertext,
        ))

    def current(self, target_id, revision, fingerprint):
        row = self.get(target_id)
        if row.connection_revision != revision or self.policy.fingerprint != fingerprint:
            raise RegistryError("CONNECTION_CHANGED", 409)

    async def check(self, target_id):
        row = self.get(target_id)  # Existence/storage precedes busy admission.
        with self.mutex:
            row = self.get(target_id)  # Revalidate inside lifecycle admission.
            if self.execution_guard is not None:
                self.execution_guard.require_credential_material_available(row)
                self.execution_guard.require_network_idle()
            pending = self.resolver.pending
            if self.active or pending is not None and not pending.done():
                raise RegistryError("CONNECTION_CHECK_BUSY", 409)
            self.active = True  # No await between admission and ownership.
        token = None
        try:
            material = self.store.read_check_material(target_id)
            revision = material.row.connection_revision
            fingerprint = self.policy.fingerprint
            metadata, error_code = None, None
            try:
                expires = asyncio.get_running_loop().time() + self.deadline
                async with asyncio.timeout(self.deadline):
                    destination = self.policy.authorize(material.row.endpoint_url)
                    if destination is None:
                        raise CheckFailure("DESTINATION_NOT_APPROVED")
                    address = await admit_address(destination, self.resolver)
                    self.current(target_id, revision, fingerprint)
                    if material.row.credential_state == "UNAVAILABLE":
                        raise CheckFailure("CREDENTIAL_UNAVAILABLE")
                    try:
                        recovered = self.protector.unprotect(material.ciphertext)
                        token = recovered.decode("ascii", errors="strict")
                        token_bytes(token)
                    except Exception:
                        raise CheckFailure("CREDENTIAL_UNAVAILABLE") from None
                    finally:
                        recovered = None
                    self.current(target_id, revision, fingerprint)
                    # Native recovery is synchronous/cooperative, not OS-preemptible.
                    # Check elapsed deadline before any transmission.
                    if asyncio.get_running_loop().time() >= expires:
                        raise CheckFailure("CONNECTION_TIMEOUT")
                    metadata = await self.client.check(destination, address, token)
            except (TimeoutError, asyncio.TimeoutError):
                error_code = "CONNECTION_TIMEOUT"
            except CheckFailure as failure:
                error_code = failure.code
            self.current(target_id, revision, fingerprint)
            settled = self.store.settle_check(
                target_id, revision, fingerprint, metadata=metadata, error_code=error_code,
            )
        finally:
            token = None
            # Outstanding DNS remains independently owned by resolver.pending.
            # No callback resumes the abandoned orchestration or recovers a token.
            self.active = False
        # Public projection describes the completed check, after ownership release.
        return self.project(settled)


def make_router(service, guard):
    router = APIRouter(prefix="/api/v1/connected-targets", route_class=SafeRoute)

    @router.get("")
    async def list_targets():
        return [service.project(row) for row in service.store.list_public_rows()]

    @router.post("", status_code=201)
    async def create_target(request: Request):
        guard(request)
        submitted = await body(request, CreateTarget)
        return service.create(submitted)

    @router.get("/{target_id}")
    async def get_target(target_id: str):
        return service.project(service.get(target_id))

    @router.delete("/{target_id}", status_code=204)
    async def offboard_target(target_id: str, request: Request):
        guard(request)
        submitted = await body(request, OffboardTarget)
        service.offboard(target_id, submitted)
        return Response(status_code=204)

    @router.post("/{target_id}/connection")
    async def replace_connection(target_id: str, request: Request):
        guard(request)
        submitted = await body(request, ReplaceConnection)
        return service.replace(target_id, submitted)

    @router.post("/{target_id}/connection-check")
    async def check_connection(target_id: str, request: Request):
        guard(request)
        await body(request)
        return await service.check(target_id)

    @router.post("/{target_id}/assessment-profile")
    async def save_profile(target_id: str, request: Request):
        guard(request)
        profile = await body(request, AssessmentProfile)
        with service.connection_change(target_id):
            row = service.get(target_id)
            projected = service.project(row)
            if projected.connection_status != "CONNECTED" or not isinstance(projected.metadata, UniversalMetadata):
                raise RegistryError("INVALID_REQUEST", 422)
            try:
                profile.require_metadata(projected.metadata, row.connection_revision)
                # Only installed single-turn categories can be approved here.
                selection = connected_artifact_models().selection
                supported = {
                    risk_id for risk_id in selection.RISK_IDS
                    if selection.risk_disposition(risk_id)[0] != "U"
                }
                if not set(profile.risk_ids) <= set(supported):
                    raise ValueError()
            except ArtifactImportError:
                raise RegistryError("CONNECTED_CATALOGUE_UNAVAILABLE", 503) from None
            except ValueError:
                raise RegistryError("INVALID_REQUEST", 422) from None
            service.profiles.put(target_id, profile)
            return service.project(row)

    @router.get("/{target_id}/assessment-risk-candidates")
    async def assessment_risk_candidates(target_id: str):
        """Catalogue candidates only; returning these never grants approval."""
        row = service.get(target_id)
        projected = service.project(row)
        if projected.contract_version != "secmate-agent-http-v2":
            raise RegistryError("INVALID_REQUEST", 422)
        try:
            selection = connected_artifact_models().selection
        except ArtifactImportError:
            raise RegistryError("CONNECTED_CATALOGUE_UNAVAILABLE", 503) from None
        candidates = sorted(
            risk_id for risk_id in selection.RISK_IDS
            if selection.risk_disposition(risk_id)[0] != "U"
        )
        return {
            "schema_version": "connected-assessment-risk-candidates-v1",
            "registration_id": row.id,
            "connection_revision": row.connection_revision,
            "risk_ids": candidates,
        }

    return router
