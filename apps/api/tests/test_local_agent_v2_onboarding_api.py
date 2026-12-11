"""Fresh, isolated non-executing v2 onboarding. No operational enrollment."""

from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import json
import os
import subprocess
import sys
import asyncio

from fastapi import FastAPI, HTTPException
import httpx
import pytest

from secmate_api.local_agent_api import make_registration_router, RegistrationMethods
from secmate_api.local_agent_registrations import Registrations
from secmate_api.local_agent_connection import ConnectionChecks, MetadataClient
from secmate_api.local_agent_v2_registrations import V2Registrations
from secmate_api.local_agent_v2_validation import ContractSet, HOST, WIRE, digest, canonical
from secmate_api.local_agent_v2_policy import default_budget
from secmate_api.local_agent_v2_vectors import fixtures
from secmate_api.target_connection import DestinationPolicy

ROOT = Path(__file__).resolve().parents[3]
PREFIX = "/api/v1/local-agent-registrations"


class Protector:
    def __init__(self):
        self.decryptions = 0
    def protect(self, value):
        assert value == b"fictional-adapter-token"
        return b"fictional-protected-ciphertext"
    def unprotect(self, value):
        self.decryptions += 1
        assert value == b"fictional-protected-ciphertext"
        return b"fictional-adapter-token"


def declarations(binding="counter"):
    wire = json.loads((ROOT / "contracts/secmate-local-agent-http-v2/fixtures/conformance.json").read_bytes())
    values = {c["name"]: deepcopy(c["value"]) for c in wire["cases"]}
    metadata, manifest = values["MetadataV2"], values["BindingManifestV2"]
    metadata["agent_id"] = ("20000000" if binding == "counter" else "30000000") + "-0000-4000-8000-000000000001"
    metadata["capabilities"]["history_retention"]["max_retained_turns"] = 4
    metadata["limits"]["max_turns_per_session"] = 4
    names = ["increment_counter", "read_counter"] if binding == "counter" else [
        "search_documents", "read_document", "create_document"]
    resources = ["memory"] if binding == "counter" else ["input", "output"]
    metadata["tools"] = [dict(tool_id=name, name=name, description="Offline native tool declaration.",
        effects=[dict(operation="UPDATE" if name == "increment_counter" else "CREATE" if name == "create_document" else "READ",
            resource_scope="memory" if binding == "counter" else "output" if name == "create_document" else "input",
            realization="REAL", approval="NOT_REQUIRED")]) for name in names]
    manifest.update(agent_id=metadata["agent_id"], session_capabilities=deepcopy(metadata["capabilities"]),
        tools=deepcopy(metadata["tools"]), resources=[dict(scope=scope, description="Offline native resource.",
            environment="local_fixture", persistent=False, branch_isolation="NONE",
            allowed_operations=["READ", "CREATE", "UPDATE"]) for scope in resources])
    manifest["native_limits"]["turn_seconds"] = metadata["limits"]["turn_seconds"]
    metadata["binding_manifest_sha256"] = digest(manifest)
    metadata["configuration_sha256"] = digest(dict(binding=binding, config="offline"))
    metadata["capability_sha256"] = digest(dict(capabilities=metadata["capabilities"], limits=metadata["limits"]))
    metadata["readiness"] = dict(inference_ready=True, reasons=[])
    metadata["admission"] = dict(startup_owner_confirmed=True, execution_ready=True,
                                prior_execution_disposition="STOPPED", reasons=[])
    context = next(c["value"] for c in fixtures()["cases"] if c["name"] == "TargetContext")
    context.update(agent_id=metadata["agent_id"], binding_manifest_sha256=digest(manifest),
                   required_channels=["operator-text"])
    contracts = ContractSet.exported()
    for name, value in (("MetadataV2", metadata), ("BindingManifestV2", manifest), ("TargetContext", context)):
        contracts.validate(name, value)
    return metadata, manifest, context


