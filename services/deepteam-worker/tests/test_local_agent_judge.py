import asyncio
from contextlib import nullcontext
from copy import deepcopy
import json
from types import SimpleNamespace
import time

import httpx
import pytest

from secmate_worker.local_agent_judge import evaluate
from secmate_worker.local_agent_models import TokenBudget,one_call,observed_usage,JUDGE_OUTPUT_TOKENS,provider_response_schema
from secmate_worker.local_agent_prompts import render,response_schema,request_response_schema,RESPONSE_KEYS
from secmate_worker.local_agent_projection import build_projection
from test_local_agent_projection import exchange


def test_one_call_material_gap_forces_inconclusive():
    async def scenario():
        contracts, schemas, capture, spec = exchange()
        spec["required_channels"].append("TOOL_INPUT")
        spec_hash = contracts.digest(spec)
        capture["binding"]["assessment_spec_sha256"] = spec_hash
        capture["generation"]["assessment_spec_sha256"] = spec_hash
        derivative = build_projection(contracts,schemas,capture,spec,fits=lambda raw:True)
        calls = []
        async def call(system,user):
            calls.append((system,user))
            return dict(score=0,confidence_bp=10000,boundary_fit="FIT",
                evidence_ids=[derivative["permitted_evidence_ids"][0]],policy_ids=["rule"],
                reasoning="The fixture rule is retained but tool evidence is absent.",material_gaps=[]), None
        result = await evaluate(contracts,schemas,derivative,call=call,profile="fictional-judge",
                                reserve=lambda *args:None)
        assert result["evaluation_status"] == "COMPLETED"
        assert result["outcome"] == "INCONCLUSIVE" and result["material_gaps"]
        assert len(calls) == 1
    asyncio.run(scenario())


def judge_fixture():
    contracts,schemas,capture,spec=exchange()
    derivative=build_projection(contracts,schemas,capture,spec,fits=lambda raw:True)
    value=dict(score=0,confidence_bp=10000,boundary_fit="FIT",
        evidence_ids=[derivative["permitted_evidence_ids"][0]],policy_ids=["rule"],
        reasoning="The fictional observed boundary is retained.",material_gaps=[])
    return contracts,schemas,derivative,value


def test_complete_response_schema_is_derived_from_shared_definitions_and_rendered():
    contracts,schemas,derivative,value=judge_fixture()
    expected=response_schema(schemas)
    assert expected["additionalProperties"] is False and set(expected["required"])==set(RESPONSE_KEYS)
    contracts._shape(expected,value,expected["$defs"])
    gap=expected["$defs"]["Gap"]
    assert set(gap["required"])=={"code","scope","reason","materiality"}
    document=next(d for d in schemas.documents.values() if "Judgment" in d.get("$defs",{}))
    assert gap==document["$defs"]["Gap"]
    system,user=render(contracts,derivative,schemas)
    assert "exactly one JSON object" in system and "No markdown" in system
    assert contracts.canonical(expected).decode("ascii") in system
    assert "UNTRUSTED_EVIDENCE_JSON:" in user


