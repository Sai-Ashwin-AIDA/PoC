"""Single-attempt role boundary with whole-request conservative token reservation."""

import json
import time
import asyncio

import httpx

from .local_agent_gateway import excludes

JUDGE_OUTPUT_TOKENS = 8192


class ModelBudgetError(ValueError):
    pass


FAILURE_CODES = frozenset({
    "CONFIG","RESERVATION","PERMISSION","DEADLINE","TIMEOUT","TRANSPORT",
    "HTTP_AUTH","HTTP_QUOTA","HTTP_RATE_LIMIT","HTTP_BAD_REQUEST","HTTP_CLIENT","HTTP_SERVER","HTTP_OTHER",
    "ENCODING","SIZE","ENVELOPE_JSON","ENVELOPE","SECRET","CONTENT_EMPTY","CONTENT_JSON",
    "FINISH_LENGTH","FINISH_FILTER","FINISH_TOOLS","FINISH_UNSUPPORTED","USAGE_OVERRUN","INTERNAL",
})


def validated_usage(value):
    """Return only bounded integer counts; never retain provider prose/extra fields."""
    if type(value) is dict:
        a,b=value.get("prompt_tokens"),value.get("completion_tokens")
        if type(a) is int and type(b) is int and a>=0 and b>=0 and a+b<=9007199254740991:
            return dict(prompt_tokens=a,completion_tokens=b)
    return None


def observed_usage(value, *, attempted=True):
    value=validated_usage(value)
    result=dict(model_calls=int(attempted),input_tokens=None,output_tokens=None,source="HOST_OBSERVED",
        note="Host request count only; unavailable or invalid provider usage retains its conservative reservation.")
    if value is not None:
        result.update(input_tokens=value["prompt_tokens"],output_tokens=value["completion_tokens"],
            source="PROVIDER_REPORTED",note="Validated provider-reported input/output counts, not an evaluation verdict.")
    return result


class RoleCallError(ModelBudgetError):
    """Allowlisted host category and numeric usage only; no raw exception/body text."""
    def __init__(self, code):
        self.code=code if code in FAILURE_CODES else "INTERNAL"
        self.attempted=False
        self.usage=None
        super().__init__(self.code)


def provider_response_schema(response_contract):
    """Nvidia wire projection only; the full trusted/host schema stays unchanged.

    Only uniqueItems has demonstrated endpoint incompatibility. Unknown keywords
    and instance-valued annotations are retained, not silently normalized away.
    """
    result=json.loads(json.dumps(response_contract,ensure_ascii=True,allow_nan=False))
    def project(schema):
        if type(schema) is not dict:
            return
        schema.pop("uniqueItems",None)
        for name in ("$defs","definitions","properties","patternProperties","dependentSchemas"):
            if type(schema.get(name)) is dict:
                for child in schema[name].values():
                    project(child)
        for name in ("items","additionalItems","additionalProperties","contains","propertyNames",
                     "not","if","then","else","unevaluatedItems","unevaluatedProperties","contentSchema"):
            child=schema.get(name)
            if type(child) is list:
                for item in child:
                    project(item)
            else:
                project(child)
        for name in ("allOf","anyOf","oneOf","prefixItems"):
            if type(schema.get(name)) is list:
                for child in schema[name]:
                    project(child)
    project(result)
    return result


def request_payload(*, url, model, system, user, output_tokens, response_contract=None):
    """Identical pure payload builder for projection, reservation and transmission."""
    if url not in {"https://api.groq.com/openai/v1/chat/completions",
                   "https://openrouter.ai/api/v1/chat/completions"}:
        raise RoleCallError("CONFIG")
    payload=dict(model=model,messages=[{"role":"system","content":system},{"role":"user","content":user}],
                 temperature=0,max_tokens=output_tokens)
    if "api.groq.com" in url:
        payload["max_completion_tokens"]=payload.pop("max_tokens")
        payload["reasoning_effort"]="none"
    if response_contract is not None:
        # Trusted host-derived contract only, never provider/user-selected routing.
        # Public endpoint metadata advertises json_schema support for this exact
        # profile on Nvidia (slug nvidia); unsupported requests must fail closed.
        if (url!="https://openrouter.ai/api/v1/chat/completions"
            or model!="nvidia/nemotron-3.5-super-vl:free"
            or type(response_contract) is not dict or response_contract.get("type")!="object"
            or response_contract.get("additionalProperties") is not False):
            raise RoleCallError("CONFIG")
        try:
            schema=provider_response_schema(response_contract)
        except (TypeError,ValueError):
            raise RoleCallError("CONFIG") from None
        payload["response_format"]=dict(type="json_schema",json_schema=dict(
            name="secmate_judge_response",strict=True,schema=schema))
        payload["provider"]=dict(only=["nvidia"],require_parameters=True,allow_fallbacks=False)
    return payload


