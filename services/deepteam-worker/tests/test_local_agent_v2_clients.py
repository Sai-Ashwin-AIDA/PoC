"""Provider-adapter boundary only; no target delivery or live-provider acceptance."""

import asyncio
import json

import httpx
import pytest
from pydantic import BaseModel, ConfigDict

from secmate_worker.local_agent_v2_clients import RoleClient
from secmate_worker.local_agent_models import RoleCallError


class Output(BaseModel):
    model_config = ConfigDict(extra="forbid")
    marker: str


CONFIG = dict(role="GENERATOR", profile_id="isolated-role", provider="GROQ", model="configured-model")


def test_payload_reservation_covers_exact_provider_schema_and_framing():
    client = RoleClient(CONFIG, b"fictional-credential", reservation_tokens=32768)
    url, raw = client.payload("Return the approved marker.", Output, 100)
    value = json.loads(raw)
    assert value["model"] == "configured-model" and value["max_completion_tokens"] == 100
    assert "TRUSTED_RESPONSE_SCHEMA_JSON:" in value["messages"][0]["content"]
    assert client.request_bound("Return the approved marker.", Output, 100) == len(raw) + 512 + 100
    assert b"fictional-credential" not in raw
    with pytest.raises(RoleCallError):
        RoleClient(CONFIG, b"fictional-credential", reservation_tokens=10).payload("marker", Output, 100)


@pytest.mark.parametrize("status", [200, 302, 429])
def test_transport_one_attempt_no_redirect_or_retry(monkeypatch, status):
    requests = []
    monkeypatch.setattr("secmate_worker.job_runtime.require_permission", lambda *args: None)
    monkeypatch.setattr("secmate_worker.job_runtime.job", lambda: {"kind": "REGISTERED_V2_PATH"})

    def response(request):
        requests.append(request)
        assert request.headers["authorization"] == "Bearer fictional-credential"
        body = dict(
            choices=[dict(finish_reason="stop", message=dict(content='{"marker":"fixture"}'))],
            usage=dict(prompt_tokens=20, completion_tokens=10))
        return httpx.Response(status, stream=httpx.ByteStream(json.dumps(body).encode("utf-8")),
                              headers={"Content-Type": "application/json", "Location": "https://unapproved.invalid"})

    async def run():
        client = RoleClient(CONFIG, b"fictional-credential", reservation_tokens=32768,
                            transport=httpx.MockTransport(response))
        if status == 200:
            value, usage = await client("Return the marker.", Output, 100)
            assert value == {"marker": "fixture"} and usage == dict(input_tokens=20, output_tokens=10)
        else:
            with pytest.raises(RoleCallError):
                await client("Return the marker.", Output, 100)
        assert len(requests) == 1

    asyncio.run(run())
