import asyncio
import contextlib
import json
import time
from types import SimpleNamespace

import httpx
import pytest

from secmate_worker.local_agent_models import TokenBudget, one_call
from secmate_worker.local_agent_prompts import render
from test_local_agent_projection import exchange
from secmate_worker.local_agent_projection import build_projection


class Stream(httpx.AsyncByteStream):
    def __init__(self, raw):
        self.raw = raw

    async def __aiter__(self):
        yield self.raw


@pytest.mark.parametrize("case", ["valid", "invalid_json", "reasoning_prefix", "length_valid", "empty_length", "non200", "malformed_usage", "reported_overrun"])
def test_provider_boundary(case):
    contracts, _, _, _ = exchange()
    budget = TokenBudget(262144)
    usage = {"prompt_tokens": 11, "completion_tokens": 7}
    if case == "malformed_usage":
        usage = {"prompt_tokens": True, "completion_tokens": 7}
    if case == "reported_overrun":
        usage = {"prompt_tokens": 200000, "completion_tokens": 7}
    text = '{"ok":true}'
    if case == "invalid_json":
        text = '{"ok":'
    if case == "reasoning_prefix":
        text = '<think>analysis</think>{"ok":true}'
    if case == "empty_length":
        text = ""
    envelope = {"choices": [{"finish_reason": "length" if "length" in case else "stop",
                              "message": {"content": text}}],
                "usage": usage}
    calls = []

    def handle(request):
        calls.append(True)
        return httpx.Response(503 if case == "non200" else 200,
                              stream=Stream(json.dumps(envelope).encode()))

    security = SimpleNamespace(connection=SimpleNamespace(scoped_transport_logging=contextlib.nullcontext))
    async def run():
        return await one_call(contracts=contracts, security=security, budget=budget,
            url="https://openrouter.ai/api/v1/chat/completions",
            model="nvidia/nemotron-3.5-super-vl:free", key="offline-fixture-key",
            system="fixture policy", user="fixture evidence", output_tokens=1000,
            deadline=time.perf_counter()+10, permission=lambda _: None,
            transport=httpx.MockTransport(handle))
    if case in {"invalid_json", "reasoning_prefix", "empty_length", "non200", "reported_overrun"}:
        with pytest.raises(Exception):
            asyncio.run(run())
    else:
        parsed, _ = asyncio.run(run())
        assert parsed == {"ok": True}
    assert len(calls) == 1 and budget.pending == 0
    if case in {"valid", "length_valid"}:
        assert budget.charged == 18
    elif case == "reported_overrun":
        assert budget.charged == 200007
    else:
        assert budget.charged > 1000
    print(case, "charged", budget.charged)


def test_renderer_missing_explicit_wire_schema():
    contracts, schemas, capture, spec = exchange()
    derivative = build_projection(contracts, schemas, capture, spec, fits=lambda _: True)
    system, user = render(contracts, derivative)
    assert "Return only score" in system
    assert "JSON object" not in system
    assert "material_gaps:[]" not in system
    assert "additionalProperties" not in system
    assert "UNTRUSTED_EVIDENCE_JSON:" in user
