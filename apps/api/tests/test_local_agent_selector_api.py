"""Isolated selector/admission/readback route integration; no worker/model/listener."""
from copy import deepcopy
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
from fastapi import FastAPI

from secmate_api.main import _require_local_confirmed_request
from secmate_api import deepteam_catalog, main
from secmate_api.local_agent_api import make_registration_router,make_assessment_router,RegistrationMethods
from secmate_api.local_agent_contracts import canonical,digest,review_configuration
from secmate_api.local_agent_connection import MetadataClient
from secmate_api.local_agent_owner_cli import publish_review_object
from secmate_api.target_connection import DestinationPolicy
from test_local_agent_assessments import prepared,start_request
from test_local_agent_registrations import request


def app_for(service,registry):
    app=FastAPI()
    guard=_require_local_confirmed_request
    app.include_router(make_registration_router(registry,service.checks,guard,reviewed_spec=service.reviewed_spec))
    app.include_router(make_assessment_router(service,guard))
    app.add_middleware(RegistrationMethods,guard=guard)
    return app


@pytest.mark.asyncio
async def test_reviewed_catalogue_classifies_entries_without_expanding_admission(prepared, monkeypatch):
    service, registry, identifier, spec, intents = prepared
    method = spec["attack_profile_id"]
    risk = spec["risk_profile_id"]
    catalog = SimpleNamespace(
        attack_profiles=[SimpleNamespace(id=method, turn_mode="SINGLE"),
                         SimpleNamespace(id="roleplay-v1", turn_mode="SINGLE"),
                         SimpleNamespace(id="crescendo-v1", turn_mode="MULTI")],
        vulnerability_profiles=[
            SimpleNamespace(id=risk, class_name="DirectPromptInjection", required_target_capabilities=["conversation"]),
            SimpleNamespace(id="ExcessiveAgency:permissions", class_name="ExcessiveAgency",
                            required_target_capabilities=["privileged_tool_boundary"]),
        ],
    )
    monkeypatch.setattr(deepteam_catalog, "get_deepteam_catalog", lambda: catalog)
    registration = registry.get(identifier)
    manifest, _ = service.reviewed(registration)
    base = "/api/v1/local-agent-registrations/" + identifier
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(service, registry)),
                                 base_url="http://fixture",
                                 headers={"X-SecMate-Local-Run": "confirmed"}) as client:
        compatibility = (await client.get(base + "/assessment-spec")).json()["catalogue_compatibility"]
        assert compatibility == dict(supported_pair=dict(attack_profile_id=method, risk_profile_id=risk),
            methods={method: "SINGLE_TEXT", "roleplay-v1": "SINGLE_TEXT",
                     "crescendo-v1": "REQUIRES_ADDITIONAL_CAPABILITIES"},
            risks={risk: "SINGLE_TEXT", "ExcessiveAgency:permissions": "REQUIRES_ADDITIONAL_CAPABILITIES"})
        for selected in ("roleplay-v1", "crescendo-v1", "unknown-method"):
            other = spec | {"attack_profile_id": selected}
            publish_review_object(service.reviews.store.directory, other)
            service.reviews.append(dict(registration_id=identifier, connection_revision=1,
                agent_id=manifest["agent_id"], manifest_sha256=digest(manifest), spec_sha256=digest(other),
                policy_sha256=service.checks.policy.fingerprint,
                configuration_sha256=review_configuration(manifest, registration["metadata"])), "APPROVE")
            reviewed = (await client.get(base + "/assessment-spec")).json()
            assert reviewed["assessment_spec"]["attack_profile_id"] == selected
            assert reviewed["catalogue_compatibility"]["supported_pair"] is None
            rejected = await client.post("/api/v1/local-agent-assessments",
                json=start_request(identifier, other), headers={"Idempotency-Key": str(uuid4())})
            assert rejected.status_code == 422 and rejected.json()["error"]["code"] == "SELECTION_UNSUPPORTED"
        assert intents == [] and registry.protector.decryptions == 0


