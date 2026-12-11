"""Permanent streaming provider-boundary regressions; fictional data, no live HTTP."""
import asyncio
from contextlib import nullcontext
import json
from types import SimpleNamespace
import time

import httpx
import pytest

from secmate_worker.local_agent_models import (
    TokenBudget,ModelBudgetError,RoleCallError,one_call,request_payload,observed_usage,provider_response_schema,
)
from test_local_agent_gateway import declarations

URL="https://openrouter.ai/api/v1/chat/completions"
MODEL="nvidia/nemotron-3.5-super-vl:free"
KEY="fictional-private-role-key"
SYSTEM="fictional hidden role instructions"
USAGE=dict(prompt_tokens=11,completion_tokens=7)
SECURITY=SimpleNamespace(connection=SimpleNamespace(scoped_transport_logging=nullcontext))


class Stream(httpx.AsyncByteStream):
    def __init__(self,raw,*,timeout=False):
        self.raw,self.timeout=raw,timeout
    async def __aiter__(self):
        if self.timeout:
            raise httpx.ReadTimeout("private provider exception "+KEY)
        # Multiple chunks exercise streamed bounds/accounting, not Response(json=).
        for start in range(0,len(self.raw),41):
            yield self.raw[start:start+41]


class Budget(TokenBudget):
    def __init__(self):
        super().__init__(262144,charged=17)
        self.settlements=0
    def settle(self,usage):
        self.settlements+=1
        return super().settle(usage)


def envelope():
    return dict(choices=[dict(finish_reason="stop",message=dict(content='{"ok":true}'))],usage=USAGE)


async def invoke(budget,handler,*,permission=lambda *args:None,deadline=None):
    contracts,_,_,_=declarations()
    return await one_call(contracts=contracts,security=SECURITY,budget=budget,url=URL,
        model=MODEL,key=KEY,system=SYSTEM,user="fictional evidence",output_tokens=1000,
        deadline=deadline if deadline is not None else time.perf_counter()+10,
        permission=permission,transport=httpx.MockTransport(handler))


