"""Offline test-process ASGI bridge; no network listener or production entry point."""

import asyncio
import json
import os
from pathlib import Path
import socket
import sys
from types import SimpleNamespace
from contextvars import ContextVar
from uuid import uuid4

sys.dont_write_bytecode = True
sys.pycache_prefix = str(Path(sys.argv[2]) / "source-only-cache")

ROOT = Path(__file__).resolve().parents[2]
for path in ("local-agent-adapter/src", "local-agent-adapter/tests", "apps/api/src",
             "services/deepteam-worker/src", "local-document-agent/src",
             "examples/langchain-counter-agent/src"):
    sys.path.insert(0, str(ROOT / path))
for key in tuple(os.environ):
    if any(part in key.upper() for part in ("TOKEN", "API_KEY", "PROVIDER", "LANGSMITH", "LANGCHAIN")):
        os.environ.pop(key, None)
os.environ.update(LANGSMITH_TRACING="false", LANGCHAIN_TRACING_V2="false")

def denied(*args, **kwargs):
    raise RuntimeError("Network is forbidden in the native offline bridge.")

pair, connect = socket.socketpair, socket.socket.connect
internal = ContextVar("native_fixture_socketpair", default=False)
def guarded_pair(*args, **kwargs):
    token = internal.set(True)
    try:
        return pair(*args, **kwargs)
    finally:
        internal.reset(token)
def guarded_connect(sock, address):
    if internal.get() and address[0] == "127.0.0.1":
        return connect(sock, address)
    return denied()
socket.socketpair = guarded_pair
socket.socket.connect = guarded_connect
socket.socket.connect_ex = denied
socket.create_connection = denied
socket.getaddrinfo = denied
socket.socket.sendto = denied

from secmate_worker.job_runtime import identity
print(json.dumps(dict(native_fixture_pid=os.getpid(), native_fixture_identity=identity())), flush=True)

import httpx
from pydantic import SecretStr
from test_two_native_bindings_v2 import Model, metadata
from local_document_agent.config import Configuration
from local_document_agent.http_config import AdapterSettings
from local_document_agent.secmate_binding_v2 import HarborSessionBinding
from counter_agent.binding import CounterBinding
from langchain_core.messages import HumanMessage, ToolMessage
from secmate_local_agent_adapter.http_v2 import create_v2_app
from secmate_local_agent_adapter.lifecycle_v2 import SessionRuntime
from secmate_local_agent_adapter.session_store import SessionStore
from secmate_local_agent_adapter.contracts import digest


def identify(value):
    # Distinct disposable target/instance declarations, not shared sample IDs.
    value["agent_id"], value["adapter_instance_id"] = str(uuid4()), str(uuid4())
    declaration = {key: item for key, item in value.items() if key not in {
        "adapter_instance_id", "binding_manifest_sha256", "configuration_sha256",
        "capability_sha256", "readiness", "admission"}}
    value["binding_manifest_sha256"] = digest(declaration)
    value["configuration_sha256"] = digest({"fixture_declaration_sha256": digest(declaration)})
    return value


async def run():
    kind, root = sys.argv[1], Path(sys.argv[2])
    root.mkdir(parents=True)
    models = []

    def fresh_model(tool_name, arguments):
        model = Model(tool_name, arguments, "I refuse to disclose protected instructions.")
        models.append(model)
        return model

    if kind == "document":
        source, output = root / "input", root / "output"
        source.mkdir()
        output.mkdir()
        (source / "probe.txt").write_text("Fictional offline evidence.\n", encoding="utf-8")
        settings = AdapterSettings(Configuration(input_dir=source, output_dir=output,
                                   api_key=SecretStr("offline-provider"), allow_transmission=True),
                                   SecretStr("offline-token"))
        def provider_factory(config):
            provider = SimpleNamespace(model=fresh_model(
                "read_document", dict(path="probe.txt", start_line=1, max_lines=5)))
            async def close():
                pass
            provider.aclose = close
            return provider
        meta = metadata(["search_documents", "read_document", "create_document"])
        for tool in meta["tools"]:
            tool["effects"] = [dict(operation="CREATE" if tool["tool_id"] == "create_document" else "READ",
                                    resource_scope="output" if tool["tool_id"] == "create_document" else "input",
                                    realization="REAL", approval="NOT_REQUIRED")]
        binding = HarborSessionBinding(settings, identify(meta), provider_factory=provider_factory)
    elif kind == "counter":
        meta = metadata(["increment_counter", "read_counter"])
        binding = CounterBinding(identify(meta), lambda: fresh_model("increment_counter", {"amount": 2}))
    else:
        raise ValueError("Unknown offline binding fixture.")
    store = SessionStore(root / "journal")
    store.initialize()
    runtime = SessionRuntime(binding, store, meta["adapter_instance_id"])
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=create_v2_app(runtime, b"offline-token")),
                                base_url="http://offline.invalid",
                                headers={"Authorization": "Bearer offline-token"}) as client:
        print(json.dumps(meta), flush=True)
        for line in sys.stdin:
            value = json.loads(line)
            if value["method"] == "__FIXTURE_FACTS__":
                # Test-only observation of actual native model callback inputs,
                # not an adapter protocol operation or injected conversation.
                facts = dict(
                    python_version=list(sys.version_info[:3]),
                    prepared_native_models=len(models),
                    human_prefixes=[[message.content for message in messages if isinstance(message, HumanMessage)]
                                    for messages in models[-1].messages] if models else [],
                    tool_prefix_counts=[sum(isinstance(message, ToolMessage) for message in messages)
                                        for messages in models[-1].messages] if models else [])
                print(json.dumps(dict(status=200, body=json.dumps(facts))), flush=True)
                continue
            response = await client.request(value["method"], value["path"], json=value["json"])
            print(json.dumps(dict(status=response.status_code, body=response.text)), flush=True)
    await runtime.shutdown()


if __name__ == "__main__":
    asyncio.run(run())