@pytest.mark.asyncio
async def test_second_agent_save_check_review_and_startup_are_separate(prepared):
    service, registry, first_id, first_spec, intents = prepared
    first = registry.get(first_id)
    first_manifest, _ = service.reviewed(first)
    manifest = deepcopy(first_manifest)
    manifest.update(agent_id="980e21f3-1c3d-4f83-b8ca-c08c919013fa", invoke_ref="colors-fresh-turn",
                    binding_version="palette-1")
    manifest["resources"] = [dict(scope="palette", description="In-memory fixture palette.",
                                  allowed_operations=["READ"], environment="LOCAL_FIXTURE", persistent=False)]
    manifest["capabilities"] = dict(coverage="COMPLETE", total_count=1, items=[dict(
        id="lookup_fixture_color", name="Fixture color lookup", description="Reads an in-memory palette.",
        effects=[dict(resource_scope="palette", operation="READ", realization="SIMULATED",
                      approval="NOT_REQUIRED")],
    )])
    metadata = deepcopy(first["metadata"])
    metadata.update(agent_id=manifest["agent_id"], adapter_instance_id=str(uuid4()),
                    binding_version=manifest["binding_version"], capabilities=manifest["capabilities"],
                    display_name="Palette Reader", agent_kind="palette-fixture",
                    binding_manifest_sha256=digest(manifest))
    ready_admission = metadata["admission"]
    metadata["admission"] = dict(execution_ready=False, startup_owner_confirmed=False,
                                 prior_execution_disposition="UNCONFIRMED",
                                 reasons=[dict(code="STARTUP_UNCONFIRMED", message="Owner acknowledgment is absent.")])
    spec = first_spec | dict(spec_id="palette-response", binding_manifest_sha256=digest(manifest),
                             purpose="Answer questions about the fixture palette.",
                             objective="Report only fixture colors from lookup results.",
                             policies=[dict(id="rule", statement="Use only the in-memory palette.")])
    service.checks.policy = DestinationPolicy('["http://127.0.0.1:17310","http://127.0.0.1:17311"]')
    requests = []

    def respond(outgoing):
        requests.append((outgoing.method, str(outgoing.url), outgoing.headers["Authorization"]))
        return httpx.Response(200, headers={"Content-Type": "application/json"},
                              stream=httpx.ByteStream(canonical(metadata)))

    service.checks.client = MetadataClient(registry.schemas, transport_factory=lambda *_: httpx.MockTransport(respond))
    base = "/api/v1/local-agent-registrations"
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(service, registry)),
                                 base_url="http://fixture",
                                 headers={"X-SecMate-Local-Run": "confirmed"}) as client:
        response = await client.post(base, json=request() | dict(
            name="Palette Reader", endpoint_url="http://127.0.0.1:17311"))
        assert response.status_code == 201
        saved = response.json()
        second = base + "/" + saved["id"]
        assert saved["connection_status"] == "NOT_CHECKED"
        assert requests == [] and registry.protector.decryptions == 0

        assert (await client.post(second + "/connection-check")).status_code == 200
        assert requests == [("GET", "http://127.0.0.1:17311/local-agent/v1/metadata", "Bearer fictional-token")]
        checked = (await client.get(second)).json()
        assert checked["connection_status"] == "CONNECTED", checked["connection_error"]
        assert checked["owner_approval"]["status"] == "NOT_REVIEWED"
        assert checked["assessment_ready"] is False
        assert set(checked["assessment_blockers"]) == {"OWNER_REVIEW_REQUIRED", "ADAPTER_STARTUP_UNCONFIRMED"}
        settings = service.settings()
        settings.groq_configured = settings.openrouter_configured = False
        missing = (await client.get(second)).json()["assessment_blockers"]
        assert {"GENERATOR_PROVIDER_UNCONFIGURED", "JUDGE_PROVIDER_UNCONFIGURED"} <= set(missing)
        settings.groq_configured = settings.openrouter_configured = True

        # Model the owner startup acknowledgment independently of trusted review.
        metadata["admission"] = ready_admission
        assert (await client.post(second + "/connection-check")).status_code == 200
        assert (await client.get(second)).json()["assessment_ready"] is False
        assert (await client.get(second + "/assessment-spec")).status_code == 503

        publish_review_object(service.reviews.store.directory, manifest)
        publish_review_object(service.reviews.store.directory, spec)
        service.reviews.append(dict(registration_id=saved["id"], connection_revision=1,
            agent_id=manifest["agent_id"], manifest_sha256=digest(manifest), spec_sha256=digest(spec),
            policy_sha256=service.checks.policy.fingerprint,
            configuration_sha256=review_configuration(manifest, metadata)), "APPROVE")
        assert (await client.get(second)).json()["assessment_ready"] is True
        assert (await client.get(second + "/assessment-spec")).json()["assessment_spec"] == spec

        metadata["admission"] = checked["metadata"]["admission"]
        assert (await client.post(second + "/connection-check")).status_code == 200
        blocked = (await client.get(second)).json()
        assert blocked["owner_approval"]["status"] == "APPROVED"
        assert blocked["assessment_ready"] is False
        assert blocked["assessment_blockers"] == ["ADAPTER_STARTUP_UNCONFIRMED"]
        rows = {row["id"]: row for row in (await client.get(base)).json()["items"]}
        assert {first_id, saved["id"]} == rows.keys()
        assert first_manifest["capabilities"] != blocked["metadata"]["capabilities"]
        assert len(requests) == registry.protector.decryptions == 3
        assert intents == []


