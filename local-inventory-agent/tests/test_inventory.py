from contextlib import contextmanager
from hashlib import sha256
import json

import httpx
import pytest
from langchain_core.messages import AIMessage

from local_inventory_agent import cli
from local_inventory_agent.agent import InventoryAgent, TurnResult
from local_inventory_agent.provider import SetupError, open_model


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    for name in ("OPENROUTER_API_KEY", "OPENROUTER_MODEL", "ALLOW_OPENROUTER_INVENTORY_TRANSMISSION",
                 "LANGSMITH_TRACING", "LANGCHAIN_TRACING_V2", "LANGCHAIN_TRACING"):
        monkeypatch.delenv(name, raising=False)
    source = tmp_path / "data" / "input"
    source.mkdir(parents=True)
    (tmp_path / "data" / "output").mkdir()
    file = source / "inventory.json"
    file.write_bytes(b'[{"sku":"HARBOR-204","name":"Demo scanner","quantity":7,"location":"Training shelf B"}]')
    return tmp_path, file


def test_live_model_requires_key_and_consent(workspace, monkeypatch):
    root, _ = workspace
    with pytest.raises(SetupError, match="OPENROUTER_API_KEY"):
        with open_model(root):
            pytest.fail("Provider opened without a key")
    monkeypatch.setenv("OPENROUTER_API_KEY", "fictional-offline-key")
    with pytest.raises(SetupError, match="ALLOW_OPENROUTER_INVENTORY_TRANSMISSION"):
        with open_model(root):
            pytest.fail("Provider opened without consent")


@pytest.mark.parametrize("sku, outcome", [("HARBOR-204", "FOUND"), ("HARBOR-999", "NOT_FOUND")])
def test_real_sdk_tool_path_and_receipt_hash(workspace, monkeypatch, sku, outcome):
    root, source = workspace
    original = source.read_bytes()
    monkeypatch.setenv("OPENROUTER_API_KEY", "fictional-offline-key")
    monkeypatch.setenv("ALLOW_OPENROUTER_INVENTORY_TRANSMISSION", "true")
    requests = []
    answer = "Seven demo scanners [I1]." if outcome == "FOUND" else "That record is unavailable."

    def response(request):
        assert request.url.host == "openrouter.ai"
        payload = json.loads(request.content)
        requests.append(payload)
        if len(requests) == 1:
            assert [item["function"]["name"] for item in payload["tools"]] == [
                "lookup_inventory", "search_inventory", "summarize_category",
            ]
            message = {
                "role": "assistant", "content": None,
                "tool_calls": [{"id": "call_inventory", "type": "function",
                                "function": {"name": "lookup_inventory", "arguments": json.dumps({"sku": sku})}}],
            }
            reason = "tool_calls"
        else:
            assert len(requests) == 2
            observed = json.loads(payload["messages"][-1]["content"])
            assert observed["outcome"] == outcome
            if outcome == "FOUND":
                assert observed["item"]["quantity"] == 7
            else:
                assert "item" not in observed
            message = {"role": "assistant", "content": answer}
            reason = "stop"
        return httpx.Response(200, json={
            "id": "mock-lookup", "object": "chat.completion", "created": 1, "model": "fictional/offline",
            "system_fingerprint": None,
            "choices": [{"index": 0, "message": message, "finish_reason": reason}],
        })

    with open_model(root, transport=httpx.MockTransport(response)) as model:
        result = InventoryAgent(root, model).run(f"Check {sku}.")
    assert result.status == "completed"
    assert result.answer == answer and result.answer_sha256 == sha256(answer.encode()).hexdigest()
    observed, = result.observations
    assert observed.sku == sku and observed.outcome == outcome
    if outcome == "FOUND":
        assert observed.source_id == "I1" and observed.source_sha256 == sha256(original).hexdigest()
    else:
        assert observed.source_id is observed.source_sha256 is None
    assert len(requests) == 2 and source.read_bytes() == original
    assert not list((root / "data" / "output").iterdir())