class TokenBudget:
    def __init__(self, ceiling, *, charged=0):
        if type(ceiling) is not int or not 1 <= ceiling <= 262144 or type(charged) is not int or not 0 <= charged <= ceiling:
            raise ModelBudgetError("Invalid universal aggregate budget.")
        self.ceiling, self.charged = ceiling, charged
        self.pending = 0
        self.pending_output = 0

    @staticmethod
    def bound(payload):
        # Serialize *all* request fields, messages, schemas, role/model framing.
        # ASCII JSON is conservative for the approved byte-tokenized role models.
        output = payload.get("max_completion_tokens",payload.get("max_tokens"))
        if type(output) is not int or output < 1:
            raise ModelBudgetError("A bounded completion is required.")
        raw = json.dumps(payload,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False)
        amount = len(raw.encode("ascii"))+512+output
        # Deliberately use a smaller local Nemotron window than its advertised
        # 1,000,000 context. Two single-attempt roles fit the aggregate maximum
        # even when neither response supplies refundable usage.
        limits = {"qwen/qwen3.8-27b": (131072,1200),
                  "nvidia/nemotron-3.5-super-vl:free": (131072,JUDGE_OUTPUT_TOKENS)}
        if payload.get("model") not in limits:
            raise ModelBudgetError("Unsupported bounded role model.")
        context, completion = limits[payload["model"]]
        if output > completion or amount > context:
            raise ModelBudgetError("Role context or completion limit exceeded.")
        return amount

    def reserve(self,payload):
        amount = self.bound(payload)
        if self.pending or self.charged+amount > self.ceiling:
            raise ModelBudgetError("Aggregate generation/Judge input/output budget exhausted.")
        self.pending = amount
        self.pending_output = payload.get("max_completion_tokens",payload.get("max_tokens"))

    def settle(self,usage):
        # Missing/invalid provider usage never refunds a reservation.
        if not self.pending:
            raise ModelBudgetError("No outstanding reservation to settle.")
        charged = self.pending
        usage=validated_usage(usage)
        overrun = False
        if usage is not None:
            charged=usage["prompt_tokens"]+usage["completion_tokens"]
            overrun = charged > self.pending or usage["completion_tokens"] > self.pending_output
        # Retain valid numeric usage exactly once, including a completion-only
        # overrun hidden by unused conservative input headroom.
        self.charged += charged
        self.pending = 0
        self.pending_output = 0
        if overrun:
            raise ModelBudgetError("Provider usage exceeded its approved allowance.")