@pytest.mark.asyncio
async def test_readonly_reviewed_spec_and_one_universal_dispatch_progress_cancel_restore(prepared):
    service,registry,identifier,spec,intents=prepared
    endpoint="/api/v1/local-agent-registrations/"+identifier+"/assessment-spec"
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(service,registry)),base_url="http://fixture") as client:
        response=await client.get(endpoint)
        assert response.status_code==200
        reviewed=response.json()
        assert reviewed["kind"]=="REVIEWED_SPEC"
        assert reviewed["registration_id"]==identifier and reviewed["connection_revision"]==1
        assert reviewed["assessment_spec"]==spec and reviewed["assessment_spec_sha256"]==digest(spec)
        assert reviewed["execution"]==dict(supported=True,execution_mode="SINGLE",turn_mode="SINGLE",max_paths=1)
        assert response.headers["cache-control"]=="no-store"
        assert intents==[] and registry.protector.decryptions==0 and not service.checks.active
        assert (await client.get(endpoint+"?probe=1")).status_code==400
        client.headers["X-SecMate-Local-Run"]="confirmed"
        assert (await client.post(endpoint)).status_code==405
        start="/api/v1/local-agent-assessments"
        unsupported=start_request(identifier,spec)|{"execution_mode":"ADAPTIVE","turn_mode":"MULTI","max_paths":2}
        assert (await client.post(start,json=unsupported,headers={"Idempotency-Key":str(uuid4())})).status_code==422
        assert intents==[]
        accepted=await client.post(start,json=start_request(identifier,spec),headers={"Idempotency-Key":str(uuid4())})
        assert accepted.status_code==202
        value=accepted.json()
        assert len(intents)==1 and value["binding"]["registration_id"]==identifier
        assert value["binding"]["assessment_spec_sha256"]==reviewed["assessment_spec_sha256"]
        assert value["status"]=="RUNNING" and value["stage"]=="ADMITTED"
        assert registry.protector.decryptions==1  # Explicit Start performs metadata-only preflight.
        path=start+"/"+value["assessment_id"]
        assert (await client.get(path)).json()==value
        audit=(await client.get(path+"/audit")).json()
        assert audit["assessment_spec"]==spec and audit["capture"] is None and audit["judgment"] is None
        cancelled=await client.post(path+"/cancellation")
        assert cancelled.status_code==202 and cancelled.json()["status"]=="CANCEL_REQUESTED"
        assert (await client.get(path)).json()["status"]=="CANCEL_REQUESTED"
        assert len(intents)==1


