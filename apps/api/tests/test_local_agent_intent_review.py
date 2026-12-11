"""Read-only accepted-intent review, fictional stores and no worker/provider."""
from uuid import uuid4

import httpx
import pytest

from secmate_api import main
from secmate_api.local_agent_api import make_registration_router
from secmate_api.local_agent_intent_review import inspect_start_intent
from secmate_api.local_agent_contracts import ContractError
from test_local_agent_assessments import prepared,start_request


def accepted(prepared,terminal=False):
    service,registry,identifier,spec,intents=prepared
    key=str(uuid4())
    view=service.start(start_request(identifier,spec),key)
    if terminal:
        service.fail(service.sessions[view["assessment_id"]],"Fictional pre-execution failure.")
    return service,registry,identifier,key,view,intents


def test_terminal_intent_review_uses_accepted_receipt_without_dispatch_or_decryption(prepared):
    service,registry,identifier,key,view,intents=accepted(prepared,True)
    before=len(intents)
    result=inspect_start_intent(service,identifier,key)
    assert result["kind"]=="START_INTENT_REVIEW"
    assert result["registration_id"]==identifier and result["idempotency_key"]==key
    assert result["assessment_id"]==view["assessment_id"]
    assert result["status"]=="FAILED" and result["may_configure_distinct"] is True
    assert not result["requires_explicit_resolution"] and result["reason"] is None
    assert len(intents)==before==1 and registry.protector.decryptions==0
    assert inspect_start_intent(service,identifier,key)==result


def test_active_or_missing_intent_cannot_be_reviewed_as_distinct(prepared):
    service,registry,identifier,key,view,intents=accepted(prepared)
    result=inspect_start_intent(service,identifier,key)
    assert not result["may_configure_distinct"]
    assert result["reason"]["code"]=="ASSESSMENT_ACTIVE"
    with pytest.raises(ContractError) as error:
        inspect_start_intent(service,identifier,str(uuid4()))
    assert error.value.code=="START_INTENT_NOT_FOUND"
    assert len(intents)==1 and registry.protector.decryptions==0


@pytest.mark.parametrize("barrier",["ownership","writers","pending"])
def test_terminal_review_does_not_release_global_barriers(prepared,monkeypatch,barrier):
    service,registry,identifier,key,view,intents=accepted(prepared,True)
    if barrier=="writers":
        monkeypatch.setattr("secmate_api.local_agent_intent_review._writers_settled",lambda _:False)
    else:
        monkeypatch.setattr(service,"ownership_busy" if barrier=="ownership" else "pending_resolution",lambda:True)
    result=inspect_start_intent(service,identifier,key)
    assert not result["may_configure_distinct"]
    assert result["reason"]["code"]=="OWNERSHIP_BUSY"
    assert registry.protector.decryptions==0 and len(intents)==1


def test_corrupt_accepted_binding_cannot_be_used_as_review_proof(prepared):
    service,registry,identifier,key,view,intents=accepted(prepared,True)
    from secmate_api.local_agent_contracts import digest
    from secmate_api.local_agent_intent_review import ACTION
    operation=digest(["POST",ACTION,key])
    from secmate_api import jobs
    with jobs.RequestCache(service.lock_path).ledger.connection() as connection:
        connection.execute("UPDATE requests SET body_hash=? WHERE request_key=?",("0"*64,operation))
    with pytest.raises(ContractError) as error:
        inspect_start_intent(service,identifier,key)
    assert error.value.code=="START_OUTCOME_REVIEW_REQUIRED"
    assert registry.protector.decryptions==0


def test_resolved_local_ownership_does_not_erase_original_remote_unknown(prepared):
    service,registry,identifier,key,view,intents=accepted(prepared,True)
    from secmate_api import jobs
    with jobs.RequestCache(service.lock_path).ledger.connection() as connection:
        connection.execute("UPDATE jobs SET payload=json_set(payload,'$.remote_disposition','UNKNOWN') "
            "WHERE json_extract(payload,'$.run_id')=?",(view["assessment_id"],))
    result=inspect_start_intent(service,identifier,key)
    assert not result["may_configure_distinct"]
    assert result["reason"]["code"]=="START_OUTCOME_REVIEW_REQUIRED"


@pytest.mark.asyncio
async def test_actual_main_intent_review_is_get_only_and_read_only(prepared,monkeypatch):
    service,registry,identifier,key,view,intents=accepted(prepared,True)
    monkeypatch.setattr(main,"local_agent_assessment_service",service)
    path="/api/v1/local-agent-registrations/"+identifier+"/start-intents/"+key
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app),base_url="http://fixture") as client:
        result=await client.get(path)
        assert result.status_code==200 and result.json()["may_configure_distinct"]
        assert result.headers["cache-control"]=="no-store"
        assert (await client.get(path+"?release=1")).status_code==400
        assert (await client.request("GET",path,content=b"{}")).status_code==422
        rejected=await client.post(path,headers={"X-SecMate-Local-Run":"confirmed"})
        assert rejected.status_code==405 and rejected.headers["allow"]=="GET"
    assert registry.protector.decryptions==0 and len(intents)==1