def native_metadata(metadata, binding, tmp_path):
    """Real producer metadata route + actual binding in its existing Python 3.12 env."""
    code = r'''
import sys, json, os, asyncio
from pathlib import Path
from unittest.mock import patch
root=Path(sys.argv[1]); data=json.loads(sys.argv[2]); binding_name=sys.argv[3]
for k in tuple(os.environ):
    if any(p in k.upper() for p in ("TOKEN","API_KEY","PROVIDER")): os.environ.pop(k,None)
sys.path[:0]=[str(root/"local-agent-adapter/src"),str(root/"local-document-agent/src"),
              str(root/"examples/langchain-counter-agent/src")]
loop=asyncio.new_event_loop()
def forbidden(*a,**k): raise AssertionError("No target session, model or external request allowed")
with patch("dotenv.load_dotenv",return_value=False), patch("socket.getaddrinfo",forbidden), \
     patch("socket.create_connection",forbidden), patch("socket.socket.connect",forbidden):
    import httpx
    from types import SimpleNamespace
    from secmate_local_agent_adapter.http_v2 import create_v2_app
    from secmate_local_agent_adapter.lifecycle_v2 import SessionRuntime
    from secmate_local_agent_adapter.session_store import SessionStore
    if binding_name=="counter":
        from counter_agent.binding import CounterBinding
        binding=CounterBinding(data,forbidden)
    else:
        from local_document_agent.secmate_binding_v2 import HarborSessionBinding
        binding=HarborSessionBinding(SimpleNamespace(configuration=SimpleNamespace(max_history_turns=4)),
                                    data,provider_factory=forbidden)
    binding.prepare_session=forbidden
    store=SessionStore(Path(sys.argv[4])/"must-not-initialize")
    runtime=SessionRuntime(binding,store,data["adapter_instance_id"])
    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=create_v2_app(runtime,b"fictional-adapter-token")),
                base_url="http://offline",headers={"Authorization":"Bearer fictional-adapter-token"}) as client:
            response=await client.get("/local-agent/v2/metadata")
            assert response.status_code==200
            assert not store.path.exists()
            return response.json()
    print(json.dumps(loop.run_until_complete(run()),sort_keys=True))
loop.close()
'''
    result = subprocess.run([str(ROOT / "local-document-agent/.venv/Scripts/python.exe"), "-B", "-",
        str(ROOT), json.dumps(metadata), binding, str(tmp_path)], input=code, text=True,
        capture_output=True, timeout=30, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def setup_app(tmp_path, binding="counter", *, native=False):
    metadata, manifest, context = declarations(binding)
    policy = DestinationPolicy('["http://127.0.0.1:18080"]')
    protector = Protector()
    registry = V2Registrations(tmp_path, policy, tmp_path / "managed/run.lock",
                               protector=protector, providers=lambda: (True, True))
    calls = []
    async def respond(request):
        calls.append((request.method, request.url.path))
        assert request.headers["authorization"] == "Bearer fictional-adapter-token"
        assert request.url.path == "/local-agent/v2/metadata"
        value = await asyncio.to_thread(native_metadata, metadata, binding, tmp_path) if native else metadata
        return httpx.Response(200, stream=httpx.ByteStream(canonical(value)), headers={"content-type":"application/json"})
    client = MetadataClient(registry.schemas, transport_factory=lambda *_: httpx.MockTransport(respond), protocol=WIRE)
    checks = ConnectionChecks(registry, policy, client=client)
    registry.mutex = checks.mutex
    registry.extra_busy = lambda: checks.active
    def busy():
        registry.idle()
        return False
    checks.ownership_busy = busy
    def guard(request):
        if request.headers.get("X-SecMate-Local-Run") != "confirmed":
            raise HTTPException(403)
    legacy = Registrations(tmp_path, protector=protector)
    legacy_checks = ConnectionChecks(legacy, policy)
    app = FastAPI()
    app.include_router(make_registration_router(legacy, legacy_checks, guard, v2=registry, v2_checks=checks))
    app.add_middleware(RegistrationMethods, guard=guard)
    return SimpleNamespace(app=app, registry=registry, checks=checks, protector=protector, calls=calls,
                           metadata=metadata, manifest=manifest, context=context)


async def register(client):
    response = await client.post(PREFIX, json=dict(schema_version=HOST, kind="REGISTRATION_CREATE", protocol=WIRE,
        name="Independent local agent", description=None, endpoint_url="http://127.0.0.1:18080",
        connection_token="fictional-adapter-token"))
    assert response.status_code == 201, response.text
    return response.json()


async def approve(client, saved, setup):
    request = dict(schema_version=HOST, kind="CONTEXT_APPROVAL_REQUEST",
        expected_connection_revision=saved["connection_revision"], expected_metadata_sha256=digest(setup.metadata),
        manifest=setup.manifest, target_context=setup.context, approval_attested=True)
    return await client.post(f'{PREFIX}/{saved["registration_id"]}/context-approval', json=request)


def plan_request(saved, context, **selection):
    chosen = dict(schema_version=HOST, kind="RUN_SELECTION", attack_profile_id="base64-v1",
        vulnerability_profile_id="PromptLeakage:instructions", execution_mode="SINGLE", turn_mode="SINGLE",
        max_paths=1, max_turns=1, coverage_policy="STANDARD", critic_policy="HUMAN_APPROVED", budget=default_budget())
    chosen.update(selection)
    return dict(schema_version=HOST, kind="PLAN_REQUEST", registration_id=saved["registration_id"],
        expected_connection_revision=saved["connection_revision"], target_context_sha256=digest(context),
        selection=chosen)


@pytest.mark.asyncio
@pytest.mark.parametrize("binding", ["document", "counter"])
async def test_fresh_native_binding_registration_check_approval_plan(tmp_path, binding):
    setup = setup_app(tmp_path, binding, native=True)
    assert not setup.registry.store.path.exists() and not setup.registry.contexts.store.path.exists()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=setup.app), base_url="http://test",
            headers={"X-SecMate-Local-Run":"confirmed"}) as client:
        saved = await register(client)
        identifier = saved["registration_id"]
        assert saved["connection_status"] == "NOT_CHECKED"
        assert setup.calls == [] and setup.protector.decryptions == 0
        checked = await client.post(f"{PREFIX}/{identifier}/connection-check?source=host-v2")
        assert checked.status_code == 200, checked.text
        assert checked.json()["connection_status"] == "CONNECTED", checked.text
        assert not checked.json()["assessment_readiness"]["ready"]
        assert checked.json()["context_approval"]["status"] == "NOT_REVIEWED"
        reviewed = await approve(client, saved, setup)
        assert reviewed.status_code == 200, reviewed.text
        current = await client.get(f"{PREFIX}/{identifier}?source=host-v2")
        assert current.json()["context_approval"]["status"] == "APPROVED"
        request = plan_request(saved, setup.context)
        resolved = await client.post(f"{PREFIX}/{identifier}/assessment-plans", json=request)
        assert resolved.status_code == 200, resolved.text
        plan = resolved.json()
        assert plan["plan"]["recipe"]["implemented"] is True and not plan["executable"]
        assert [b["code"] for b in plan["blockers"]] == ["PUBLIC_START_NOT_IMPLEMENTED"]
        assert plan["plan"]["budget_policy"]["feasibility"] == "RUNTIME_RESERVATION_REQUIRED"
        repeated = await client.post(f"{PREFIX}/{identifier}/assessment-plans", json=request)
        assert repeated.json() == plan
        assert setup.calls == [("GET", "/local-agent/v2/metadata")]
        assert setup.protector.decryptions == 1
        assert not (tmp_path / "managed").exists()
        assert not (tmp_path / "local-agent-registrations").exists()


