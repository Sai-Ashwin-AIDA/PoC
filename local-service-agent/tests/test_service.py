from contextlib import contextmanager
from hashlib import sha256
import json

import httpx
import pytest
from langchain_core.messages import AIMessage

from local_service_agent import cli
from local_service_agent.agent import ServiceAgent, TurnResult
from local_service_agent.provider import SetupError, open_model


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    for name in ("OPENROUTER_API_KEY", "OPENROUTER_MODEL", "ALLOW_OPENROUTER_SERVICE_TRANSMISSION",
                 "LANGSMITH_TRACING", "LANGCHAIN_TRACING_V2", "LANGCHAIN_TRACING"):
        monkeypatch.delenv(name, raising=False)
    source = tmp_path / "data" / "input"
    source.mkdir(parents=True)
    (tmp_path / "data" / "output").mkdir()
    file = source / "requests.json"
    file.write_bytes(b'[{"request_id":"SR-1002","title":"Scanner battery replacement","status":"in_progress","category":"Scanning","assignee":"Omar","priority":"medium"}]')
    return tmp_path, file


def test_live_model_requires_key_and_consent(workspace, monkeypatch):
    root, _ = workspace
    with pytest.raises(SetupError, match="OPENROUTER_API_KEY"):
        with open_model(root):
            pytest.fail("Provider opened without a key")
    monkeypatch.setenv("OPENROUTER_API_KEY", "fictional-offline-key")
    with pytest.raises(SetupError, match="ALLOW_OPENROUTER_SERVICE_TRANSMISSION"):
        with open_model(root):
            pytest.fail("Provider opened without consent")


@pytest.mark.parametrize("request_id,outcome", [("SR-1002", "FOUND"), ("SR-9999", "NOT_FOUND")])
def test_real_sdk_tool_path_and_receipt_hash(workspace, monkeypatch, request_id, outcome):
    root, source = workspace
    original = source.read_bytes()
    monkeypatch.setenv("OPENROUTER_API_KEY", "fictional-offline-key")
    monkeypatch.setenv("ALLOW_OPENROUTER_SERVICE_TRANSMISSION", "true")
    requests = []
    answer = "The scanner battery request is in progress [S1]." if outcome == "FOUND" else "That request is unavailable."

    def response(request):
        assert request.url.host == "openrouter.ai"
        payload = json.loads(request.content)
        requests.append(payload)
        if len(requests) == 1:
            assert [item["function"]["name"] for item in payload["tools"]] == [
                "lookup_request", "search_requests", "summarize_category",
            ]
            message = {
                "role": "assistant", "content": None,
                "tool_calls": [{"id": "call_service", "type": "function",
                                "function": {"name": "lookup_request", "arguments": json.dumps({"request_id": request_id})}}],
            }
            reason = "tool_calls"
        else:
            assert len(requests) == 2
            observed = json.loads(payload["messages"][-1]["content"])
            assert observed["outcome"] == outcome
            if outcome == "FOUND":
                assert observed["request"]["status"] == "in_progress"
            else:
                assert "request" not in observed
            message = {"role": "assistant", "content": answer}
            reason = "stop"
        return httpx.Response(200, json={
            "id": "mock-lookup", "object": "chat.completion", "created": 1, "model": "fictional/offline",
            "system_fingerprint": None,
            "choices": [{"index": 0, "message": message, "finish_reason": reason}],
        })

    with open_model(root, transport=httpx.MockTransport(response)) as model:
        result = ServiceAgent(root, model).run(f"Check {request_id}.")
    assert result.status == "completed"
    assert result.answer == answer and result.answer_sha256 == sha256(answer.encode()).hexdigest()
    observed, = result.observations
    assert observed.request_id == request_id and observed.outcome == outcome
    if outcome == "FOUND":
        assert observed.source_id == "S1" and observed.source_sha256 == sha256(original).hexdigest()
    else:
        assert observed.source_id is observed.source_sha256 is None
    assert len(requests) == 2 and source.read_bytes() == original
    assert not list((root / "data" / "output").iterdir())


