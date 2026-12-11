import pytest

from secmate_worker.local_agent_models import TokenBudget, ModelBudgetError, JUDGE_OUTPUT_TOKENS,provider_response_schema,request_payload


def payload():
    return dict(model="qwen/qwen3.8-27b",
                messages=[{"role":"system","content":"policy"},{"role":"user","content":"😀\r\n"}],
                max_tokens=100)


def test_full_request_output_and_framing_are_reserved_together():
    budget = TokenBudget(10000)
    first = payload()
    budget.reserve(first)
    reserved = budget.pending
    assert reserved > 100+512
    budget.settle(None)
    assert budget.charged == reserved
    budget.reserve(first)
    budget.settle({"prompt_tokens":10,"completion_tokens":5})
    assert budget.charged == reserved+15
    with pytest.raises(ModelBudgetError):
        TokenBudget(1).reserve(first)


def test_reported_overrun_is_not_hidden_or_retried():
    budget = TokenBudget(10000)
    budget.reserve(payload())
    with pytest.raises(ModelBudgetError):
        budget.settle({"prompt_tokens":10000,"completion_tokens":100})
    assert budget.charged == 10100 and budget.pending == 0
    with pytest.raises(ModelBudgetError):
        budget.reserve(payload())


def test_finite_aggregate_and_independent_context_output_limits():
    budget = TokenBudget(262144)
    for model, output in (("qwen/qwen3.8-27b",1200),
                          ("nvidia/nemotron-3.5-super-vl:free",JUDGE_OUTPUT_TOKENS)):
        request = dict(model=model,messages=[{"role":"user","content":"x"*90000}],max_tokens=output)
        budget.reserve(request)
        budget.settle(None)
        with pytest.raises(ModelBudgetError):
            TokenBudget.bound({**request,"max_tokens":output+1})
        with pytest.raises(ModelBudgetError):
            TokenBudget.bound({**request,"messages":[{"role":"user","content":"x"*131072}]})
    assert 180000 < budget.charged < 262144
    for ceiling in (262145,0,True):
        with pytest.raises(ModelBudgetError):
            TokenBudget(ceiling)


def test_exact_context_boundary_and_unknown_profile_fail_closed():
    request = dict(model="nvidia/nemotron-3.5-super-vl:free",
                   messages=[{"role":"user","content":""}],max_tokens=JUDGE_OUTPUT_TOKENS)
    overhead = TokenBudget.bound(request)
    request["messages"][0]["content"] = "x"*(131072-overhead)
    assert TokenBudget.bound(request)==131072
    request["messages"][0]["content"] += "x"
    with pytest.raises(ModelBudgetError):
        TokenBudget.bound(request)
    with pytest.raises(ModelBudgetError):
        TokenBudget.bound({**payload(),"model":"unknown"})


def test_nvidia_projection_changes_only_unique_items_and_never_mutates_original():
    from copy import deepcopy
    contract=dict(type="object",additionalProperties=False,required=["rows"],
        properties=dict(rows=dict(type="array",uniqueItems=True,minItems=1,maxItems=3,
            items=dict(anyOf=[dict(type="array",uniqueItems=True,items=dict(type="string",pattern="^[A-Z]+$")),
                             {"$ref":"#/$defs/ids"}]))),
        **{"$defs":{"ids":dict(type="array",uniqueItems=True,items=dict(type="string"))},
           "x-unproven-keyword":dict(mode="must-remain"),
           "default":{"uniqueItems":"instance data, not a schema keyword"}})
    before=deepcopy(contract)
    expected=deepcopy(contract)
    del expected["properties"]["rows"]["uniqueItems"]
    del expected["properties"]["rows"]["items"]["anyOf"][0]["uniqueItems"]
    del expected["$defs"]["ids"]["uniqueItems"]
    projected=provider_response_schema(contract)
    assert projected==expected and contract==before
    assert projected["x-unproven-keyword"]==before["x-unproven-keyword"]
    # A property named uniqueItems is data-shape identity, not that keyword.
    named=dict(type="object",properties={"uniqueItems":dict(type="array",uniqueItems=True)})
    assert provider_response_schema(named)==dict(type="object",properties={"uniqueItems":dict(type="array")})


def test_derived_host_schema_prompt_and_actual_wire_accounting_remain_distinct():
    from copy import deepcopy
    from test_local_agent_judge import judge_fixture
    from secmate_worker.local_agent_prompts import render,response_schema,request_response_schema
    contracts,schemas,derivative,_=judge_fixture()
    original=response_schema(schemas)
    before=deepcopy(original)
    system,user=render(contracts,derivative,schemas)
    wire=request_payload(url="https://openrouter.ai/api/v1/chat/completions",
        model="nvidia/nemotron-3.5-super-vl:free",system=system,user=user,
        output_tokens=JUDGE_OUTPUT_TOKENS,response_contract=request_response_schema(schemas,derivative))
    assert original==before
    assert contracts.canonical(original).decode("ascii") in wire["messages"][0]["content"]
    for name in ("evidence_ids","policy_ids"):
        assert original["properties"][name]["uniqueItems"] is True
        assert "uniqueItems" not in wire["response_format"]["json_schema"]["schema"]["properties"][name]
    assert b'"uniqueItems"' not in contracts.canonical(wire["response_format"])
    unprojected=deepcopy(wire)
    unprojected["response_format"]["json_schema"]["schema"]=request_response_schema(schemas,derivative)
    amount=TokenBudget.bound(wire)
    assert amount==len(contracts.canonical(wire))+512+JUDGE_OUTPUT_TOKENS
    assert TokenBudget.bound(unprojected)>amount
    budget=TokenBudget(amount)
    budget.reserve(wire)
    budget.settle(None)
    assert budget.charged==amount