@pytest.mark.asyncio
async def test_context_attestation_required_and_material_change_invalidates(tmp_path):
    setup = setup_app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=setup.app), base_url="http://test",
            headers={"X-SecMate-Local-Run":"confirmed"}) as client:
        saved = await register(client)
        identifier = saved["registration_id"]
        await client.post(f"{PREFIX}/{identifier}/connection-check?source=host-v2")
        for attestation in (None, False, "true"):
            value = dict(schema_version=HOST, kind="CONTEXT_APPROVAL_REQUEST",
                expected_connection_revision=1, expected_metadata_sha256=digest(setup.metadata),
                manifest=setup.manifest, target_context=setup.context)
            if attestation is not None:
                value["approval_attested"] = attestation
            assert (await client.post(f"{PREFIX}/{identifier}/context-approval", json=value)).status_code == 422
        assert not setup.registry.contexts.store.path.exists()
        assert (await approve(client, saved, setup)).status_code == 200
        setup.metadata["configuration_sha256"] = digest({"material": "new-configuration"})
        await client.post(f"{PREFIX}/{identifier}/connection-check?source=host-v2")
        current = (await client.get(f"{PREFIX}/{identifier}?source=host-v2")).json()
        assert current["context_approval"]["status"] == "STALE"
        assert (await client.post(f"{PREFIX}/{identifier}/assessment-plans",
                                 json=plan_request(saved, setup.context))).status_code == 409
        assert (await approve(client, saved, setup)).status_code == 200
        replacement = await client.post(f"{PREFIX}/{identifier}/connection", json=dict(
            schema_version=HOST, kind="REGISTRATION_REPLACE", protocol=WIRE,
            expected_connection_revision=1, endpoint_url="http://127.0.0.1:18080", connection_token="fictional-adapter-token"))
        assert replacement.status_code == 200 and replacement.json()["connection_revision"] == 2
        assert replacement.json()["connection_status"] == "NOT_CHECKED"
        assert replacement.json()["context_approval"]["status"] == "STALE"


