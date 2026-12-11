"""Durable configuration recording only; every external/execution path is forbidden."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import threading
from types import SimpleNamespace
from uuid import uuid4
from time import monotonic

from fastapi import FastAPI, HTTPException
import httpx
import pytest

from secmate_api.local_agent_api import make_assessment_router, RegistrationMethods
from secmate_api.local_agent_v2_admissions import V2Admissions, AdmissionStore
from secmate_api.local_agent_v2_service import V2StatusService
from secmate_api.local_agent_v2_validation import HOST, canonical, digest
from secmate_api.local_agent_contracts import ContractError
from secmate_api.local_agent_store import LocalStoreError
from secmate_api import local_agent_v2_plans as planning
from test_local_agent_v2_onboarding_api import (setup_app, register, approve, plan_request, PREFIX, ROOT)
from test_local_agent_v2_public_api import fingerprint, writer_at, SQLITE_CONNECT

ENDPOINT = "/api/v1/local-agent-assessments/admissions"


def controller_store(registry):
    registry.jobs_path.parent.mkdir(parents=True, exist_ok=True)
    with SQLITE_CONNECT(registry.jobs_path) as db:
        db.executescript("CREATE TABLE jobs(state TEXT); CREATE TABLE local_agent_v2_holds(state TEXT); PRAGMA user_version=2;")


async def approved_setup(tmp_path, binding="counter"):
    setup = setup_app(tmp_path, binding)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=setup.app), base_url="http://test",
            headers={"X-SecMate-Local-Run":"confirmed"}) as client:
        saved = await register(client)
        identifier = saved["registration_id"]
        checked = await client.post(f"{PREFIX}/{identifier}/connection-check?source=host-v2")
        assert checked.status_code == 200 and checked.json()["connection_status"] == "CONNECTED"
        context = await approve(client, saved, setup)
        assert context.status_code == 200, context.text
        resolved = await client.post(f"{PREFIX}/{identifier}/assessment-plans", json=plan_request(saved, setup.context))
        assert resolved.status_code == 200
    controller_store(setup.registry)
    request = dict(schema_version=HOST, kind="ADMISSION_REQUEST",
        registration_id=identifier, expected_connection_revision=1,
        expected_context_approval_sha256=digest(context.json()["approval"]),
        expected_metadata_sha256=digest(setup.metadata), target_context_sha256=digest(setup.context),
        execution_plan_sha256=resolved.json()["execution_plan_sha256"], plan=resolved.json()["plan"],
        planning_resources_sha256=planning.ARTIFACT_SHA256,
        role_configuration_sha256=digest(resolved.json()["plan"]["role_assignments"]),
        expected_head_revision=0, judge_reserve_tokens=4096, acknowledge_non_execution=True)
    setup.admissions = V2Admissions(setup.registry)
    setup.request = request
    return setup


def application(setup):
    def guard(request):
        if request.headers.get("X-SecMate-Local-Run") != "confirmed":
            raise HTTPException(403)
    service = SimpleNamespace(root=setup.registry.root, repository=SimpleNamespace(
        store=SimpleNamespace(path=setup.registry.root / "legacy-assessments.sqlite3"), get=lambda _: None))
    app = FastAPI()
    app.include_router(make_assessment_router(service, guard,
        v2_status=V2StatusService(setup.registry.root, setup.registry.jobs_path.parent / "run.lock"),
        v2_admissions=setup.admissions))
    app.add_middleware(RegistrationMethods, guard=guard)
    return app


def prohibit_delivery(setup, monkeypatch):
    from secmate_api import jobs
    def forbidden(*args, **kwargs):
        raise AssertionError("Configuration recording must not dispatch, deliver, decrypt or initialize ownership.")
    monkeypatch.setattr(setup.protector, "unprotect", forbidden)
    monkeypatch.setattr(setup.checks.client, "check", forbidden)
    monkeypatch.setattr(jobs, "dispatch", forbidden)
    monkeypatch.setattr(jobs.JobLedger, "prepare", forbidden)
    monkeypatch.setattr(jobs.JobLedger, "connection", forbidden)
    monkeypatch.setattr(jobs.JobSession, "launch", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr("socket.create_connection", forbidden)
    monkeypatch.setattr("socket.getaddrinfo", forbidden)
    monkeypatch.setattr("socket.socket.connect", forbidden)
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", forbidden)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", forbidden)


def counts(admissions):
    if not admissions.repository.store.path.exists():
        return [0, 0, 0, 0]
    with admissions.repository.store.connection() as db:
        return [db.execute("SELECT count(*) FROM " + table).fetchone()[0] for table in (
            "admission_packets", "admission_versions", "admission_heads", "admission_actions")]


@pytest.mark.asyncio
@pytest.mark.parametrize("binding", ["document", "counter"])
async def test_record_replay_restart_and_not_assessment_evidence(tmp_path, monkeypatch, binding):
    setup = await approved_setup(tmp_path, binding)
    before = fingerprint(tmp_path)
    prohibit_delivery(setup, monkeypatch)
    key = str(uuid4())
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=application(setup)), base_url="http://test",
            headers={"X-SecMate-Local-Run":"confirmed"}) as client:
        response = await client.post(ENDPOINT, json=setup.request, headers={"Idempotency-Key":key})
        assert response.status_code == 201, response.text
        receipt = response.json()
        assert receipt["admission_state"] == receipt["head"]["admission_state"] == "RECORDED_NOT_EXECUTABLE"
        assert receipt["execution_permitted"] is False and receipt["head"]["execution_permitted"] is False
        assert receipt["head"]["blocker"] == "PUBLIC_START_NOT_IMPLEMENTED"
        assert receipt["acceptance"]["child_job_id"] is None
        envelope = receipt["head"]["budget_envelope"]
        assert envelope["capacity_reserved"] is False and envelope["future_feasibility_guaranteed"] is False
        for _ in range(2):
            repeated = await client.post(ENDPOINT, json=setup.request, headers={"Idempotency-Key":key})
            assert repeated.status_code == 201 and repeated.json() == receipt
        assert counts(setup.admissions) == [1, 1, 1, 1]
        record_id = receipt["head"]["admission_id"]
        read = await client.get(f"{ENDPOINT}/{record_id}?source=host-v2")
        assert read.status_code == 200 and read.json()["head"] == receipt["head"]
        assessment_id = receipt["head"]["assessment_id"]
        assert (await client.get("/api/v1/local-agent-assessments/"+assessment_id)).status_code == 404
        assert (await client.get("/api/v1/local-agent-assessments?source=host-v2")).json()["items"] == []
        assert (await client.get(f"/api/v1/local-agent-assessments/{assessment_id}/audit?source=host-v2")).status_code == 404
    after = fingerprint(tmp_path)
    assert {k:v for k,v in after.items() if not k.startswith("local-agent-v2-admissions")} == before
    restarted = V2Admissions(setup.registry)
    assert restarted.record(setup.request, key) == receipt
    assert restarted.get(record_id)["head"] == receipt["head"]
    # Multiple independently recorded configurations have no global claim.
    second = restarted.record(setup.request, str(uuid4()))
    assert second["head"]["assessment_id"] != assessment_id
    assert counts(restarted) == [2, 2, 2, 2]
    assert setup.registry.get(setup.request["registration_id"])["assessment_readiness"]["reasons"] == [
        dict(code="PUBLIC_START_NOT_IMPLEMENTED", message=
             "Public v2 Start is not implemented; saving, checking metadata and planning cannot execute an assessment.")]


@pytest.mark.asyncio
async def test_replay_precedes_stale_inputs_and_changed_body_conflicts(tmp_path, monkeypatch):
    setup = await approved_setup(tmp_path)
    key = str(uuid4())
    receipt = setup.admissions.record(setup.request, key)
    prohibit_delivery(setup, monkeypatch)
    def forbidden(*args, **kwargs):
        raise AssertionError("Accepted replay cannot resolve current inputs.")
    monkeypatch.setattr(planning, "resolve_plan", forbidden)
    monkeypatch.setattr(planning, "load_resources", forbidden)
    monkeypatch.setattr(setup.registry, "observation", forbidden)
    assert setup.admissions.record(setup.request, key) == receipt
    for change in (dict(setup.request, expected_connection_revision=99), {"not": "a valid request"}):
        with pytest.raises(ContractError) as caught:
            setup.admissions.record(change, key)
        assert caught.value.code == "ADMISSION_IDEMPOTENCY_CONFLICT"
    assert counts(setup.admissions) == [1, 1, 1, 1]


@pytest.mark.asyncio
@pytest.mark.parametrize("fault", ["revision", "plan", "approval", "metadata", "roles", "artifact", "head",
                                 "envelope", "unimplemented", "calls"])
async def test_fresh_invalid_record_never_leaves_acceptance(tmp_path, monkeypatch, fault):
    setup = await approved_setup(tmp_path)
    request = deepcopy(setup.request)
    fields = dict(revision="expected_connection_revision", plan="execution_plan_sha256",
        approval="expected_context_approval_sha256", metadata="expected_metadata_sha256",
        roles="role_configuration_sha256", artifact="planning_resources_sha256", head="expected_head_revision")
    if fault in fields:
        request[fields[fault]] = 9 if fault in {"revision","head"} else "f"*64
    elif fault == "envelope":
        request["judge_reserve_tokens"] = request["plan"]["selection"]["budget"]["max_total_tokens"]
    else:
        from test_local_agent_v2_onboarding_api import plan_request
        selection = deepcopy(request["plan"]["selection"])
        if fault == "unimplemented":
            selection["attack_profile_id"] = "prompt-probing-v1"
        else:
            selection["budget"]["max_provider_calls"] = 1
        resolved = planning.resolve_plan(setup.registry, request["registration_id"], dict(schema_version=HOST,
            kind="PLAN_REQUEST", registration_id=request["registration_id"], expected_connection_revision=1,
            target_context_sha256=request["target_context_sha256"], selection=selection))
        request.update(plan=resolved["plan"], execution_plan_sha256=resolved["execution_plan_sha256"],
                       role_configuration_sha256=digest(resolved["plan"]["role_assignments"]))
    prohibit_delivery(setup, monkeypatch)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=application(setup)), base_url="http://test",
            headers={"X-SecMate-Local-Run":"confirmed"}) as client:
        response = await client.post(ENDPOINT, json=request, headers={"Idempotency-Key":str(uuid4())})
        assert response.status_code in {409, 422}, response.text
        assert str(tmp_path) not in response.text
    assert counts(setup.admissions) == [0, 0, 0, 0]
    assert not setup.admissions.repository.store.path.exists()


@pytest.mark.asyncio
@pytest.mark.parametrize("phase", ["packet_inserted", "before_commit", "after_commit"])
async def test_rollback_and_lost_acknowledgment(tmp_path, monkeypatch, phase):
    setup = await approved_setup(tmp_path)
    key = str(uuid4())
    def failure(at):
        if at == phase:
            raise OSError("Fictional interrupted recording; must not expose details.")
    setup.admissions.fault = failure
    prohibit_delivery(setup, monkeypatch)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=application(setup)), base_url="http://test",
            headers={"X-SecMate-Local-Run":"confirmed"}) as client:
        response = await client.post(ENDPOINT, json=setup.request, headers={"Idempotency-Key":key})
        assert response.status_code == 503 and "Fictional" not in response.text
    committed = phase == "after_commit"
    assert counts(setup.admissions) == ([1,1,1,1] if committed else [0,0,0,0])
    setup.admissions = V2Admissions(setup.registry)
    receipt = setup.admissions.record(setup.request, key)
    assert receipt["admission_state"] == "RECORDED_NOT_EXECUTABLE"
    assert counts(setup.admissions) == [1,1,1,1]


@pytest.mark.asyncio
async def test_concurrent_same_key_and_distinct_keys(tmp_path, monkeypatch):
    setup = await approved_setup(tmp_path)
    key = str(uuid4())
    prohibit_delivery(setup, monkeypatch)
    barrier = threading.Barrier(2)
    def record(key):
        barrier.wait(timeout=5)
        try:
            return setup.admissions.record(setup.request, key)
        except ContractError as error:
            assert error.status == 503
            return None
    with ThreadPoolExecutor(max_workers=2) as pool:
        one, two = list(pool.map(record, [key, key]))
    assert one is not None or two is not None
    original = setup.admissions.record(setup.request, key)
    assert all(item is None or item == original for item in (one,two))
    assert counts(setup.admissions) == [1,1,1,1]
    barrier = threading.Barrier(2)
    keys = [str(uuid4()),str(uuid4())]
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(record, keys))
    for new_key in keys:
        assert setup.admissions.record(setup.request, new_key)["execution_permitted"] is False
    assert counts(setup.admissions) == [3,3,3,3]


@pytest.mark.asyncio
@pytest.mark.parametrize("name", ["jobs", "registry", "contexts", "record-store"])
async def test_contention_is_bounded_and_does_not_leave_locks(tmp_path, monkeypatch, name):
    setup = await approved_setup(tmp_path)
    if name == "record-store":
        setup.admissions.repository.store.initialize()
    path = dict(jobs=setup.registry.jobs_path, registry=setup.registry.store.path,
        contexts=setup.registry.contexts.store.path, **{"record-store":setup.admissions.repository.store.path})[name]
    with SQLITE_CONNECT(path, timeout=.01) as writer:
        writer.execute("BEGIN IMMEDIATE")
        prohibit_delivery(setup, monkeypatch)
        began = monotonic()
        with pytest.raises(ContractError) as caught:
            setup.admissions.record(setup.request,str(uuid4()))
        assert caught.value.status == 503 and monotonic()-began < 2.5
        writer.rollback()
    assert setup.admissions.record(setup.request,str(uuid4()))["execution_permitted"] is False


@pytest.mark.asyncio
async def test_material_source_changes_are_pinned_and_input_writers_serialize(tmp_path, monkeypatch):
    setup = await approved_setup(tmp_path)
    observed = []
    def probe(phase):
        if phase != "inputs_locked":
            return
        # Existing SQLite writer cannot alter material inputs through acceptance.
        with pytest.raises(sqlite3.OperationalError, match="locked"):
            with SQLITE_CONNECT(setup.registry.store.path, timeout=.01) as db:
                db.execute("BEGIN IMMEDIATE")
        # Windows read-sharing handles deny writable opens without altering data.
        with pytest.raises(OSError):
            with planning.ARTIFACT.open("r+b"):
                pass
        observed.append(phase)
    setup.admissions.fault = probe
    prohibit_delivery(setup, monkeypatch)
    assert setup.admissions.record(setup.request,str(uuid4()))["execution_permitted"] is False
    assert observed == ["inputs_locked"]


@pytest.mark.asyncio
async def test_revisioned_heads_are_immutable_and_replay_original_revision(tmp_path):
    setup = await approved_setup(tmp_path)
    key = str(uuid4())
    receipt = setup.admissions.record(setup.request,key)
    head = deepcopy(receipt["head"])
    head["record_revision"] = 2
    with setup.admissions.repository.store.connection(write=True) as db:
        setup.admissions.repository.append_revision(db,1,head)
    with pytest.raises(ContractError):
        with setup.admissions.repository.store.connection(write=True) as db:
            setup.admissions.repository.append_revision(db,1,head)
    assert setup.admissions.record(setup.request,key) == receipt
    assert setup.admissions.get(head["admission_id"])["head"] == head
    with pytest.raises(LocalStoreError):
        with setup.admissions.repository.store.connection(write=True) as db:
            db.execute("UPDATE admission_actions SET request_sha256='bad'")
    assert setup.admissions.record(setup.request,key) == receipt


@pytest.mark.asyncio
async def test_process_interruption_rolls_back_uncommitted_record(tmp_path):
    setup = await approved_setup(tmp_path)
    code = r'''
import os,sys,json
from pathlib import Path
from unittest.mock import patch
root=Path(sys.argv[1]); os.environ["SECMATE_API_DATA_ROOT"]=str(root)
def forbidden(*a,**k): raise AssertionError("No external request or process allowed in recorder")
with patch("dotenv.load_dotenv",return_value=False), patch("socket.getaddrinfo",forbidden), \
     patch("socket.create_connection",forbidden), patch("socket.socket.connect",forbidden), \
     patch("subprocess.Popen",forbidden):
 from secmate_api.local_agent_v2_registrations import V2Registrations
 from secmate_api.local_agent_v2_admissions import V2Admissions
 from secmate_api.target_connection import DestinationPolicy
 def stop(phase):
  if phase=="before_commit":
   print("TRANSACTION_OPEN",flush=True)
   sys.stdin.readline()
 registry=V2Registrations(root,DestinationPolicy('["http://127.0.0.1:18080"]'),root/"managed/run.lock",
                          providers=lambda:(True,True))
 V2Admissions(registry,fault=stop).record(json.loads(sys.argv[2]),sys.argv[3])
'''
    key = str(uuid4())
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", SECMATE_API_DATA_ROOT=str(tmp_path))
    # Test helper process only, not a worker/adapter/provider.
    child = subprocess.Popen([sys.executable,"-B","-c",code,str(tmp_path),json.dumps(setup.request),key],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
    try:
        assert await asyncio.wait_for(asyncio.to_thread(child.stdout.readline),15) == "TRANSACTION_OPEN\n"
    finally:
        child.kill()
        child.communicate(timeout=10)
    assert counts(setup.admissions) == [0,0,0,0]
    assert setup.admissions.record(setup.request,key)["execution_permitted"] is False


@pytest.mark.asyncio
async def test_actual_commit_failure_rolls_back_all_recording_rows(tmp_path, monkeypatch):
    setup = await approved_setup(tmp_path)
    setup.admissions.repository.store.initialize()
    key = str(uuid4())
    original = sqlite3.connect
    class FailedCommit(sqlite3.Connection):
        def commit(self):
            raise sqlite3.OperationalError("Fictional commit failure")
    def connect(database, *args, **kwargs):
        if str(setup.admissions.repository.store.path.name) in str(database):
            kwargs["factory"] = FailedCommit
        return original(database, *args, **kwargs)
    with monkeypatch.context() as patched:
        patched.setattr(sqlite3, "connect", connect)
        prohibit_delivery(setup, patched)
        with pytest.raises(ContractError) as caught:
            setup.admissions.record(setup.request,key)
        assert caught.value.code == "ADMISSION_RECORD_UNAVAILABLE"
        assert counts(setup.admissions) == [0,0,0,0]
    assert setup.admissions.record(setup.request,key)["execution_permitted"] is False
    assert counts(setup.admissions) == [1,1,1,1]


@pytest.mark.asyncio
async def test_real_revision_change_and_unknown_keep_replay_non_executing(tmp_path, monkeypatch):
    setup = await approved_setup(tmp_path)
    key = str(uuid4())
    receipt = setup.admissions.record(setup.request,key)
    setup.registry.replace(setup.request["registration_id"], dict(schema_version=HOST,
        kind="REGISTRATION_REPLACE", protocol="secmate-local-agent-http-v2", expected_connection_revision=1,
        endpoint_url="http://127.0.0.1:18080", connection_token="fictional-adapter-token"))
    with SQLITE_CONNECT(setup.registry.jobs_path) as db:
        db.execute("INSERT INTO local_agent_v2_holds VALUES ('UNKNOWN')")
    prohibit_delivery(setup, monkeypatch)
    assert setup.admissions.record(setup.request,key) == receipt
    with pytest.raises(ContractError) as caught:
        setup.admissions.record(setup.request,str(uuid4()))
    assert caught.value.status == 409
    with SQLITE_CONNECT(setup.registry.jobs_path) as db:
        assert db.execute("SELECT state FROM local_agent_v2_holds").fetchall() == [("UNKNOWN",)]
        assert db.execute("SELECT * FROM jobs").fetchall() == []
    assert counts(setup.admissions) == [1,1,1,1]


@pytest.mark.asyncio
async def test_current_role_configuration_change_is_not_recorded(tmp_path, monkeypatch):
    setup = await approved_setup(tmp_path)
    from secmate_api.profiles import MODEL_PROFILES_BY_ID
    monkeypatch.setattr(MODEL_PROFILES_BY_ID["groq-qwen-attacker"], "model", "different-role-configuration")
    prohibit_delivery(setup, monkeypatch)
    with pytest.raises(ContractError) as caught:
        setup.admissions.record(setup.request,str(uuid4()))
    assert caught.value.code == "ADMISSION_INPUT_CONFLICT"
    assert counts(setup.admissions) == [0,0,0,0]


@pytest.mark.asyncio
async def test_fixed_lock_order_and_missing_reads_do_not_initialize(tmp_path, monkeypatch):
    setup = await approved_setup(tmp_path)
    from secmate_api.local_agent_store import Store
    Store(tmp_path,"registry").initialize()  # Existing optional legacy participant.
    original = sqlite3.connect
    order = []
    def connect(database,*args,**kwargs):
        db = original(database,*args,**kwargs)
        name = str(database)
        def trace(sql):
            if sql == "BEGIN IMMEDIATE" and database != ":memory:":
                order.append(name)
        db.set_trace_callback(trace)
        return db
    monkeypatch.setattr(sqlite3,"connect",connect)
    prohibit_delivery(setup,monkeypatch)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=application(setup)),base_url="http://test",
            headers={"X-SecMate-Local-Run":"confirmed"}) as client:
        missing = await client.get(f"{ENDPOINT}/{uuid4()}?source=host-v2")
        assert missing.status_code == 404 and missing.json()["execution_permitted"] is False
        assert not setup.admissions.repository.store.path.exists()
        record = await client.post(ENDPOINT,json=setup.request,headers={"Idempotency-Key":str(uuid4())})
        assert record.status_code == 201,record.text
    expected = [setup.registry.jobs_path,setup.registry.store.path,setup.registry.contexts.store.path,
                setup.registry.legacy_path,setup.admissions.repository.store.path]
    assert order == [path.as_uri()+"?mode=rw" for path in expected]


@pytest.mark.asyncio
async def test_shared_deadline_rolls_back_and_releases_source_handles(tmp_path,monkeypatch):
    setup = await approved_setup(tmp_path)
    import secmate_api.local_agent_v2_admissions as admission_module
    import secmate_api.local_agent_store as store_module
    import secmate_api.local_agent_v2_store as readonly_module
    clock = [100.]
    for module in (admission_module,store_module,readonly_module):
        monkeypatch.setattr(module,"monotonic",lambda:clock[0])
    def expire(phase):
        if phase == "before_commit":
            clock[0] = 103.
    setup.admissions.fault = expire
    with pytest.raises(ContractError) as caught:
        setup.admissions.record(setup.request,str(uuid4()))
    assert caught.value.status == 503
    assert counts(setup.admissions) == [0,0,0,0]
    # Open only, never mutate a source artifact: proves no surviving read pin.
    with planning.ARTIFACT.open("r+b"):
        pass
    for path in (setup.registry.jobs_path,setup.registry.store.path,setup.registry.contexts.store.path):
        with SQLITE_CONNECT(path,timeout=.01) as db:
            db.execute("BEGIN IMMEDIATE")
            db.rollback()


@pytest.mark.asyncio
async def test_admission_errors_and_confirmation_are_explicitly_non_executing(tmp_path):
    setup = await approved_setup(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=application(setup)),base_url="http://test") as client:
        responses = [await client.post(ENDPOINT,content=b"not-json"),
                     await client.get(ENDPOINT),
                     await client.get(f"{ENDPOINT}/{uuid4()}?source=host-v2")]
        assert [r.status_code for r in responses] == [403,405,404]
        for response in responses:
            value = response.json()
            setup.registry.schemas.validate("AdmissionErrorV2",value)
            assert value["admission_state"] == "RECORDED_NOT_EXECUTABLE"
            assert value["execution_permitted"] is False and value["recording_confirmed"] is False
        assert not setup.admissions.repository.store.path.exists()


@pytest.mark.asyncio
async def test_production_recording_composition_does_not_enable_start(tmp_path,monkeypatch):
    from secmate_api import main
    setup = await approved_setup(tmp_path)
    monkeypatch.setattr(main.local_agent_v2_admissions,"registry",setup.registry)
    monkeypatch.setattr(main.local_agent_v2_admissions,"contracts",setup.registry.schemas)
    monkeypatch.setattr(main.local_agent_v2_admissions,"repository",setup.admissions.repository)
    prohibit_delivery(setup,monkeypatch)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app),base_url="http://test",
            headers={"X-SecMate-Local-Run":"confirmed"}) as client:
        recorded = await client.post(ENDPOINT,json=setup.request,headers={"Idempotency-Key":str(uuid4())})
        assert recorded.status_code == 201,recorded.text
        value = recorded.json()
        assert value["execution_permitted"] is False
        assert (await client.get(f'{ENDPOINT}/{value["head"]["admission_id"]}?source=host-v2')).status_code == 200
        # Existing v2 public Start explicitly remains rejected before any cache/
        # ownership/dispatch, independently of the configuration record.
        request = dict(schema_version=HOST,kind="START_REQUEST",registration_id=setup.request["registration_id"],
            expected_connection_revision=1,target_context_sha256=setup.request["target_context_sha256"],
            execution_plan_sha256=setup.request["execution_plan_sha256"],selection=setup.request["plan"]["selection"])
        result = await client.post("/api/v1/local-agent-assessments",json=request,
                                   headers={"Idempotency-Key":str(uuid4())})
        # The existing older-groundwork Start dispatcher does not consume the
        # current host-v2 DTO yet. Do not widen or restore compatibility here.
        assert result.status_code == 422 and result.json()["error"]["code"] == "INVALID_REQUEST"