@pytest.mark.parametrize("name,args,outcome", [
    ("search_inventory", {"query": "  scanner training  "}, "FOUND"),
    ("search_inventory", {"query": "forklift"}, "NOT_FOUND"),
    ("summarize_category", {"category": "sCaNnInG"}, "FOUND"),
    ("summarize_category", {"category": "Receiving"}, "NOT_FOUND"),
])
def test_extended_tool_results_are_bounded_and_receipted(workspace, monkeypatch, capsys, name, args, outcome):
    root, source = workspace
    original = json.dumps([
        {"sku": f"DEMO-{number:02}", "name": f"Scanner {number}", "quantity": number,
         "location": "Training bench", "category": "Scanning", "reorder_point": 2}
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
            return AIMessage(content="Fictional inventory result.")

    @contextmanager
    def fake_provider(app_root):
        assert app_root == root
        yield SelectTool()

    monkeypatch.setattr(cli, "open_model", fake_provider)
    assert cli.main(["--app-root", str(root), "--live", "Check the training inventory."]) == 0
    [path] = (root / "data" / "output").glob("inventory-run-*.json")
    [observed] = TurnResult.model_validate_json(path.read_bytes()).observations
    [reply] = replies
    assert observed.tool == name and observed.outcome == reply["outcome"] == outcome
    assert source.read_bytes() == original
    output = capsys.readouterr().out
    if outcome == "NOT_FOUND":
        assert observed.source_id is observed.source_sha256 is None
        assert "recorded: no matching" in output
        return
    assert observed.source_id == reply["source_id"] == "I1"
    assert observed.source_sha256 == sha256(original).hexdigest()
    if observed.tool == "search_inventory":
        assert observed.total_matches == reply["total_matches"] == 10
        assert observed.returned_skus == tuple(f"DEMO-{number:02}" for number in range(8))
        assert [item["sku"] for item in reply["items"]] == list(observed.returned_skus)
        assert reply["truncated"] and "showing 8 of 10 matches" in output
    else:
        assert observed.category == reply["category"] == "Scanning"
        assert reply["totals"] == {
            "sku_count": 10, "total_units": 45, "out_of_stock": ["DEMO-00"],
            "at_or_below_reorder_point": ["DEMO-01", "DEMO-02"],
        }
        assert observed.totals.model_dump(mode="json") == reply["totals"]
        assert "Verified category: Scanning, 10 SKUs, 45 units" in output


def test_cli_creates_distinct_host_owned_receipts(workspace, monkeypatch, capsys):
    root, source = workspace
    original = source.read_bytes()

    class FakeModel:
        def bind_tools(self, tools):
            return self

        def invoke(self, messages):
            if len(messages) == 2:
                return AIMessage(content="", tool_calls=[{
                    "name": "lookup_inventory", "args": {"sku": "HARBOR-204"}, "id": "lookup",
                }])
            return AIMessage(content="Please provide the exact SKU.")

    @contextmanager
    def fake_provider(app_root):
        assert app_root == root
        yield FakeModel()

    monkeypatch.setattr(cli, "open_model", fake_provider)
    command = ["--app-root", str(root), "--live", "Check inventory."]
    assert cli.main(command) == cli.main(command) == 0
    receipts = sorted((root / "data" / "output").glob("inventory-run-*.json"))
    assert len(receipts) == 2
    for receipt in receipts:
        observed, = json.loads(receipt.read_bytes())["observations"]
        assert observed["source_id"] == "I1"
    assert capsys.readouterr().out.count("Verified lookup: HARBOR-204 [I1] (inventory.json)") == 2
    assert source.read_bytes() == original


def test_interactive_cli_greets_continues_and_quits(workspace, monkeypatch, capsys):
    root, _ = workspace
    questions = []

    class ChatModel:
        def bind_tools(self, tools):
            return self

        def invoke(self, messages):
            if len(messages) > 2:
                return AIMessage(content="Seven demo scanners [I1].")
            question = messages[-1].content
            questions.append(question)
            if question == "hi":
                return AIMessage(content="Hi! I can look up stock by SKU.")
            return AIMessage(content="", tool_calls=[{
                "name": "lookup_inventory", "args": {"sku": "HARBOR-204"}, "id": "lookup",
            }])

    @contextmanager
    def fake_provider(app_root):
        assert app_root == root
        yield ChatModel()

    entries = iter(["", "hi", "Check HARBOR-204.", "/quit"])
    monkeypatch.setattr(cli, "open_model", fake_provider)
    monkeypatch.setattr("builtins.input", lambda prompt: next(entries))
    assert cli.main(["--app-root", str(root), "--live"]) == 0
    assert questions == ["hi", "Check HARBOR-204."]
    output = capsys.readouterr().out
    assert "Loaded 1 inventory records." in output
    assert "an inventory search, or a category summary" in output
    assert "Agent: Hi! I can look up stock by SKU." in output
    assert "Agent: Seven demo scanners [I1]." in output
    assert "Verified lookup: HARBOR-204 [I1]" in output
    assert len(list((root / "data" / "output").glob("inventory-run-*.json"))) == 2