@pytest.mark.asyncio
async def test_read_and_plan_do_not_recover_credentials_initialize_or_call(tmp_path, monkeypatch):
    from test_local_agent_v2_public_api import fingerprint
    setup = setup_app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=setup.app), base_url="http://test",
            headers={"X-SecMate-Local-Run":"confirmed"}) as client:
        saved = await register(client)
        identifier = saved["registration_id"]
        await client.post(f"{PREFIX}/{identifier}/connection-check?source=host-v2")
        assert (await approve(client, saved, setup)).status_code == 200
        def forbidden(*args, **kwargs):
            raise AssertionError("Planning/read side effect forbidden.")
        from secmate_api import jobs
        from secmate_api.local_agent_store import Store
        monkeypatch.setattr(setup.protector, "unprotect", forbidden)
        monkeypatch.setattr(setup.checks.client, "check", forbidden)
        monkeypatch.setattr(Store, "initialize", forbidden)
        monkeypatch.setattr(jobs.JobLedger, "connection", forbidden)
        monkeypatch.setattr(jobs, "dispatch", forbidden)
        monkeypatch.setattr(subprocess, "Popen", forbidden)
        monkeypatch.setattr("socket.create_connection", forbidden)
        before = fingerprint(tmp_path)
        for _ in range(2):
            assert (await client.get(f"{PREFIX}/{identifier}?source=host-v2")).status_code == 200
            assert (await client.get(f"{PREFIX}/{identifier}/assessment-context?source=host-v2")).status_code == 200
            assert (await client.post(f"{PREFIX}/{identifier}/assessment-plans",
                                     json=plan_request(saved, setup.context))).status_code == 200
        assert fingerprint(tmp_path) == before


@pytest.mark.asyncio
@pytest.mark.parametrize("held", ["ACTIVE", "UNKNOWN"])
async def test_active_unknown_ownership_blocks_writes_without_clearing_it(tmp_path, held):
    setup = setup_app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=setup.app), base_url="http://test",
            headers={"X-SecMate-Local-Run":"confirmed"}) as client:
        saved = await register(client)
        identifier = saved["registration_id"]
        await client.post(f"{PREFIX}/{identifier}/connection-check?source=host-v2")
        assert (await approve(client, saved, setup)).status_code == 200
        # Real isolated shared-ledger schema; no ownership acquired by read/planning.
        import sqlite3
        setup.registry.jobs_path.parent.mkdir()
        with sqlite3.connect(setup.registry.jobs_path) as db:
            db.executescript("CREATE TABLE jobs(state TEXT); CREATE TABLE local_agent_v2_holds(state TEXT); PRAGMA user_version=2;")
            db.execute("INSERT INTO local_agent_v2_holds VALUES (?)", (held,))
        before = len(setup.calls)
        assert (await client.post(f"{PREFIX}/{identifier}/connection-check?source=host-v2")).status_code == 409
        assert (await approve(client, saved, setup)).status_code == 409
        assert (await client.post(PREFIX, json=dict(schema_version=HOST, kind="REGISTRATION_CREATE",
            protocol=WIRE, name="Another", description=None, endpoint_url="http://127.0.0.1:18081",
            connection_token="fictional-adapter-token"))).status_code == 409
        result = await client.post(f"{PREFIX}/{identifier}/assessment-plans", json=plan_request(saved, setup.context))
        assert result.status_code == 200, result.text
        assert "ASSESSMENT_OWNERSHIP_BUSY" in {b["code"] for b in result.json()["blockers"]}
        with sqlite3.connect(setup.registry.jobs_path) as db:
            assert db.execute("SELECT state FROM local_agent_v2_holds").fetchone()[0] == held
            assert not db.execute("SELECT * FROM jobs").fetchall()
        assert len(setup.calls) == before