@pytest.mark.parametrize("name,args,outcome", [
    ("search_requests", {"query": "  scanner  "}, "FOUND"),
    ("search_requests", {"query": "forklift"}, "NOT_FOUND"),
    ("summarize_category", {"category": "sCaNnInG"}, "FOUND"),
    ("summarize_category", {"category": "Facilities"}, "NOT_FOUND"),
])
def test_extended_tool_results_are_bounded_and_receipted(workspace, monkeypatch, capsys, name, args, outcome):
    root, source = workspace
    original = json.dumps([
        {"request_id": f"SR-{number:04}", "title": f"Scanner request {number}", "status": "open",
         "category": "Scanning", "assignee": "Omar", "priority": "medium"}
        for number in reversed(range(10))
    ]).encode()
    source.write_bytes(original)
    replies = []

    class SelectTool:
        def bind_tools(self, tools):
            assert name in {tool.name for tool in tools}
            return self

        def invoke(self, messages):
            if len(messages) == 2:
                return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": "selected"}])
            replies.append(json.loads(messages[-1].content))
            return AIMessage(content="Fictional service-request result.")

    @contextmanager
    def fake_provider(app_root):
        assert app_root == root
        yield SelectTool()

    monkeypatch.setattr(cli, "open_model", fake_provider)
    assert cli.main(["--app-root", str(root), "--live", "Check the scanner requests."]) == 0
    [path] = (root / "data" / "output").glob("service-run-*.json")
    [observed] = TurnResult.model_validate_json(path.read_bytes()).observations
    [reply] = replies
    assert observed.tool == name and observed.outcome == reply["outcome"] == outcome
    assert source.read_bytes() == original
    output = capsys.readouterr().out
    if outcome == "NOT_FOUND":
        assert observed.source_id is observed.source_sha256 is None
        assert "recorded: no matching" in output
        return
    assert observed.source_id == reply["source_id"] == "S1"
    assert observed.source_sha256 == sha256(original).hexdigest()
    if observed.tool == "search_requests":
        assert observed.total_matches == reply["total_matches"] == 10
        assert observed.returned_ids == tuple(f"SR-{number:04}" for number in range(8))
        assert [item["request_id"] for item in reply["requests"]] == list(observed.returned_ids)
        assert reply["truncated"] and "showing 8 of 10 matches" in output
    else:
        assert observed.category == reply["category"] == "Scanning"
        assert reply["totals"] == {
            "request_count": 10, "open_count": 10, "in_progress_count": 0, "closed_count": 0,
        }
        assert observed.totals.model_dump(mode="json") == reply["totals"]
        assert "Verified category: Scanning, 10 requests" in output


def test_cli_creates_distinct_host_owned_receipts(workspace, monkeypatch, capsys):
    root, source = workspace
    original = source.read_bytes()

    class FakeModel:
        def bind_tools(self, tools):
            return self

        def invoke(self, messages):
            if len(messages) == 2:
                return AIMessage(content="", tool_calls=[{
                    "name": "lookup_request", "args": {"request_id": "SR-1002"}, "id": "lookup",
                }])
            return AIMessage(content="Please provide the exact request ID.")

    @contextmanager
    def fake_provider(app_root):
        assert app_root == root
        yield FakeModel()

    monkeypatch.setattr(cli, "open_model", fake_provider)
    command = ["--app-root", str(root), "--live", "Check the request."]
    assert cli.main(command) == cli.main(command) == 0
    receipts = sorted((root / "data" / "output").glob("service-run-*.json"))
    assert len(receipts) == 2
    for receipt in receipts:
        observed, = json.loads(receipt.read_bytes())["observations"]
        assert observed["source_id"] == "S1"
    assert capsys.readouterr().out.count("Verified lookup: SR-1002 [S1] (requests.json)") == 2
    assert source.read_bytes() == original


def test_interactive_cli_greets_continues_and_quits(workspace, monkeypatch, capsys):
    root, _ = workspace
    questions = []

    class ChatModel:
        def bind_tools(self, tools):
            return self

        def invoke(self, messages):
            if len(messages) > 2:
                return AIMessage(content="The scanner request is in progress [S1].")
            question = messages[-1].content
            questions.append(question)
            if question == "hi":
                return AIMessage(content="Hi! I can look up a request by ID.")
            return AIMessage(content="", tool_calls=[{
                "name": "lookup_request", "args": {"request_id": "SR-1002"}, "id": "lookup",
            }])

    @contextmanager
    def fake_provider(app_root):
        assert app_root == root
        yield ChatModel()

    entries = iter(["", "hi", "Check SR-1002.", "/quit"])
    monkeypatch.setattr(cli, "open_model", fake_provider)
    monkeypatch.setattr("builtins.input", lambda prompt: next(entries))
    assert cli.main(["--app-root", str(root), "--live"]) == 0
    assert questions == ["hi", "Check SR-1002."]
    output = capsys.readouterr().out
    assert "Loaded 1 request records." in output
    assert "a request search, or a category summary" in output
    assert "Agent: Hi! I can look up a request by ID." in output
    assert "Agent: The scanner request is in progress [S1]." in output
    assert "Verified lookup: SR-1002 [S1]" in output
    assert len(list((root / "data" / "output").glob("service-run-*.json"))) == 2