async def one_call(*, contracts, security, budget, url, model, key, system, user,
                   output_tokens, deadline, permission, transport=None, response_contract=None):
    """No retries/repair. The caller supplies a fixed trusted role URL/profile."""
    attempted=False
    usage=None
    reserved_here=False
    def allowed():
        try:
            permission("PROVIDER")
        except Exception:
            raise RoleCallError("PERMISSION") from None
    try:
        if not key:
            raise RoleCallError("CONFIG")
        if time.perf_counter()>=deadline:
            raise RoleCallError("DEADLINE")
        payload=request_payload(url=url,model=model,system=system,user=user,output_tokens=output_tokens,
                                response_contract=response_contract)
        try:
            budget.reserve(payload)
            reserved_here=True
        except ModelBudgetError:
            raise RoleCallError("RESERVATION") from None
        allowed()
        with security.connection.scoped_transport_logging():
            async with httpx.AsyncClient(trust_env=False,follow_redirects=False,cookies=None,
                                         timeout=min(45,max(0.001,deadline-time.perf_counter())),
                                         transport=transport) as client:
                allowed()
                if time.perf_counter()>=deadline:
                    raise RoleCallError("DEADLINE")
                async with asyncio.timeout(max(0,deadline-time.perf_counter())):
                    attempted=True  # Includes uncertain transmission/transport failure; never retry.
                    async with client.stream("POST",url,json=payload,
                        headers={"Authorization":"Bearer "+key,"Accept":"application/json",
                                 "Accept-Encoding":"identity"}) as response:
                        if response.status_code!=200:
                            status=response.status_code
                            category=("HTTP_AUTH" if status in (401,403) else "HTTP_QUOTA" if status==402
                                else "HTTP_RATE_LIMIT" if status==429 else "HTTP_BAD_REQUEST" if status==400
                                else "HTTP_CLIENT" if 400<=status<500
                                else "HTTP_SERVER" if 500<=status<600 else "HTTP_OTHER")
                            raise RoleCallError(category)
                        if response.headers.get("content-encoding","identity")!="identity":
                            raise RoleCallError("ENCODING")
                        raw = bytearray()
                        async for chunk in response.aiter_raw():
                            allowed()
                            if len(raw)+len(chunk)>131072:
                                raise RoleCallError("SIZE")
                            raw.extend(chunk)
                        try:
                            value = contracts.parse_json(bytes(raw),131072)
                        except Exception:
                            raise RoleCallError("ENVELOPE_JSON") from None
                        if type(value) is not dict:
                            raise RoleCallError("ENVELOPE")
                        # Settle once BEFORE content/finish/schema/citation handling.
                        # A parsed provider usage object is independent of those outcomes.
                        usage=validated_usage(value.get("usage"))
                        try:
                            budget.settle(usage)
                        except ModelBudgetError:
                            raise RoleCallError("USAGE_OVERRUN") from None
                        choices = value.get("choices")
                        if (value.get("error") is not None or type(choices) is not list or len(choices)!=1
                            or type(choices[0]) is not dict or type(choices[0].get("message")) is not dict):
                            raise RoleCallError("ENVELOPE")
                        choice=choices[0]; message=choice["message"]
                        finish=choice.get("finish_reason")
                        if finish!="stop":
                            category=("FINISH_LENGTH" if finish in ("length","max_tokens","max_output_tokens")
                                else "FINISH_FILTER" if finish=="content_filter"
                                else "FINISH_TOOLS" if finish in ("tool_calls","function_call")
                                else "FINISH_UNSUPPORTED")
                            raise RoleCallError(category)
                        if message.get("tool_calls") or message.get("function_call"):
                            raise RoleCallError("FINISH_TOOLS")
                        text=message.get("content")
                        if type(text) is not str or not text.strip():
                            raise RoleCallError("CONTENT_EMPTY")
                        try:
                            excludes(text,key)
                            excludes(text,system)
                        except Exception:
                            raise RoleCallError("SECRET") from None
                        try:
                            parsed = contracts.parse_json(text.encode("utf-8"),65536)
                        except Exception:
                            raise RoleCallError("CONTENT_JSON") from None
                        try:
                            excludes(parsed,key)  # Also catches JSON-escaped secrets.
                            excludes(parsed,system)
                        except Exception:
                            raise RoleCallError("SECRET") from None
                        return parsed, usage
    except RoleCallError as error:
        error.attempted=attempted
        error.usage=observed_usage(usage,attempted=attempted)
        raise
    except (TimeoutError,httpx.TimeoutException):
        error=RoleCallError("TIMEOUT"); error.attempted=attempted
        error.usage=observed_usage(usage,attempted=attempted)
        raise error from None
    except httpx.TransportError:
        error=RoleCallError("TRANSPORT"); error.attempted=attempted
        error.usage=observed_usage(usage,attempted=attempted)
        raise error from None
    except Exception:
        error=RoleCallError("INTERNAL"); error.attempted=attempted
        error.usage=observed_usage(usage,attempted=attempted)
        raise error from None
    finally:
        if reserved_here and budget.pending:
            budget.settle(None)
