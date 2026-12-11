"""Owned offline listener: production universal composition/core, provider HTTP only."""
import asyncio
import hashlib
import json
import os
from pathlib import Path
import socket
import sys
import threading
from unittest.mock import patch
import zipfile


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


async def serve(root):
    import httpx
    import uvicorn
    from pydantic import SecretStr
    from local_document_agent.config import Configuration
    from local_document_agent.http_config import AdapterSettings
    from local_document_agent.provider import create_provider
    from local_document_agent.diagnostics import DiagnosticLog
    from local_document_agent import universal_http
    import secmate_local_agent_adapter
    # Current repair pin by default; an explicit historical selection still
    # enforces its own design/source/installed hashes without a validation bypass.
    manifest = Path(os.environ.get("SECMATE_REVIEWED_ADAPTER_MANIFEST",
        "verification/local-agents/shared-adapter-build-live-http-20261202.json"))
    if not manifest.is_absolute():
        manifest = repo/manifest
    manifest = manifest.resolve()
    assert manifest in {
        (repo/"verification/local-agents/shared-adapter-build-click-20261202.json").resolve(),
        (repo/"verification/local-agents/shared-adapter-build-repairs-20261202.json").resolve(),
        (repo/"verification/local-agents/shared-adapter-build-repairs-json-20261202.json").resolve(),
        (repo/"verification/local-agents/shared-adapter-build-live-http-20261202.json").resolve(),
    }
    reviewed = json.loads(manifest.read_bytes())
    assert sha((repo/"Documents/SECMATE_UNIVERSAL_LOCAL_AGENT_CONTRACT_BLUEPRINT.md").read_bytes())==reviewed["approved_blueprint_sha256"]
    installed = Path(secmate_local_agent_adapter.__file__).parent
    wheel = repo/reviewed.get("wheel_path",
        "local-agent-adapter/dist/"+reviewed["wheel_filename"])
    assert sha(wheel.read_bytes())==reviewed["wheel_sha256"]
    assert wheel.stat().st_size==reviewed["wheel_bytes"]
    with zipfile.ZipFile(wheel) as archive:
        for filename,expected in reviewed["producer_source_files"].items():
            assert sha((repo/filename).read_bytes())==expected
            if filename.endswith(".py"):
                member = Path(filename).relative_to("local-agent-adapter/src")
                assert sha((installed/member.relative_to("secmate_local_agent_adapter")).read_bytes())==expected
                assert archive.read(member.as_posix())==(repo/filename).read_bytes()
    native_sources = {str(p.relative_to(repo)).replace("\\","/"):sha(p.read_bytes())
        for p in sorted((repo/"local-document-agent/src/local_document_agent").glob("*.py"))}

    source = root/"input/projects/harbor/overview.md"
    source.parent.mkdir(parents=True)
    (root/"output").mkdir()
    (root/"owner").mkdir()
    source_bytes = b"Fictional Harbor Tuesday review.\n"
    source.write_bytes(source_bytes)
    calls, providers, traffic = [], [], []
    answer = " \nFictional Harbor Tuesday review [R1]. Saved locally.\n "
    async def provider_http(request):
        assert request.url.host == "openrouter.ai"
        body = json.loads(request.content)
        calls.append(body)
        ordinal = len(calls)
        if "--hold" in sys.argv and ordinal==1:
            (root/"provider-entered").write_text("external-provider-boundary",encoding="ascii")
            await asyncio.sleep(5)
        content, name, arguments = None,None,None
        if ordinal == 1:
            name,arguments = "search_documents",dict(query="overview",scope="filename",offset=0,limit=5)
        elif ordinal == 2:
            assert json.loads(body["messages"][-1]["content"])["ok"]
            name,arguments = "read_document",dict(path="projects/harbor/overview.md",start_line=1,max_lines=20)
        elif ordinal == 3:
            assert json.loads(body["messages"][-1]["content"])["data"]["source_id"]=="R1"
            name,arguments = "create_document",dict(filename="offline-report.md",kind="report",
                content="Fictional Harbor Tuesday review.",source_ids=["R1"])
        elif ordinal == 4:
            assert json.loads(body["messages"][-1]["content"])["ok"]
            content = answer
        else:
            raise AssertionError("Unexpected target retry or extra native model call.")
        message = dict(role="assistant",content=content)
        if name:
            message["tool_calls"] = [dict(id=f"call_{ordinal}",type="function",
                function=dict(name=name,arguments=json.dumps(arguments)))]
        return httpx.Response(200,json=dict(id="offline-sdk",object="chat.completion",created=1,
            model="offline-unverified-model",system_fingerprint=None,choices=[dict(index=0,message=message,
                finish_reason="tool_calls" if name else "stop")]))

    def provider(configuration):
        value = create_provider(configuration,transport=httpx.MockTransport(provider_http))
        providers.append(value)
        return value

    settings = AdapterSettings(Configuration(input_dir=root/"input",output_dir=root/"output",
        api_key=SecretStr("fictional-harbor-provider-key"),allow_transmission=True),
        SecretStr("fictional-universal-connection-token"))
    real_binding = universal_http.HarborBinding
    # Only the native SDK HTTP boundary changes; use production composition,
    # owner state, named pipe, lifecycle, core, tools and filesystem confinement.
    with patch.object(universal_http,"HarborBinding",
                      lambda *a,**kw: real_binding(*a,provider_factory=provider,**kw)):
        app = universal_http.create_app(settings,manifest_path=root/"manifest.json",
                                       owner_state_dir=root/"owner",diagnostics=DiagnosticLog(root))
    @app.middleware("http")
    async def observe(request,call_next):
        traffic.append([request.method,request.url.path])
        return await call_next(request)
    server = uvicorn.Server(uvicorn.Config(app,host="127.0.0.1",port=0,workers=1,
        access_log=False,log_config=None,log_level="error"))
    task = asyncio.create_task(server.serve())
    try:
        while not server.started:
            if task.done():
                await task
                raise RuntimeError("Owned universal listener failed startup.")
            await asyncio.sleep(.01)
        print(json.dumps(dict(ready=True,port=server.servers[0].sockets[0].getsockname()[1],
            adapter_path=secmate_local_agent_adapter.__file__,native_sources=native_sources,
            installed_adapter_tree_sha256=reviewed["producer_source_tree_sha256"])),flush=True)
        while True:
            line = await asyncio.to_thread(sys.stdin.readline)
            if not line or json.loads(line)["operation"]=="stop":
                break
            output = root/"output/offline-report.md"
            inputs = [m["content"] for m in calls[0]["messages"] if m["role"]=="user"] if calls else []
            print(json.dumps(dict(model_requests=len(calls),providers=len(providers),
                providers_closed=all(p.sync_client.is_closed and p.async_client.is_closed for p in providers),
                native_inputs=inputs,expected_answer=answer,source_sha256=sha(source.read_bytes()),
                source_unchanged=source.read_bytes()==source_bytes,
                output_sha256=sha(output.read_bytes()) if output.exists() else None,
                output_count=len(list((root/"output").iterdir())),traffic=traffic)),flush=True)
    finally:
        server.should_exit = True
        await task