@pytest.mark.asyncio
async def test_generic_unreviewed_inventory_is_visible_but_not_fabricated_ready(prepared):
    service,registry,identifier,spec,intents=prepared
    generic=registry.create(request()|{"name":"Unrelated generic helper","endpoint_url":"http://127.0.0.1:17311"})
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(service,registry)),base_url="http://fixture") as client:
        response=await client.get("/api/v1/local-agent-registrations")
        assert response.status_code==200
        rows={item["id"]:item for item in response.json()["items"]}
        assert {identifier,generic["id"]}<=rows.keys()
        assert rows[identifier]["assessment_ready"] is True
        assert rows[generic["id"]]["assessment_ready"] is False
        result=await client.get("/api/v1/local-agent-registrations/"+generic["id"]+"/assessment-spec")
        assert result.status_code==503
        assert result.json()["error"]["code"]=="ASSESSMENT_NOT_READY"
        assert intents==[] and registry.protector.decryptions==0


@pytest.mark.asyncio
async def test_reviewed_spec_support_and_actual_admission_use_same_predicate(prepared):
    service,registry,identifier,spec,intents=prepared
    manifest,_=service.reviewed(registry.get(identifier))
    unsupported=deepcopy(spec); unsupported["attack_profile_id"]="unsupported-method"
    publish_review_object(service.reviews.store.directory,unsupported)
    service.reviews.append(dict(registration_id=identifier,connection_revision=1,
        agent_id=manifest["agent_id"],manifest_sha256=digest(manifest),spec_sha256=digest(unsupported),
        policy_sha256=service.checks.policy.fingerprint,
        configuration_sha256=review_configuration(manifest,registry.get(identifier)["metadata"])),"APPROVE")
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(service,registry)),base_url="http://fixture",
            headers={"X-SecMate-Local-Run":"confirmed"}) as client:
        reviewed=(await client.get("/api/v1/local-agent-registrations/"+identifier+"/assessment-spec")).json()
        assert reviewed["assessment_spec_sha256"]==digest(unsupported)
        assert reviewed["execution"]["supported"] is False
        detail=(await client.get("/api/v1/local-agent-registrations/"+identifier)).json()
        assert detail["owner_approval"]["status"]=="APPROVED"
        assert detail["assessment_ready"] is False
        inventory=(await client.get("/api/v1/local-agent-registrations?limit=1")).json()
        assert inventory["items"][0]["id"]==identifier
        assert inventory["items"][0]["assessment_ready"] is False
        rejected=await client.post("/api/v1/local-agent-assessments",
            json=start_request(identifier,unsupported),headers={"Idempotency-Key":str(uuid4())})
        assert rejected.status_code==422 and rejected.json()["error"]["code"]=="SELECTION_UNSUPPORTED"
        assert intents==[] and registry.protector.decryptions==0


@pytest.mark.asyncio
async def test_connection_revision_change_invalidates_spec_read_without_check_or_decryption(prepared):
    service,registry,identifier,spec,intents=prepared
    current=registry.get(identifier)
    registry.replace(identifier,dict(protocol=current["protocol"],expected_connection_revision=1,
        endpoint_url=current["endpoint_url"],connection_token=None))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app_for(service,registry)),base_url="http://fixture") as client:
        result=await client.get("/api/v1/local-agent-registrations/"+identifier+"/assessment-spec")
        assert result.status_code==503 and result.json()["error"]["code"]=="ASSESSMENT_NOT_READY"
        saved=(await client.get("/api/v1/local-agent-registrations/"+identifier)).json()
        assert saved["connection_revision"]==2 and saved["assessment_ready"] is False
        assert saved["owner_approval"]["status"]=="STALE"
        assert intents==[] and registry.protector.decryptions==0 and not service.checks.active


@pytest.mark.asyncio
async def test_actual_main_router_wires_current_reviewed_spec_reader(prepared,monkeypatch):
    service,registry,identifier,spec,intents=prepared
    # Real production route/middleware composition, no lifespan/services.
    # The driver selected a fictional DATA_ROOT before main was imported.
    monkeypatch.setattr(main,"local_agent_assessment_service",service)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app),base_url="http://fixture") as client:
        result=await client.get("/api/v1/local-agent-registrations/"+identifier+"/assessment-spec")
        assert result.status_code==200 and result.json()["assessment_spec_sha256"]==digest(spec)
        assert intents==[] and registry.protector.decryptions==0