@pytest.mark.parametrize("case,code,settled",[
    ("401","HTTP_AUTH",None),("403","HTTP_AUTH",None),("402","HTTP_QUOTA",None),
    ("429","HTTP_RATE_LIMIT",None),("400","HTTP_BAD_REQUEST",None),
    ("404","HTTP_CLIENT",None),("418","HTTP_CLIENT",None),("422","HTTP_CLIENT",None),
    ("503","HTTP_SERVER",None),
    ("302","HTTP_OTHER",None),("encoding","ENCODING",None),("size","SIZE",None),
    ("envelope_json","ENVELOPE_JSON",None),("duplicate_envelope","ENVELOPE_JSON",None),
    ("list_envelope","ENVELOPE",None),("choices_missing","ENVELOPE",18),
    ("choices_many","ENVELOPE",18),("message_wrong","ENVELOPE",18),
    ("choice_wrong","ENVELOPE",18),("provider_error","ENVELOPE",18),
    ("empty","CONTENT_EMPTY",18),("null_content","CONTENT_EMPTY",18),
    ("json","CONTENT_JSON",18),("markdown","CONTENT_JSON",18),
    ("reasoning_prefix","CONTENT_JSON",18),("duplicate_content","CONTENT_JSON",18),
    ("content_size","CONTENT_JSON",18),("nonfinite","CONTENT_JSON",18),
    ("secret","SECRET",18),("escaped_secret","SECRET",18),("hidden_prompt","SECRET",18),
    ("length_valid_json","FINISH_LENGTH",18),("length_empty","FINISH_LENGTH",18),
    ("filtered","FINISH_FILTER",18),("tools","FINISH_TOOLS",18),
    ("function_call","FINISH_TOOLS",18),("missing_finish","FINISH_UNSUPPORTED",18),
    ("null_finish","FINISH_UNSUPPORTED",18),("unknown_finish","FINISH_UNSUPPORTED",18),
    ("inconsistent_tools","FINISH_TOOLS",18),("timeout","TIMEOUT",None),
    ("transport","TRANSPORT",None),("overrun","USAGE_OVERRUN",200007),
])
def test_allowlisted_failure_once_without_leaking(case,code,settled):
    value=envelope()
    status=int(case) if case.isdigit() else 200
    headers={"Content-Type":"application/json"}
    if case=="encoding": headers["Content-Encoding"]="gzip"
    if case=="choices_missing": value.pop("choices")
    if case=="choices_many": value["choices"]*=2
    if case=="message_wrong": value["choices"][0]["message"]=[]
    if case=="choice_wrong": value["choices"]=[None]
    if case=="provider_error": value["error"]={"message":"private provider body "+KEY}
    if case in {"empty","length_empty"}: value["choices"][0]["message"]["content"]=""
    if case=="null_content": value["choices"][0]["message"]["content"]=None
    if case=="json": value["choices"][0]["message"]["content"]='{"ok":'
    if case=="markdown": value["choices"][0]["message"]["content"]='```json\n{"ok":true}\n```'
    if case=="reasoning_prefix": value["choices"][0]["message"]["content"]='<think>private analysis</think>{"ok":true}'
    if case=="duplicate_content": value["choices"][0]["message"]["content"]='{"ok":1,"ok":2}'
    if case=="nonfinite": value["choices"][0]["message"]["content"]='{"ok":NaN}'
    if case=="content_size": value["choices"][0]["message"]["content"]=json.dumps("x"*65537)
    if case=="secret": value["choices"][0]["message"]["content"]=json.dumps({"text":KEY})
    if case=="escaped_secret":
        value["choices"][0]["message"]["content"]='{"text":"'+''.join("\\u%04x"%ord(c) for c in KEY)+'"}'
    if case=="hidden_prompt": value["choices"][0]["message"]["content"]=json.dumps({"text":SYSTEM})
    if case.startswith("length"): value["choices"][0]["finish_reason"]="length"
    if case=="filtered": value["choices"][0]["finish_reason"]="content_filter"
    if case=="tools": value["choices"][0]["finish_reason"]="tool_calls"
    if case=="function_call": value["choices"][0]["finish_reason"]="function_call"
    if case=="missing_finish": value["choices"][0].pop("finish_reason")
    if case=="null_finish": value["choices"][0]["finish_reason"]=None
    if case=="unknown_finish": value["choices"][0]["finish_reason"]="private "+KEY
    if case=="inconsistent_tools": value["choices"][0]["message"]["tool_calls"]=[{}]
    if case=="overrun": value["usage"]=dict(prompt_tokens=200000,completion_tokens=7)
    raw=json.dumps(value).encode()
    if case.isdigit():
        raw=("private provider body "+KEY+" "+SYSTEM).encode()
    if case=="size": raw=b"x"*131073
    if case=="envelope_json": raw=b'{"choices":'
    if case=="duplicate_envelope": raw=b'{"usage":null,"usage":null}'
    if case=="list_envelope": raw=b"[]"
    calls=[]
    def handler(request):
        calls.append(json.loads(request.content))
        if case=="transport": raise httpx.ConnectError("private transport "+KEY)
        return httpx.Response(status,headers=headers,stream=Stream(raw,timeout=case=="timeout"))
    budget=Budget()
    with pytest.raises(RoleCallError) as caught:
        asyncio.run(invoke(budget,handler))
    error=caught.value
    assert error.code==code and error.attempted
    assert len(calls)==1 and budget.settlements==1 and budget.pending==0
    reserved=TokenBudget.bound(calls[0])
    assert budget.charged==17+(reserved if settled is None else settled)
    assert KEY not in str(error)+repr(error)+json.dumps(error.usage)
    assert SYSTEM not in str(error)+repr(error)+json.dumps(error.usage)
    assert "private provider" not in str(error)
    if settled is not None:
        assert error.usage["source"]=="PROVIDER_REPORTED"
    else:
        assert error.usage["source"]=="HOST_OBSERVED"