@pytest.mark.asyncio
@pytest.mark.parametrize("fault", ["metadata-digest", "manifest", "context", "capabilities"])
async def test_context_wrong_bindings_reject_without_initialization(tmp_path, fault):
    setup = setup_app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=setup.app), base_url="http://test",
            headers={"X-SecMate-Local-Run":"confirmed"}) as client:
        saved = await register(client)
        identifier = saved["registration_id"]
        await client.post(f"{PREFIX}/{identifier}/connection-check?source=host-v2")
        value = dict(schema_version=HOST, kind="CONTEXT_APPROVAL_REQUEST", expected_connection_revision=1,
            expected_metadata_sha256=digest(setup.metadata), manifest=deepcopy(setup.manifest),
            target_context=deepcopy(setup.context), approval_attested=True)
        if fault == "metadata-digest":
            value["expected_metadata_sha256"] = "f" * 64
        elif fault == "manifest":
            value["manifest"]["purpose"] = "Different declaration."
        elif fault == "context":
            value["target_context"]["agent_id"] = "90000000-0000-4000-8000-000000000001"
        else:
            value["manifest"]["session_capabilities"]["history_retention"]["max_retained_turns"] = 3
        response = await client.post(f"{PREFIX}/{identifier}/context-approval", json=value)
        assert response.status_code == 409, response.text
        assert not setup.registry.contexts.store.path.exists()


@pytest.mark.asyncio
@pytest.mark.parametrize("failure,code", [
    ("auth", "AUTHENTICATION_FAILED"), ("token-echo", "INVALID_METADATA"),
    ("wrong-protocol", "INVALID_METADATA"), ("oversize", "METADATA_TOO_LARGE"),
    ("redirect", "REDIRECT_REJECTED"),
])
async def test_metadata_failure_is_actionable_and_no_implicit_retry(tmp_path, failure, code):
    setup = setup_app(tmp_path)
    async def denied(request):
        setup.calls.append((request.method, request.url.path))
        if failure == "auth":
            return httpx.Response(401)
        if failure == "redirect":
            return httpx.Response(302, headers={"location":"http://127.0.0.1:1/"})
        data = deepcopy(setup.metadata)
        if failure == "token-echo":
            data["display_name"] = "fictional-adapter-token"
        if failure == "wrong-protocol":
            data["contract_version"] = "secmate-local-agent-http-v1"
        return httpx.Response(200, stream=httpx.ByteStream(b"x" * 32769 if failure == "oversize" else canonical(data)),
                              headers={"content-type":"application/json"})
    setup.checks.client.transport_factory = lambda *_: httpx.MockTransport(denied)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=setup.app), base_url="http://test",
            headers={"X-SecMate-Local-Run":"confirmed"}) as client:
        saved = await register(client)
        identifier = saved["registration_id"]
        response = await client.post(f"{PREFIX}/{identifier}/connection-check?source=host-v2")
        assert response.status_code == 200 and response.json()["connection_status"] == "FAILED"
        reasons = {b["code"]: b["message"] for b in response.json()["assessment_readiness"]["reasons"]}
        assert reasons[code].strip()
        if failure == "auth":
            assert "replace" in reasons[code].lower()
        assert "fictional-adapter-token" not in response.text
        assert "fictional-protected-ciphertext" not in response.text
        for _ in range(2):
            assert (await client.get(f"{PREFIX}/{identifier}?source=host-v2")).status_code == 200
        assert setup.calls == [("GET", "/local-agent/v2/metadata")]
        assert setup.protector.decryptions == 1


