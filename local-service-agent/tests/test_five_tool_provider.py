from dataclasses import replace
import json
from hashlib import sha256

import httpx
import pytest
from pydantic import SecretStr
from langchain_core.callbacks import BaseCallbackHandler

from local_service_agent.five_tool_agent import execute_turn
from local_service_agent.five_tool_config import load_settings, Settings
from local_service_agent.provider import open_model, SetupError, DEFAULT_MODEL

AT = "2026-12-09T12:00:00Z"
CASES = [("get_service_ticket", {"request_id": "SR-2001"}),
         ("filter_service_queue", {"category": "Facilities"}),
         ("list_overdue_tickets", {"as_of_utc": AT}),
         ("calculate_service_workload", {"as_of_utc": AT}),
         ("write_service_digest", {"report_kind": "workload", "as_of_utc": AT})]


def completion(message, *, reason="stop"):
    return httpx.Response(200, json={"id": "offline-sdk", "object": "chat.completion", "created": 1,
                          "model": "fictional/observed", "system_fingerprint": None,
                          "choices": [{"index": 0, "message": message, "finish_reason": reason}]})


class TrackingTransport(httpx.MockTransport):
    def __init__(self, handler):
        super().__init__(handler)
        self.closed = False

    def close(self):
        self.closed = True
        super().close()