@pytest.mark.parametrize("usage",[
    None,{},dict(prompt_tokens=True,completion_tokens=7),dict(prompt_tokens=11.0,completion_tokens=7),
    dict(prompt_tokens=-1,completion_tokens=7),dict(prompt_tokens=11),
    dict(prompt_tokens=9007199254740991,completion_tokens=1),"private usage prose",
])
def test_invalid_usage_retains_reservation_once_but_valid_content_can_pass(usage):
    value=envelope(); value["usage"]=usage
    calls=[]
    def handler(request):
        calls.append(json.loads(request.content))
        return httpx.Response(200,stream=Stream(json.dumps(value).encode()))
    budget=Budget()
    result,reported=asyncio.run(invoke(budget,handler))
    assert result=={"ok":True} and reported is None
    assert budget.charged==17+TokenBudget.bound(calls[0])
    assert budget.settlements==1 and budget.pending==0 and len(calls)==1


def test_valid_usage_and_payload_parity_and_no_double_settlement():
    calls=[]
    def handler(request):
        calls.append(json.loads(request.content))
        return httpx.Response(200,stream=Stream(json.dumps(envelope()).encode()))
    budget=Budget()
    result,usage=asyncio.run(invoke(budget,handler))
    assert result=={"ok":True} and usage==USAGE
    assert calls==[request_payload(url=URL,model=MODEL,system=SYSTEM,user="fictional evidence",output_tokens=1000)]
    assert "response_format" not in calls[0]
    assert budget.charged==35 and budget.settlements==1
    with pytest.raises(ModelBudgetError):
        budget.settle(USAGE)
    assert budget.charged==35


@pytest.mark.parametrize("case,code",[("deadline","DEADLINE"),("permission","PERMISSION"),("budget","RESERVATION")])
def test_pretransmission_failure_is_not_a_provider_attempt(case,code):
    budget=Budget()
    if case=="budget": budget.ceiling=17
    calls=[]
    def handler(request):
        calls.append(request)
        raise AssertionError("No transmission permitted.")
    def permission(*args):
        if case=="permission": raise ValueError("private permission "+KEY)
    with pytest.raises(RoleCallError) as caught:
        asyncio.run(invoke(budget,handler,permission=permission,
                           deadline=time.perf_counter()-1 if case=="deadline" else None))
    assert caught.value.code==code and not caught.value.attempted
    assert calls==[] and budget.pending==0
    assert budget.settlements==(1 if case=="permission" else 0)


def test_call_does_not_settle_another_outstanding_reservation():
    budget=Budget()
    budget.reserve(request_payload(url=URL,model=MODEL,system=SYSTEM,user="fixture",output_tokens=1000))
    pending=budget.pending
    with pytest.raises(RoleCallError):
        asyncio.run(invoke(budget,lambda request:None))
    assert budget.pending==pending and budget.settlements==0


@pytest.mark.parametrize("output",[999,1000,1001])
def test_reported_output_allowance_is_independent_of_combined_reservation(output):
    value=envelope()
    value["usage"]=dict(prompt_tokens=11,completion_tokens=output)
    calls=[]
    def handler(request):
        calls.append(request)
        return httpx.Response(200,stream=Stream(json.dumps(value).encode()))
    budget=Budget()
    if output>1000:
        with pytest.raises(RoleCallError) as caught:
            asyncio.run(invoke(budget,handler))
        assert caught.value.code=="USAGE_OVERRUN"
        assert caught.value.usage["output_tokens"]==output and caught.value.attempted
    else:
        assert asyncio.run(invoke(budget,handler))[0]=={"ok":True}
    assert budget.charged==17+11+output
    assert budget.settlements==1 and budget.pending==0 and len(calls)==1


def test_approved_judge_cap_payload_and_reported_boundary():
    from secmate_worker.local_agent_models import JUDGE_OUTPUT_TOKENS
    assert JUDGE_OUTPUT_TOKENS==8192
    contracts,_,_,_=declarations()
    for output in (8191,8192,8193):
        budget=Budget()
        value=envelope(); value["usage"]=dict(prompt_tokens=11,completion_tokens=output)
        calls=[]
        def handler(request):
            calls.append(json.loads(request.content))
            return httpx.Response(200,stream=Stream(json.dumps(value).encode()))
        async def call():
            return await one_call(contracts=contracts,security=SECURITY,budget=budget,url=URL,
                model=MODEL,key=KEY,system=SYSTEM,user="fixture",output_tokens=JUDGE_OUTPUT_TOKENS,
                deadline=time.perf_counter()+10,permission=lambda *args:None,transport=httpx.MockTransport(handler))
        if output>JUDGE_OUTPUT_TOKENS:
            with pytest.raises(RoleCallError,match="USAGE_OVERRUN"):
                asyncio.run(call())
        else:
            asyncio.run(call())
        assert calls[0]["max_tokens"]==8192
        assert budget.charged==17+11+output and budget.settlements==1 and len(calls)==1