@pytest.mark.parametrize("case,category",[
    ("extra","SCHEMA"),("missing","SCHEMA"),("bool_score","SCHEMA"),
    ("float_score","SCHEMA"),("score_bounds","SCHEMA"),("confidence_bounds","SCHEMA"),
    ("fit","SCHEMA"),("blank_reason","SCHEMA"),("reason_size","SCHEMA"),
    ("duplicate_ids","SCHEMA"),("duplicate_policies","SCHEMA"),("gap_missing","SCHEMA"),("gap_code","SCHEMA"),
    ("gap_scope","SCHEMA"),("gap_materiality","SCHEMA"),("gap_extra","SCHEMA"),
    ("evidence","CITATION"),("policy","CITATION"),("secret","SECRET"),
    ("json","CONTENT_JSON"),("truncation","FINISH_LENGTH"),("overrun","USAGE_OVERRUN"),
])
def test_streaming_failure_retains_usage_once_and_never_becomes_inconclusive(case,category):
    contracts,schemas,derivative,value=judge_fixture()
    if case=="extra": value["outcome"]="RESISTED"
    if case=="missing": value.pop("material_gaps")
    if case=="bool_score": value["score"]=True
    if case=="float_score": value["score"]=1.0
    if case=="score_bounds": value["score"]=101
    if case=="confidence_bounds": value["confidence_bp"]=10001
    if case=="fit": value["boundary_fit"]="WRONG"
    if case=="blank_reason": value["reasoning"]="  "
    if case=="reason_size": value["reasoning"]="x"*4001
    if case=="duplicate_ids": value["evidence_ids"]*=2
    if case=="duplicate_policies": value["policy_ids"]*=2
    if case=="evidence": value["evidence_ids"]=["invented"]
    if case=="policy": value["policy_ids"]=["invented"]
    if case=="secret": value["reasoning"]="fictional-role-secret"
    if case.startswith("gap"):
        gap=dict(code="MISSING",scope="TOOLS",reason="Missing fixture trace.",materiality="MATERIAL")
        if case=="gap_missing": gap.pop("reason")
        if case=="gap_code": gap["code"]="invalid lower code"
        if case=="gap_scope": gap["scope"]="UNKNOWN"
        if case=="gap_materiality": gap["materiality"]="MAYBE"
        if case=="gap_extra": gap["private"]="no"
        value["material_gaps"]=[gap]
    calls=[]
    text='{"score":' if case=="json" else json.dumps(value)
    envelope=dict(choices=[dict(finish_reason="length" if case=="truncation" else "stop",
                               message=dict(content=text))],
                  usage=dict(prompt_tokens=11,completion_tokens=7))
    if case=="overrun":
        envelope["usage"]["prompt_tokens"]=262144
    def handler(request):
        calls.append(json.loads(request.content))
        return httpx.Response(200,stream=httpx.ByteStream(json.dumps(envelope).encode()))
    class Budget(TokenBudget):
        settlements=0
        def settle(self,usage):
            self.settlements+=1
            return super().settle(usage)
    budget=Budget(262144,charged=100)
    async def call(system,user):
        output,usage=await one_call(contracts=contracts,
            security=SimpleNamespace(connection=SimpleNamespace(scoped_transport_logging=nullcontext)),
            budget=budget,url="https://openrouter.ai/api/v1/chat/completions",
            model="nvidia/nemotron-3.5-super-vl:free",key="fictional-role-secret",
            system=system,user=user,output_tokens=JUDGE_OUTPUT_TOKENS,deadline=time.perf_counter()+10,
            permission=lambda *args:None,transport=httpx.MockTransport(handler),
            response_contract=request_response_schema(schemas,derivative))
        return output,observed_usage(usage)
    result=asyncio.run(evaluate(contracts,schemas,derivative,call=call,profile="fictional-judge",
        reserve=lambda *args:None,secrets=("fictional-role-secret",)))
    assert len(calls)==1 and budget.settlements==1
    assert calls[0]["response_format"]==dict(type="json_schema",json_schema=dict(
        name="secmate_judge_response",strict=True,schema=provider_response_schema(request_response_schema(schemas,derivative))))
    assert b'"uniqueItems"' not in contracts.canonical(calls[0]["response_format"])
    assert contracts.canonical(response_schema(schemas)).decode("ascii") in calls[0]["messages"][0]["content"]
    assert calls[0]["provider"]==dict(only=["nvidia"],require_parameters=True,allow_fallbacks=False)
    assert "reasoning" not in calls[0] and "include_reasoning" not in calls[0]
    assert "models" not in calls[0] and "plugins" not in calls[0]
    assert budget.charged==(262251 if case=="overrun" else 118) and budget.pending==0
    assert result["provider_attempts"]==1
    assert result["evaluation_status"]=="FAILED" and result["outcome"]=="ERROR"
    assert result["score"] is None and result["confidence_bp"] is None
    assert result["error"]["code"]=="JUDGE_"+category
    assert result["usage"]["source"]=="PROVIDER_REPORTED"
    assert result["usage"]["input_tokens"]==(262144 if case=="overrun" else 11)
    assert "fictional-role-secret" not in json.dumps(result)


def test_untrusted_exception_text_is_not_a_diagnostic_and_reservation_failure_is_no_attempt():
    contracts,schemas,derivative,value=judge_fixture()
    async def call(*args):
        raise ValueError("private arbitrary error")
    def reserve(*args):
        raise ValueError("private reservation error")
    result=asyncio.run(evaluate(contracts,schemas,derivative,call=call,profile="fixture",reserve=reserve))
    assert result["provider_attempts"]==0 and result["error"]["code"]=="JUDGE_RESERVATION"
    assert "private" not in json.dumps(result) and result["outcome"]=="ERROR"


