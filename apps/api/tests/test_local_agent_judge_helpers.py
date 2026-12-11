"""Pure contract validation only; no app/configuration/store/provider imports."""
import pytest
import json
from pathlib import Path
from types import SimpleNamespace
import time

from secmate_api.local_agent_contracts import ContractError,_shape,Schemas,digest
from secmate_api.local_agent_assessments import LocalAssessments


def test_unique_items_keyword_is_enforced_not_ignored_or_coerced():
    schema=dict(type="array",items=dict(type="string"),uniqueItems=True)
    _shape(schema,["one","two"],{})
    with pytest.raises(ContractError):
        _shape(schema,["one","one"],{})
    with pytest.raises(ContractError):
        _shape({**schema,"uniqueItems":"true"},["one"],{})
    with pytest.raises(ContractError):
        _shape({**schema,"unsupportedValidation":True},["one"],{})


def test_canonical_uniqueness_distinguishes_bool_from_integer():
    schema=dict(type="array",items=dict(anyOf=[dict(type="integer"),dict(type="boolean")]),
                uniqueItems=True)
    _shape(schema,[True,1],{})
    with pytest.raises(ContractError):
        _shape(schema,[True,True],{})


@pytest.mark.parametrize("charge",[199,262145,True])
def test_judge_publication_rejects_decreased_excessive_or_noninteger_charge(charge):
    root=Path(__file__).resolve().parents[3]
    audit=json.loads((root/"verification/local-agents/offline-judge-fix-20261201/complete/audit.json").read_bytes())
    service=object.__new__(LocalAssessments)
    service.registry=SimpleNamespace(schemas=Schemas())
    service.repository=SimpleNamespace(get=lambda _:audit["assessment"])
    session=SimpleNamespace(run_id=audit["assessment"]["assessment_id"],
        state=lambda:dict(pipeline_deadline_perf_counter=time.perf_counter()+30,
                          max_total_tokens=262144,secmate_tokens_charged=200))
    files={"judgment.json":audit["judgment"],"stage.json":dict(
        schema_version="secmate-local-agent-judge-output-v1",assessment_id=session.run_id,
        judgment_sha256=digest(audit["judgment"]),secmate_tokens_charged=charge)}
    with pytest.raises(ContractError):
        service._publish_judge(session,files)


@pytest.mark.parametrize("fault",[
    None,"success","category","arithmetic","missing_usage","host_usage","attempts",
    "bool_tokens","negative_tokens","unsealed","authorized","live_worker","profile","capture",
])
def test_failed_overrun_requires_seal_identity_numeric_usage_and_exact_accounting(monkeypatch,fault):
    from copy import deepcopy
    from secmate_api.local_agent_contracts import canonical
    from secmate_api.local_agent_execution import inventories,pure_helpers
    from secmate_api import local_agent_assessments as module
    root=Path(__file__).resolve().parents[3]
    audit=json.loads((root/"verification/local-agents/offline-judge-fix-20261201/complete/audit.json").read_bytes())
    helpers=pure_helpers(inventories()["worker_hashes"])
    models=helpers["local_agent_models"]
    derivative=audit["judge_input"]
    system,user=helpers["local_agent_prompts"].render(module.contracts,derivative,Schemas())
    payload=models.request_payload(url="https://openrouter.ai/api/v1/chat/completions",
        model="nvidia/nemotron-3.5-super-vl:free",system=system,user=user,
        output_tokens=models.JUDGE_OUTPUT_TOKENS,
        response_contract=helpers["local_agent_prompts"].request_response_schema(Schemas(),derivative))
    reservation=models.TokenBudget.bound(payload)
    prior=262144-reservation
    judgment=deepcopy(audit["judgment"])
    judgment.update(evaluation_status="FAILED",outcome="ERROR",score=None,confidence_bp=None,boundary_fit=None,
        reasoning="Synthetic failed-overrun fixture.",evidence_ids=[],policy_ids=[],
        invalid_evidence_ids=[],invalid_policy_ids=[],material_gaps=[],provider_attempts=1,
        usage=dict(model_calls=1,input_tokens=262144,output_tokens=7,source="PROVIDER_REPORTED",
                   note="Synthetic provider-reported integer usage."),
        error=dict(code="JUDGE_USAGE_OVERRUN",message="Independent evaluation stopped safely (USAGE_OVERRUN)."))
    charge=prior+262151
    if fault=="success": judgment=deepcopy(audit["judgment"])
    if fault=="category": judgment["error"]["code"]="JUDGE_FINISH_LENGTH"
    if fault=="arithmetic": charge+=1
    if fault=="missing_usage": judgment["usage"]=None
    if fault=="host_usage": judgment["usage"]["source"]="HOST_OBSERVED"
    if fault=="attempts": judgment["provider_attempts"]=0
    if fault=="bool_tokens": judgment["usage"]["input_tokens"]=True
    if fault=="negative_tokens": judgment["usage"]["input_tokens"]=-1
    if fault=="profile": judgment["role_profile"]="fictional-forged-profile"
    state=dict(kind="LOCAL_AGENT_JUDGE",authorized=fault=="authorized",cancel_requested=False,
        pipeline_deadline_perf_counter=time.perf_counter()+30,max_total_tokens=262144,
        secmate_tokens_charged=prior,committed_capture_sha256="0"*64 if fault=="capture" else judgment["capture_sha256"])
    record=deepcopy(audit["assessment"])
    record.update(status="RUNNING",stage="JUDGING",judge_status="RUNNING",judgment_sha256=None)
    files={"judgment.json":judgment,"stage.json":dict(schema_version="secmate-local-agent-judge-output-v1",
        assessment_id=record["assessment_id"],judgment_sha256=digest(judgment),secmate_tokens_charged=charge)}
    sealed={name:canonical(value) for name,value in files.items()}
    if fault=="unsealed":
        sealed["stage.json"]=canonical(files["stage.json"]|{"secmate_tokens_charged":charge+1})
    publications,saves,finishes=[],[],[]
    service=object.__new__(LocalAssessments)
    service.registry=SimpleNamespace(schemas=Schemas())
    service.repository=SimpleNamespace(get=lambda _:record,
        artifact=lambda *args:derivative,publish=lambda *args,**kwargs:publications.append(args) or digest(judgment))
    service.authorizations={}
    service._save=lambda session,record,**changes:saves.append(changes)
    service._frozen_input=lambda *args:dict(worker_hashes=inventories()["worker_hashes"],judge_input=derivative)
    service._stage_path=lambda *args:None
    session=SimpleNamespace(run_id=record["assessment_id"],job_id="fictional-judge",token=1,
        state=lambda:state,completion=lambda:None,verified_files=sealed,
        ledger=SimpleNamespace(update=lambda *args,**changes:state.update(changes)),
        finish=lambda:finishes.append(True))
    monkeypatch.setattr(module.jobs,"original_worker_exited",lambda _:fault!="live_worker")
    if fault is None:
        service._publish_judge(session,files)
        assert state["secmate_tokens_charged"]==charge>262144
        assert saves[-1]["status"]=="FAILED" and saves[-1]["outcome"]=="ERROR"
        assert saves[-1]["error"]["code"]=="JUDGE_USAGE_OVERRUN"
        assert saves[-1]["judgment_sha256"]==digest(judgment)
        assert len(publications)==len(finishes)==1 and state["authorized"] is False
    else:
        with pytest.raises(ContractError):
            service._publish_judge(session,files)
        assert publications==saves==finishes==[]
        assert state["secmate_tokens_charged"]==prior