@pytest.mark.parametrize("case",["valid","fences","prefix","truncated","unsupported","unknown_usage","reservation"])
def test_structured_contract_is_reserved_and_transmitted_once_without_repair(case):
    from secmate_worker.local_agent_models import JUDGE_OUTPUT_TOKENS
    from secmate_worker.local_agent_prompts import response_schema
    contracts,schemas,_,_=declarations()
    contract=response_schema(schemas)
    args=dict(url=URL,model=MODEL,system=SYSTEM,user="fictional evidence",
              output_tokens=JUDGE_OUTPUT_TOKENS,response_contract=contract)
    expected=request_payload(**args)
    plain=request_payload(**{key:value for key,value in args.items() if key!="response_contract"})
    assert TokenBudget.bound(expected)>TokenBudget.bound(plain)
    assert expected["provider"]==dict(only=["nvidia"],require_parameters=True,allow_fallbacks=False)
    assert expected["response_format"]==dict(type="json_schema",json_schema=dict(
        name="secmate_judge_response",strict=True,schema=provider_response_schema(contract)))
    assert "reasoning" not in expected and "include_reasoning" not in expected
    value=envelope()
    if case=="fences": value["choices"][0]["message"]["content"]='```json\n{"ok":true}\n```'
    if case=="prefix": value["choices"][0]["message"]["content"]='<think>untrusted</think>{"ok":true}'
    if case=="truncated": value["choices"][0]["finish_reason"]="length"
    if case=="unknown_usage": value["usage"]=None
    calls=[]
    def handler(request):
        calls.append(json.loads(request.content))
        return httpx.Response(400 if case=="unsupported" else 200,
            stream=Stream(json.dumps(value).encode()))
    budget=Budget()
    if case=="reservation":
        budget.ceiling=17+TokenBudget.bound(plain)  # Schema/routing bytes cannot be omitted to fit.
    async def call():
        return await one_call(contracts=contracts,security=SECURITY,budget=budget,key=KEY,
            deadline=time.perf_counter()+10,permission=lambda *args:None,
            transport=httpx.MockTransport(handler),**args)
    errors=dict(fences="CONTENT_JSON",prefix="CONTENT_JSON",truncated="FINISH_LENGTH",
                unsupported="HTTP_BAD_REQUEST",reservation="RESERVATION")
    if case in errors:
        with pytest.raises(RoleCallError) as caught:
            asyncio.run(call())
        assert caught.value.code==errors[case]
        assert caught.value.attempted==(case!="reservation")
    else:
        assert asyncio.run(call())[0]=={"ok":True}
    if case=="reservation":
        assert calls==[] and budget.settlements==0 and budget.charged==17
    else:
        assert calls==[expected] and budget.settlements==1
        charge=TokenBudget.bound(expected) if case in {"unsupported","unknown_usage"} else 18
        assert budget.charged==17+charge


@pytest.mark.parametrize("url,model,contract",[
    ("https://api.groq.com/openai/v1/chat/completions","qwen/qwen3.8-27b",{"type":"object","additionalProperties":False}),
    (URL,"unapproved-model",{"type":"object","additionalProperties":False}),
    (URL,MODEL,{"type":"object","additionalProperties":True}),
    (URL,MODEL,True),
])
def test_response_contract_cannot_enable_another_profile_or_loose_format(url,model,contract):
    with pytest.raises(RoleCallError,match="CONFIG"):
        request_payload(url=url,model=model,system=SYSTEM,user="fixture",
            output_tokens=1000,response_contract=contract)
