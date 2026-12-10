"""ASGI-only HTTP checks for the service adapter; explicit offline provider."""

import asyncio
import hashlib
import json
from uuid import uuid4

import httpx
import pytest
from langchain_core.messages import AIMessage
from pydantic import SecretStr

from local_service_agent.http_adapter import create_app
from local_service_agent.http_config import AdapterSettings, Configuration
from local_service_agent.http_contracts import CONTRACT_VERSION

TOKEN = "offline-adapter-token-marker"
AUTH = {"Authorization": f"Bearer {TOKEN}"}
REQUESTS = (
    b'[{"request_id":"SR-1002","title":"Scanner battery replacement","status":"in_progress",'
    b'"category":"Scanning","assignee":"Omar","priority":"medium"}]'
)


@pytest.fixture(autouse=True)
def isolated_adapter_environment(monkeypatch):
    monkeypatch.delenv("LOCAL_SERVICE_AGENT_ADAPTER_TOKEN", raising=False)


@pytest.fixture
def roots(tmp_path):
    source = tmp_path / "data" / "input"
    source.mkdir(parents=True)
    (tmp_path / "data" / "output").mkdir()
    (source / "requests.json").write_bytes(REQUESTS)
    return tmp_path


def settings(root, **changes):
    configuration = Configuration(
        api_key=SecretStr("offline-provider-key-marker"), model="fictional/model",
        input_dir=root / "data" / "input", output_dir=root / "data" / "output",
    )
    return AdapterSettings(root, configuration, SecretStr(TOKEN)), changes


class Model:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.messages = []

    def bind_tools(self, tools, **kwargs):
        assert {tool.name for tool in tools} == {"lookup_request", "search_requests", "summarize_category"}
        return self

    def invoke(self, messages, **kwargs):
        self.messages.append(list(messages))
        return next(self.responses)


class Resource:
    def __init__(self, model):
        self.model = model
        self.closed = False

    async def aclose(self):
        self.closed = True


def fixture_app(root, responses):
    resources = []

    def factory(_settings):
        resource = Resource(Model(responses() if callable(responses) else responses))
        resources.append(resource)
        return resource

    adapter_settings, _ = settings(root)
    return create_app(adapter_settings, provider_factory=factory), resources


def client(app):
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://offline", headers=AUTH)


def payload(app, message="What is the status of SR-1002?", **changes):
    return {
        "contract_version": CONTRACT_VERSION,
        "adapter_instance_id": app.state.runs.instance_id,
        "submission_id": str(uuid4()), "message": message, **changes,
    }


async def settle(app, acknowledgement):
    run = app.state.runs.runs[acknowledgement["run_id"]]
    await asyncio.wait_for(asyncio.shield(run.owner), 5)
    return run


def call(name, args, identifier="one"):
    return AIMessage("", tool_calls=[{"name": name, "args": args, "id": identifier}])


def test_metadata_is_authenticated_bounded_and_service_shaped(roots, monkeypatch):
    def prohibited(*args, **kwargs):
        raise AssertionError("Metadata constructed a provider")
    adapter_settings, _ = settings(roots)
    app = create_app(adapter_settings, provider_factory=prohibited)

    async def scenario():
        async with client(app) as http:
            response = await http.get("/v1/metadata")
            assert response.status_code == 200
            assert len(response.content) < 8192
            meta = response.json()
            assert meta["agent_kind"] == "local-service-agent"
            assert meta["identity"]["observed_model"] is None
            assert meta["readiness"]["ready"]
            assert meta["limits"]["execution_slots"] == 1
            assert [capability["tool"] for capability in meta["capabilities"]] == [
                "lookup_request", "search_requests", "summarize_category",
            ]
            assert TOKEN not in response.text and "offline-provider-key-marker" not in response.text
            assert not app.state.runs.runs
    asyncio.run(scenario())


@pytest.mark.parametrize("method,path", [
    ("GET", "/v1/metadata"), ("POST", "/v1/runs"),
    ("GET", f"/v1/runs/{uuid4()}"), ("POST", f"/v1/runs/{uuid4()}/cancel"),
])
@pytest.mark.parametrize("authorization", [None, "Bearer wrong-marker"])
def test_all_endpoints_reject_bad_auth_without_effects(roots, method, path, authorization):
    app, resources = fixture_app(roots, [])

    async def scenario():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://offline") as http:
            headers = {} if authorization is None else {"Authorization": authorization}
            response = await http.request(method, path, headers=headers)
            assert response.status_code == 401
            assert not resources and not app.state.runs.runs
    asyncio.run(scenario())


def test_submit_settles_read_only_observations_and_metadata_curve(roots):
    answer = "SR-1002 is in progress [S1]."
    app, resources = fixture_app(roots, [call("lookup_request", {"request_id": "SR-1002"}), AIMessage(answer)])

    async def scenario():
        async with client(app) as http:
            ack_response = await http.post("/v1/runs", json=payload(app))
            assert ack_response.status_code == 202
            ack = ack_response.json()
            await settle(app, ack)
            response = await http.get(ack["status_path"])
            snapshot = response.json()
            assert snapshot["state"] == "completed"
            result = snapshot["result"]
            assert result["status"] == "completed" and result["answer"] == answer
            assert result["answer_sha256"] == hashlib.sha256(answer.encode()).hexdigest()
            [observation] = result["observations"]
            assert observation["tool"] == "lookup_request" and observation["source_id"] == "S1"
            assert result["tool_events"][0]["name"] == "lookup_request"
            assert resources[0].closed
    asyncio.run(scenario())


@pytest.mark.parametrize("change", [
    {"extra": "private-value"}, {"message": 1}, {"message": True}, {"message": None},
    {"message": ""}, {"message": " \t\n"}, {"message": "x" * 4001},
    {"submission_id": "not-a-uuid"}, {"contract_version": "unknown"},
])
def test_strict_rejection_before_acceptance(roots, change):
    app, resources = fixture_app(roots, [])

    async def scenario():
        async with client(app) as http:
            response = await http.post("/v1/runs", content=json.dumps(payload(app, **change)))
            assert response.status_code == 422
            assert "private-value" not in response.text
            assert not resources and not app.state.runs.runs
    asyncio.run(scenario())


def test_not_ready_rejects_without_allocating_slot(tmp_path):
    (tmp_path / "data" / "input").mkdir(parents=True)
    (tmp_path / "data" / "output").mkdir()
    adapter_settings, _ = settings(tmp_path)
    app = create_app(adapter_settings, provider_factory=lambda _: pytest.fail("not ready"))

    async def scenario():
        async with client(app) as http:
            response = await http.post("/v1/runs", json=payload(app))
            assert response.status_code == 503
            assert response.json()["error"]["code"] == "TARGET_NOT_READY"
            assert not app.state.runs.runs
    asyncio.run(scenario())