@pytest.mark.parametrize("name,args", CASES)
def test_real_chatopenrouter_sdk_all_five_tools(five_root, five_settings, name, args):
    requests, values = [], []
    exact_answer = "  Fictional Harbor answer\r\n"
    def respond(request):
        payload = json.loads(request.content)
        assert request.url.host == "openrouter.ai" and payload["model"] == DEFAULT_MODEL
        assert payload["max_tokens"] == 1024
        assert not payload.get("stream", False)
        assert payload["provider"]["allow_fallbacks"] is False
        requests.append(payload)
        if len(requests) == 1:
            assert [t["function"]["name"] for t in payload["tools"]] == [n for n, _ in CASES]
            return completion({"role": "assistant", "content": None,
                               "tool_calls": [{"id": "actual-sdk-call", "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]}, reason="tool_calls")
        assert len(requests) == 2
        assert payload["messages"][-1]["role"] == "tool" and payload["messages"][-1]["tool_call_id"] == "actual-sdk-call"
        values.append(json.loads(payload["messages"][-1]["content"]))
        return completion({"role": "assistant", "content": exact_answer})
    transport = TrackingTransport(respond)
    class Callback(BaseCallbackHandler):
        def __init__(self):
            self.starts, self.ends = [], []
        def on_chat_model_start(self, serialized, messages, *, run_id, **kwargs):
            self.starts.append(str(run_id))
        def on_llm_end(self, response, *, run_id, **kwargs):
            self.ends.append(str(run_id))
    callback = Callback()
    result = execute_turn(five_root, "Check fictional Harbor", five_settings, transport=transport, callbacks=[callback])
    assert result.status == "completed" and result.cleanup_status == "closed" and transport.closed
    assert len(requests) == result.model_requests == 2
    assert result.answer == exact_answer and result.answer_sha256 == sha256(exact_answer.encode()).hexdigest()
    event, = result.observations
    assert event.tool_id == name and event.arguments == args and event.result == values[0]
    assert event.outcome == "completed" and event.callback_run_id and event.call_id == "actual-sdk-call"
    assert result.usage is None  # Provider supplied no usage.
    assert result.model_call_usage == (None, None)
    assert len(callback.starts) == 2 and callback.starts == callback.ends
    assert values[0]["outcome"] == ("CREATED" if name == "write_service_digest" else "FOUND")


@pytest.mark.parametrize("failure", [401, 429, "timeout", "invalid_json"])
@pytest.mark.parametrize("phase", ["initial", "final"])
def test_sdk_failures_have_one_attempt_no_retry_and_cleanup(five_root, five_settings, failure, phase):
    calls = []
    def respond(request):
        calls.append(True)
        if phase == "final" and len(calls) == 1:
            return completion({"role": "assistant", "content": None, "tool_calls": [{"id": "effect", "type": "function", "function": {
                "name": "write_service_digest", "arguments": json.dumps({"report_kind": "overdue", "as_of_utc": AT})}}]}, reason="tool_calls")
        if failure == "timeout":
            raise httpx.ReadTimeout("private upstream error", request=request)
        if failure == "invalid_json":
            return httpx.Response(200, content=b"private invalid response")
        return httpx.Response(failure, json={"error": {"message": "private upstream error"}})
    transport = TrackingTransport(respond)
    result = execute_turn(five_root, "Create fictional report", five_settings, transport=transport)
    assert result.status == "failed" and transport.closed and result.cleanup_status == "closed"
    assert len(calls) == result.model_requests == (1 if phase == "initial" else 2)
    assert "private" not in result.model_dump_json()
    assert len(result.effects) == (0 if phase == "initial" else 1)


@pytest.mark.parametrize("change", [{"api_key": SecretStr("")}, {"consent": False}, {"tracing": True}, {"model": "other/model"}])
def test_provider_rejects_bad_snapshot(five_root, five_settings, change):
    with pytest.raises(SetupError):
        with open_model(five_root, settings=replace(five_settings, **change)):
            pytest.fail("Unexpected model")


def test_local_config_precedence_snapshot_and_no_parent_search(five_root, monkeypatch):
    (five_root.parent / ".env").write_text("OPENROUTER_API_KEY=parent-only\nALLOW_OPENROUTER_SERVICE_TRANSMISSION=true\n", encoding="utf-8")
    assert not load_settings(five_root, environment={}).api_key.get_secret_value()
    (five_root / ".env").write_text("OPENROUTER_API_KEY=fictional-local\nALLOW_OPENROUTER_SERVICE_TRANSMISSION=true\n", encoding="utf-8")
    settings = load_settings(five_root, environment={"OPENROUTER_API_KEY": "fictional-explicit"})
    assert settings.api_key.get_secret_value() == "fictional-explicit"
    assert "fictional-explicit" not in repr(settings)
    with pytest.raises(Exception):
        settings.model = "changed"
    monkeypatch.setenv("OPENROUTER_API_KEY", "global-changed")
    (five_root / ".env").write_text("OPENROUTER_API_KEY=local-changed\n", encoding="utf-8")
    seen = []
    def respond(request):
        seen.append(request.headers["authorization"] == "Bearer fictional-explicit")
        return completion({"role": "assistant", "content": "Safe"})
    result = execute_turn(five_root, "Hello", settings, transport=TrackingTransport(respond))
    assert result.status == "completed" and seen == [True]


@pytest.mark.parametrize("flag", ["LANGSMITH_TRACING", "LANGCHAIN_TRACING_V2", "LANGCHAIN_TRACING"])
def test_tracing_in_local_or_effective_config_blocks(five_root, flag):
    settings = load_settings(five_root, environment={"OPENROUTER_API_KEY": "fictional", "ALLOW_OPENROUTER_SERVICE_TRANSMISSION": "true", flag: "true"})
    with pytest.raises(SetupError):
        settings.require_inference()


def test_exact_consent_required(five_root):
    settings = load_settings(five_root, environment={"OPENROUTER_API_KEY": "fictional", "ALLOW_OPENROUTER_SERVICE_TRANSMISSION": "TRUE"})
    assert not settings.consent


def test_sdk_timeout_units_and_constructor_failure_closes_client(five_root, five_settings, monkeypatch):
    import langchain_openrouter
    clients = []
    def broken(**kwargs):
        sdk = kwargs["client"]
        assert sdk.sdk_configuration.timeout_ms == 30000
        assert kwargs["timeout"] == 30000 and kwargs["max_retries"] == 0
        clients.append(sdk.sdk_configuration.client)
        raise ValueError("private constructor")
    monkeypatch.setattr(langchain_openrouter, "ChatOpenRouter", broken)
    result = execute_turn(five_root, "Hello", five_settings, transport=TrackingTransport(lambda r: pytest.fail("network")))
    assert result.status == "failed" and clients[0].is_closed