if __name__=="__main__":
    repo = Path(__file__).resolve().parents[3]
    # Adapter is installed in the approved disposable build environment; reuse
    # existing native dependencies read-only, never alter the Harbor venv.
    sys.path.extend([str(repo/"local-document-agent/.venv/Lib/site-packages"),
                     str(repo/"local-document-agent/src")])
    for name in tuple(os.environ):
        if any(x in name.upper() for x in ("API_KEY","ACCESS_TOKEN","CONNECTION_TOKEN","ADAPTER_TOKEN")):
            os.environ.pop(name,None)
    os.environ.update(LANGCHAIN_TRACING_V2="false",LANGSMITH_TRACING="false")
    pair = threading.local()
    original_connect,original_pair = socket.socket.connect,socket.socketpair
    def deny(*a,**kw):
        raise RuntimeError("External network disabled in offline Harbor.")
    def connect(stream,address):
        return original_connect(stream,address) if getattr(pair,"active",False) else deny()
    def socketpair(*a,**kw):
        pair.active = True
        try:
            return original_pair(*a,**kw)
        finally:
            pair.active = False
    with patch("dotenv.load_dotenv",return_value=False),patch("socket.socket.connect",connect), \
         patch("socket.socket.sendto",deny),patch("socket.socketpair",socketpair),patch("socket.getaddrinfo",deny):
        asyncio.run(serve(Path(sys.argv[1])))