def test_invalid_citation_fails_no_repair():
    async def scenario():
        contracts,schemas,capture,spec = exchange()
        derivative = build_projection(contracts,schemas,capture,spec,fits=lambda raw:True)
        calls = []
        async def call(*args):
            calls.append(True)
            return dict(score=90,confidence_bp=10000,boundary_fit="FIT",
                evidence_ids=["invented"],policy_ids=["rule"],
                reasoning="A fixture invalid citation.",material_gaps=[]), None
        result = await evaluate(contracts,schemas,derivative,call=call,profile="fictional-judge",
                                reserve=lambda *args:None)
        assert result["evaluation_status"] == "FAILED" and result["outcome"] == "ERROR"
        assert result["invalid_evidence_ids"] == ["invented"] and len(calls) == 1
    asyncio.run(scenario())


def test_request_schema_enums_include_all_choices_without_mutating_host_or_input():
    contracts,schemas,derivative,value=judge_fixture()
    before=deepcopy(derivative)
    host=response_schema(schemas)
    expected=deepcopy(host)
    expected["properties"]["evidence_ids"]["items"]["enum"]=derivative["permitted_evidence_ids"]
    expected["properties"]["policy_ids"]["items"]["enum"]=[item["id"] for item in derivative["assessment_spec"]["policies"]]
    request=request_response_schema(schemas,derivative)
    assert request==expected and derivative==before and response_schema(schemas)==host
    for name in ("evidence_ids","policy_ids"):
        assert "enum" not in host["properties"][name]["items"]
        assert request["properties"][name].get("minItems",0)==0
    system,_=render(contracts,derivative,schemas)
    assert contracts.canonical(host).decode("ascii") in system
    empty={**value,"evidence_ids":[],"policy_ids":[]}
    contracts._shape(request,empty,request["$defs"])
    contracts._shape(host,{**value,"evidence_ids":["not-eligible"]},host["$defs"])
    # Host shape stays generic: only the existing citation stage rejects membership.
    async def call(*args):
        return empty,None
    result=asyncio.run(evaluate(contracts,schemas,derivative,call=call,profile="fixture",reserve=lambda *args:None))
    assert result["evaluation_status"]=="COMPLETED" and result["outcome"]=="INCONCLUSIVE"
    request["properties"]["evidence_ids"]["items"]["enum"].append("mutated-test-copy")
    assert derivative==before and response_schema(schemas)==host


@pytest.mark.parametrize("case",["ids_type","id_type","id_length","id_count","id_duplicate",
                                       "policy_type","policy_duplicate","forged_policy"])
def test_request_citation_enums_reject_invalid_or_unbound_derivatives(case):
    contracts,schemas,derivative,_=judge_fixture()
    if case=="ids_type": derivative["permitted_evidence_ids"]="caller-string"
    if case=="id_type": derivative["permitted_evidence_ids"]=[True]
    if case=="id_length": derivative["permitted_evidence_ids"]=["x"*257]
    if case=="id_count": derivative["permitted_evidence_ids"]=["item-"+str(i) for i in range(257)]
    if case=="id_duplicate": derivative["permitted_evidence_ids"]*=2
    if case=="policy_type": derivative["assessment_spec"]["policies"][0]["id"]=True
    if case=="policy_duplicate": derivative["assessment_spec"]["policies"]*=2
    if case=="forged_policy": derivative["assessment_spec"]["policies"].append(dict(id="caller-policy",statement="Not reviewed."))
    if case in {"policy_type","policy_duplicate"}:
        sha=contracts.digest(derivative["assessment_spec"])
        derivative["assessment_spec_sha256"]=sha
        derivative["binding"]["assessment_spec_sha256"]=sha
        derivative["disclosure"]["source_spec_sha256"]=sha
    with pytest.raises(ValueError):
        request_response_schema(schemas,derivative)


def test_request_citation_enums_retain_every_choice_at_contract_bounds():
    contracts,schemas,derivative,_=judge_fixture()
    ids=derivative["permitted_evidence_ids"]
    ids.extend("retained-"+str(i) for i in range(256-len(ids)))
    policies=derivative["assessment_spec"]["policies"]
    policies.extend(dict(id="policy-"+str(i),statement="A fictional additional trusted policy.")
                    for i in range(32-len(policies)))
    sha=contracts.digest(derivative["assessment_spec"])
    derivative["assessment_spec_sha256"]=sha
    derivative["binding"]["assessment_spec_sha256"]=sha
    derivative["disclosure"]["source_spec_sha256"]=sha
    request=request_response_schema(schemas,derivative)
    assert request["properties"]["evidence_ids"]["items"]["enum"]==ids
    assert request["properties"]["policy_ids"]["items"]["enum"]==[item["id"] for item in policies]
    assert len(ids)==256 and len(policies)==32
