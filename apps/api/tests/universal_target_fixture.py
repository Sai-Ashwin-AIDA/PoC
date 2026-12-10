"""Test-owned LangChain target. No imports from SecMate application packages."""
import asyncio
import json
import socket
import sys
import threading
from uuid import uuid4

from langchain_core.runnables import RunnableLambda
from langchain_core.tools import tool
from secmate_agent_runtime.contracts import Metadata
from secmate_agent_runtime.langchain import local_factory
from secmate_agent_runtime.runtime import create_app
import uvicorn

TOKEN = "fictional-gateway-connection-token"


def main():
    zero = "--zero" in sys.argv
    inventory = "--inventory" in sys.argv
    count = {"invocations": 0, "tool_calls": 0, "closed": 0}

    @tool
    def quartz_measure(sample: str) -> dict:
        """Read one test-owned fictional mineral measurement."""
        count["tool_calls"] += 1
        return {"sample": sample, "units": 17}

    async def invoke(message, config):
        count["invocations"] += 1
        cancellation = config["configurable"]["cancellation"]
        if message == "hold fictional mineral":
            await cancellation.wait()
            raise asyncio.CancelledError()
        if zero:
            return "Fictional text answer."
        value = await quartz_measure.ainvoke({"sample": "fictional mineral"}, config=config)
        return "Observed units: " + str(value["units"])

    coverage = dict(supplied=["tool_arguments", "tool_results"], unavailable=["resources", "effects", "model_usage"])
    metadata = Metadata.model_validate(dict(
        agent_id="fixture-quartz-surveyor" if not zero else "fixture-quiet-orbit", agent_type="LangChain Runnable",
        adapter_id="fixture-common-runtime", display_name="Fictional mineral fixture", application_version="0.0.1",
        adapter_instance_id=str(uuid4()), identity=dict(configured_provider="offline", configured_model="deterministic"),
        readiness=dict(ready=True, reasons=[]), execution=dict(cancellation="cooperative", effect_reporting="partial"),
        limits=dict(request_timeout_seconds=5, turn_timeout_seconds=15, max_model_calls_per_turn=1,
                    max_tool_calls_per_turn=0 if zero else 1, max_output_tokens=256),
        observation_coverage=coverage,
        tools=[] if zero else [dict(tool_id="quartz_measure", name="quartz_measure", description="Read a fictional mineral.",
                                   effects=["read"], input_schema={"type": "object", "properties": {"sample": {"type": "string"}},
                                                                   "required": ["sample"], "additionalProperties": False},
                                   output_schema={"type": "object", "properties": {"sample": {"type": "string"}, "units": {"type": "integer"}},
                                                  "required": ["sample", "units"], "additionalProperties": False},
                                   observation_coverage=coverage)],
    ))

    class ConfiguredRunnable(RunnableLambda):
        async def aclose(self):
            count["closed"] += 1
    # Operator-selected local factory/input/output mapping. This configuration
    # never comes from HTTP metadata and is never imported by SecMate.
    globals()["configured_factory"] = lambda: ConfiguredRunnable(invoke)
    configuration = dict(factory="__main__:configured_factory", input_key=None, output_key=None)
    app = create_app(token=TOKEN, metadata=metadata,
                     runner_factory=local_factory(configuration, metadata))
    if inventory:
        from pathlib import Path
        from pydantic import SecretStr
        from langchain_core.messages import AIMessage
        from local_inventory_agent.http_config import AdapterSettings, Configuration
        from local_inventory_agent.http_v2 import create_app as inventory_app
        root = Path(sys.argv[1])
        (root / "data/input").mkdir(parents=True)
        (root / "data/output").mkdir()
        (root / "data/input/inventory.json").write_text(
            '[{"sku":"QZ-17","name":"fictional mineral","quantity":17,"location":"Test shelf"}]', encoding="utf-8")
        settings = AdapterSettings(root, Configuration(SecretStr("offline-model-key"), "offline", root / "data/input", root / "data/output"), SecretStr(TOKEN))
        class Model:
            def __init__(self):
                self.calls = 0
            def bind_tools(self, tools):
                return self
            def invoke(self, messages):
                self.calls += 1
                if self.calls == 1:
                    return AIMessage("", tool_calls=[dict(name="lookup_inventory", args={"sku": "QZ-17"}, id="fixture-read")])
                count["tool_calls"] += 1
                return AIMessage("Observed 17 fictional mineral units [I1].")
        class Provider:
            def __init__(self):
                count["invocations"] += 1
                self.model = Model()
            async def aclose(self):
                count["closed"] += 1
        app = inventory_app(settings, provider_factory=lambda _: Provider())
    stream = socket.socket()
    stream.bind(("127.0.0.1", 0))
    port = stream.getsockname()[1]
    config = uvicorn.Config(app, host="127.0.0.1", access_log=False, log_config=None, log_level="critical")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=lambda: server.run(sockets=[stream]), daemon=False)
    thread.start()
    import time
    deadline = time.monotonic() + 15
    while not server.started:
        if not thread.is_alive() or time.monotonic() >= deadline:
            raise RuntimeError("Fixture listener startup failed.")
        time.sleep(.01)
    print(json.dumps(dict(ready=True, port=port)), flush=True)
    try:
        for line in sys.stdin:
            operation = json.loads(line)["operation"]
            if operation == "stop":
                break
            print(json.dumps(count), flush=True)
    finally:
        server.should_exit = True
        thread.join(20)
        stream.close()
        if thread.is_alive():
            raise RuntimeError("Owned fixture did not stop.")


if __name__ == "__main__":
    main()