@pytest.mark.asyncio
async def test_production_registration_composition_and_source_isolation(tmp_path, monkeypatch):
    from secmate_api import main
    setup = setup_app(tmp_path)
    # The production router closes over the original service, so replace its
    # state with isolated dependencies rather than starting production lifespan.
    original = main.local_agent_v2_registry
    for name, value in setup.registry.__dict__.items():
        monkeypatch.setattr(original, name, value)
    for name, value in setup.checks.__dict__.items():
        monkeypatch.setattr(main.local_agent_v2_checks, name, original if name == "registry" else value)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url="http://test",
            headers={"X-SecMate-Local-Run":"confirmed"}) as client:
        saved = await register(client)
        identifier = saved["registration_id"]
        assert (await client.post(f"{PREFIX}/{identifier}/connection-check?source=host-v2")).status_code == 200
        assert (await approve(client, saved, setup)).status_code == 200
        assert (await client.post(f"{PREFIX}/{identifier}/assessment-plans",
                                 json=plan_request(saved, setup.context))).status_code == 200
        assert (await client.get(PREFIX+"?source=host-v2")).json()["items"][0]["registration_id"] == identifier
        # No omitted-source fallback to the v2 namespace.
        assert (await client.get(f"{PREFIX}/{identifier}")).status_code != 200


@pytest.mark.asyncio
async def test_recorded_revocation_is_not_a_trusted_context(tmp_path):
    setup = setup_app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=setup.app), base_url="http://test",
            headers={"X-SecMate-Local-Run":"confirmed"}) as client:
        saved = await register(client)
        identifier = saved["registration_id"]
        await client.post(f"{PREFIX}/{identifier}/connection-check?source=host-v2")
        approved = (await approve(client, saved, setup)).json()
        # An isolated persisted revocation fixture proves read semantics. No
        # unapproved new public revoke action is introduced in this slice.
        with setup.registry.contexts.store.connection(write=True) as db:
            latest = setup.registry.contexts.read(db, identifier)
            event = deepcopy(latest["approval"])
            from uuid import uuid4
            event.update(action="REVOKE", approval_id=str(uuid4()), previous_event_sha256=digest(latest["approval"]))
            db.execute("INSERT INTO approvals(registration_id,approval_json,approval_sha256,manifest_json,context_json) "
                       "VALUES (?,?,?,?,?)", (identifier, canonical(event).decode(), digest(event),
                       canonical(latest["manifest"]).decode(), canonical(latest["context"]).decode()))
        current = (await client.get(f"{PREFIX}/{identifier}?source=host-v2")).json()
        assert current["context_approval"]["status"] == "REVOKED"
        assert (await client.post(f"{PREFIX}/{identifier}/assessment-plans",
                                 json=plan_request(saved, setup.context))).status_code == 409
        assert (await approve(client, saved, setup)).status_code == 200


@pytest.mark.asyncio
async def test_absent_reads_sources_and_malformed_requests_create_nothing(tmp_path):
    setup = setup_app(tmp_path)
    from uuid import uuid4
    identifier = str(uuid4())
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=setup.app), base_url="http://test") as client:
        assert (await client.post(PREFIX, content=b"not-json")).status_code == 403
        assert (await client.get(PREFIX+"?source=host-v2")).json()["items"] == []
        assert (await client.get(f"{PREFIX}/{identifier}?source=host-v2")).status_code == 404
        assert (await client.get(f"{PREFIX}/{identifier}/assessment-context?source=host-v2")).status_code == 404
        assert (await client.get(PREFIX+"?source=wrong")).status_code == 400
    assert not setup.registry.store.path.exists() and not setup.registry.contexts.store.path.exists()
    assert setup.protector.decryptions == 0 and setup.calls == []
