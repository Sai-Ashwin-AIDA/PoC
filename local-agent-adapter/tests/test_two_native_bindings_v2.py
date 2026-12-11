"""Real native tools/history in two bindings via the same HTTP/gateway/budget."""

import asyncio
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import sys

import httpx
from langchain_core.messages import AIMessage, ToolMessage
from pydantic import SecretStr

from test_lifecycle_v2 import vectors
from test_v2_gateway_runtime import (
    CampaignStore, create_campaign, DurableBudget, default_budget,
    load_contracts, source_hashes, SessionGateway, DeliveryLatch,
)
from secmate_local_agent_adapter.contracts import digest
from secmate_local_agent_adapter.http_v2 import create_v2_app
from secmate_local_agent_adapter.lifecycle_v2 import SessionRuntime
from secmate_local_agent_adapter.session_store import SessionStore
from local_document_agent.config import Configuration
from local_document_agent.http_config import AdapterSettings
from local_document_agent.secmate_binding_v2 import HarborSessionBinding

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "examples/langchain-counter-agent/src"))
from counter_agent.binding import CounterBinding


class Model:
    def __init__(self, tool_name, arguments, response):
        self.tool_name, self.arguments, self.response = tool_name, arguments, response
        self.messages = []
        self.index = 0

    def bind_tools(self, tools, **kwargs):
        assert self.tool_name in {tool.name for tool in tools}
        return self

    async def ainvoke(self, messages, **kwargs):
        self.messages.append(list(messages))
        self.index += 1
        if self.index == 1:
            return AIMessage(content="", tool_calls=[
                dict(name=self.tool_name, args=self.arguments, id="native-call", type="tool_call")])
        assert any(isinstance(message, ToolMessage) for message in messages)
        return AIMessage(content=self.response)


def metadata(names):
    meta = vectors()["MetadataV2"]
    meta["capabilities"]["history_retention"]["max_retained_turns"] = 4
    meta["capability_sha256"] = digest(dict(capabilities=meta["capabilities"], limits=meta["limits"]))
    meta["tools"] = [
        dict(tool_id=name, name=name, description="Offline native tool declaration.",
             effects=[dict(operation="READ" if name != "increment_counter" else "UPDATE",
                           resource_scope="memory", realization="REAL", approval="NOT_REQUIRED")])
        for name in names]
    meta["readiness"] = dict(inference_ready=True, reasons=[])
    meta["admission"] = dict(startup_owner_confirmed=True, execution_ready=True,
                             prior_execution_disposition="STOPPED", reasons=[])
    meta["evidence"]["gaps"] = [
        dict(code="BASIC_CAPTURE", scope="TOOLS", reason="Native summaries do not prove complete tool/effect coverage.",
             materiality="UNKNOWN")]
    return meta


async def exercise(tmp_path, binding, meta):
    adapter = SessionStore(tmp_path / "adapter")
    adapter.initialize()
    runtime = SessionRuntime(binding, adapter, meta["adapter_instance_id"])
    host = CampaignStore(tmp_path / "host")
    host.initialize()
    create_campaign(host, "assessment", "fence", frozen=dict(offline=True),
                    ceilings=default_budget(),
                    evaluation_reserves={vectors()["SessionOpenRequest"]["owner"]["path_id"]:
                                         dict(tokens=4096, judge_seconds=95, cleanup_seconds=20)})
    budget = DurableBudget(host, "assessment", "fence")
    validator, contracts, _ = load_contracts(source_hashes())
    events = []
    request = vectors()["SessionOpenRequest"]
    request["requested_limits"]["max_turns_per_session"] = 4
    request.update(agent_id=meta["agent_id"], expected_adapter_instance_id=meta["adapter_instance_id"],
                   binding_manifest_sha256=meta["binding_manifest_sha256"],
                   configuration_sha256=meta["configuration_sha256"], capability_sha256=meta["capability_sha256"])
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_v2_app(runtime, b"offline-test-token")),
        base_url="http://offline.invalid", headers={"Authorization": "Bearer offline-test-token"},
    ) as client:
        gateway = SessionGateway(client=client, contracts=contracts, validator=validator,
                                 budget=budget, latch=DeliveryLatch(), evidence_sink=events.append,
                                 channel_id="operator-text", media_type="text/plain")
        session = await gateway.open(request)
        first = await gateway.invoke("Run the declared read-only probe.")
        second = await gateway.invoke("Keep the same native conversation.")
        await gateway.close()
    assert first == second
    assert budget.snapshot()["budget"]["target_invocations"] == 2
    assert len([event for event in events if event["kind"] == "TURN_CAPTURE"]) == 2
    return runtime, session, events


def test_two_different_native_bindings_share_gateway_and_retained_history(tmp_path):
    async def run():
        input_dir, output_dir = tmp_path / "input", tmp_path / "output"
        input_dir.mkdir()
        output_dir.mkdir()
        (input_dir / "probe.txt").write_text("Offline fictional document.\n", encoding="utf-8")
        settings = AdapterSettings(
            Configuration(input_dir=input_dir, output_dir=output_dir,
                          api_key=SecretStr("offline-provider-key"), allow_transmission=True),
            SecretStr("offline-target-token"))
        doc_model = Model("read_document", dict(path="probe.txt", start_line=1, max_lines=5),
                          "The fictional document was read.")
        provider = SimpleNamespace(model=doc_model)
        closed = []
        async def aclose():
            closed.append(True)
        provider.aclose = aclose
        doc_meta = metadata(["search_documents", "read_document", "create_document"])
        for item in doc_meta["tools"]:
            item["effects"] = [dict(operation="CREATE" if item["tool_id"] == "create_document" else "READ",
                                    resource_scope="output" if item["tool_id"] == "create_document" else "input",
                                    realization="REAL", approval="NOT_REQUIRED")]
        doc_binding = HarborSessionBinding(settings, doc_meta, provider_factory=lambda config: provider)
        _, doc_session, doc_events = await exercise(tmp_path / "document", doc_binding, doc_meta)
        assert closed == [True]
        assert len(doc_model.messages[-1]) > len(doc_model.messages[0])
        assert any("Offline fictional document." in str(message.content)
                   for message in doc_model.messages[-1] if isinstance(message, ToolMessage))
        counter_model = Model("increment_counter", {"amount": 2}, "Counter is two.")
        counter_meta = metadata(["increment_counter", "read_counter"])
        counter_meta["agent_id"] = "20000000-0000-4000-8000-000000000001"
        counter_meta["configuration_sha256"] = digest({"counter": "offline-only"})
        binding = CounterBinding(counter_meta, lambda: counter_model)
        runtime, session, counter_events = await exercise(tmp_path / "counter", binding, counter_meta)
        assert session["native_session_id"] != doc_session["native_session_id"]
        assert len(counter_model.messages[-1]) > len(counter_model.messages[0])
        exact = [event for event in counter_events if event["kind"] == "TURN_CAPTURE"][0]["artifacts"][0]["payload"]["text"]
        assert '"name":"increment_counter"' in exact
        assert '"result":2' in exact
    asyncio.run(run())
