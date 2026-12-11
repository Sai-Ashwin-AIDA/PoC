"""Fictional offline purge: never touches a real data root or external process."""
from uuid import uuid4
import json

import httpx
import pytest

from secmate_api import jobs,main
from secmate_api.local_agent_contracts import ContractError
from secmate_api.local_agent_intent_review import inspect_start_intent
from secmate_api.local_agent_purge import purge_failed,purged_view,read_purge
from test_local_agent_assessments import prepared,start_request


def failed(prepared):
    service,registry,identifier,spec,intents=prepared
    key=str(uuid4())
    view=service.start(start_request(identifier,spec),key)
    service.fail(service.sessions[view["assessment_id"]],"Fictional pre-execution failure.")
    return service,registry,identifier,spec,intents,key,view["assessment_id"]


def test_exact_failed_purge_removes_dataset_and_preserves_accepted_proof(prepared):
    service,registry,registration,spec,intents,key,identifier=failed(prepared)
    with registry.store.connection() as db:
        credential=tuple(db.execute("SELECT * FROM credentials").fetchone())
    result=purge_failed(service.root,[identifier],confirmed=True)
    assert result["purged_assessment_ids"]==[identifier] and result["tombstones_retained"]
    assert service.repository.get(identifier) is None and service.repository.page()["items"]==[]
    assert not (service.repository.root/"admissions"/identifier).exists()
    assert purged_view(service.root,identifier)["kind"]=="PURGED_ASSESSMENT"
    assert read_purge(service.root,identifier)["status"]=="FAILED"
    proof=inspect_start_intent(service,registration,key)
    assert proof["assessment_id"]==identifier and proof["may_configure_distinct"]
    with registry.store.connection() as db:
        assert tuple(db.execute("SELECT * FROM credentials").fetchone())==credential
    assert registry.get(registration)["owner_approval"]["status"]=="APPROVED"
    with pytest.raises(ContractError):
        service.start(start_request(registration,spec),key)
    assert len(intents)==1 and registry.protector.decryptions==0
    distinct=service.start(start_request(registration,spec),str(uuid4()))
    assert distinct["assessment_id"]!=identifier and len(intents)==2


def test_shared_object_and_unselected_failed_assessment_are_preserved(prepared):
    service,registry,registration,spec,intents,key,first=failed(prepared)
    other=service.start(start_request(registration,spec),str(uuid4()))
    service.fail(service.sessions[other["assessment_id"]],"Another fictional failure.")
    purge_failed(service.root,[first],confirmed=True)
    assert service.repository.get(other["assessment_id"])["status"]=="FAILED"
    assert service.repository.artifact(other["assessment_id"],"SPEC")==spec
    assert service.repository.artifact(first,"SPEC") is None


def test_no_confirmation_or_active_ownership_cannot_purge(prepared):
    service,registry,registration,spec,intents,key,identifier=failed(prepared)
    with pytest.raises(ContractError):purge_failed(service.root,[identifier])
    active=service.start(start_request(registration,spec),str(uuid4()))
    with pytest.raises(ContractError):purge_failed(service.root,[identifier],confirmed=True)
    assert service.repository.get(identifier)["status"]=="FAILED"
    assert service.repository.get(active["assessment_id"])["status"]=="RUNNING"


def test_original_unknown_cannot_be_purged_even_if_local_resolution_is_false(prepared):
    service,registry,registration,spec,intents,key,identifier=failed(prepared)
    with jobs.JobLedger(service.lock_path).connection() as db:
        db.execute("UPDATE jobs SET payload=json_set(payload,'$.remote_disposition','UNKNOWN') "
            "WHERE json_extract(payload,'$.run_id')=?",(identifier,))
    with pytest.raises(ContractError):purge_failed(service.root,[identifier],confirmed=True)
    assert service.repository.get(identifier)["status"]=="FAILED"


def test_corrupt_tombstone_is_not_a_safe_missing_run(prepared):
    service,registry,registration,spec,intents,key,identifier=failed(prepared)
    purge_failed(service.root,[identifier],confirmed=True)
    path=service.root/"local-agent-purged/records"/(identifier+".json")
    data=json.loads(path.read_bytes());data["payload"]["registration_id"]=str(uuid4())
    path.write_text(json.dumps(data),encoding="utf-8")
    with pytest.raises(ContractError):purged_view(service.root,identifier)


def test_explicit_purge_can_resume_after_file_cleanup_interruption(prepared,monkeypatch):
    service,registry,registration,spec,intents,key,identifier=failed(prepared)
    import secmate_api.local_agent_purge as purge
    original=purge.shutil.rmtree
    def interrupted(*args,**kwargs):raise OSError("Fictional file cleanup interruption")
    monkeypatch.setattr(purge.shutil,"rmtree",interrupted)
    with pytest.raises(OSError):purge_failed(service.root,[identifier],confirmed=True)
    assert service.repository.get(identifier) is None
    assert purged_view(service.root,identifier) is None  # No false completed purge.
    monkeypatch.setattr(purge.shutil,"rmtree",original)
    purge_failed(service.root,[identifier],confirmed=True)
    view=purged_view(service.root,identifier)
    purge_failed(service.root,[identifier],confirmed=True)
    assert purged_view(service.root,identifier)==view
    assert inspect_start_intent(service,registration,key)["may_configure_distinct"]


@pytest.mark.asyncio
async def test_public_get_is_distinct_purge_dto_audit_is_410_no_browser_purge_route(prepared,monkeypatch):
    service,registry,registration,spec,intents,key,identifier=failed(prepared)
    purge_failed(service.root,[identifier],confirmed=True)
    from fastapi import FastAPI
    from secmate_api.local_agent_api import make_assessment_router,RegistrationMethods
    app=FastAPI();app.include_router(make_assessment_router(service,main._require_local_confirmed_request))
    app.add_middleware(RegistrationMethods,guard=main._require_local_confirmed_request)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://fixture") as client:
        path="/api/v1/local-agent-assessments/"+identifier
        response=await client.get(path)
        assert response.status_code==200 and response.json()["kind"]=="PURGED_ASSESSMENT"
        assert (await client.get(path+"/audit")).status_code==410
        assert (await client.delete(path,headers={"X-SecMate-Local-Run":"confirmed"})).status_code==405
    assert registry.protector.decryptions==0 and len(intents)==1
