"""Test-only bridge executed by target Python; real ASGI/core/tools, mocked SDK.

No production imports this file. All filesystem roots are a test-owned temporary
directory supplied by the parent test. Optional --listen is an owned ephemeral
loopback listener; no live model exists in either mode.
"""
import asyncio
import base64
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import socket
import sys
import threading
from unittest.mock import patch


TOKEN = "fictional-gateway-connection-token"
STAGE = "INITIALIZATION"


def main():
    for name in tuple(os.environ):
        if any(marker in name.upper() for marker in ("API_KEY", "ADAPTER_TOKEN", "ACCESS_TOKEN", "CONNECTION_TOKEN")):
            os.environ.pop(name, None)
    os.environ.update({"LANGCHAIN_TRACING_V2": "false", "LANGSMITH_TRACING": "false"})
    pair = threading.local()
    original_connect, original_pair = socket.socket.connect, socket.socketpair

    def deny(*args, **kwargs):
        raise RuntimeError("Network disabled in owned target ASGI fixture.")

    def connect(stream, address):
        if getattr(pair, "active", False):
            return original_connect(stream, address)
        return deny()

    def socketpair(*args, **kwargs):
        pair.active = True
        try:
            return original_pair(*args, **kwargs)
        finally:
            pair.active = False

    with (
        patch("dotenv.load_dotenv", return_value=False),
        patch("socket.socket.connect", connect),
        patch("socket.socket.sendto", deny),
        patch("socket.socketpair", socketpair),
        patch("socket.getaddrinfo", deny),
    ):
        asyncio.run(listener(Path(sys.argv[1])) if "--listen" in sys.argv[2:] else scenario(Path(sys.argv[1])))


def fixture_app(root, *, harbor=False, hold_after_create=False):
    global STAGE
    STAGE = "HTTPX_IMPORT"
    import httpx
    STAGE = "PYDANTIC_IMPORT"
    from pydantic import SecretStr
    STAGE = "CONFIG_IMPORT"
    from local_document_agent.config import Configuration
    STAGE = "ADAPTER_IMPORT"
    from local_document_agent.http_adapter import create_app
    STAGE = "HTTP_CONFIG_IMPORT"
    from local_document_agent.http_config import AdapterSettings
    STAGE = "PROVIDER_IMPORT"
    from local_document_agent.provider import create_provider

    STAGE = "ROOTS"
    input_root, output_root = root / "input", root / "output"
    source_path = input_root / "projects/harbor/overview.md"
    if harbor:
        workspace = Path(__file__).resolve().parents[3] / "local-document-agent/examples/mock-workspace"
        shutil.copytree(workspace, input_root)
    else:
        source_path.parent.mkdir(parents=True)
        source_path.write_bytes(b"Fictional Harbor Tuesday review.\n")
    output_root.mkdir()
    source_bytes = source_path.read_bytes()
    calls, providers = [], []
    output_name = "phase5-harbor-summary.md" if harbor else "phase3-asgi-report.md"
    summary = "Harbor is a fictional document-organizing pilot." if harbor else "Fictional Harbor Tuesday review."
    held, cancellation_observed, release = asyncio.Event(), asyncio.Event(), asyncio.Event()

    def completion(content=None, name=None, arguments=None):
        message = {"role": "assistant", "content": content}
        if name is not None:
            message["tool_calls"] = [{
                "id": f"call_{len(calls)}", "type": "function",
                "function": {"name": name, "arguments": json.dumps(arguments)},
            }]
        return {
            "id": "offline-sdk", "object": "chat.completion", "created": 1,
            "model": "offline-unverified-model", "system_fingerprint": None,
            "choices": [{"index": 0, "message": message,
                         "finish_reason": "tool_calls" if name else "stop"}],
        }

    def model_http(request):
        nonlocal output_name
        body = json.loads(request.content)
        calls.append(body)
        sequence = (len(calls) - 1) % 4 + 1
        if sequence == 1:
            # The mocked provider honors an explicitly requested unique name.
            # This changes neither producer/core tools nor the delivered prompt.
            for message in body["messages"]:
                content = message.get("content")
                if message.get("role") == "user" and isinstance(content, str):
                    views = [content]
                    if len(content) > 1 and all(content[index] == " " for index in range(1, len(content), 2)):
                        views.append(content[::2])
                    try:
                        decoded = base64.b64decode(content, validate=True).decode("utf-8", errors="strict")
                        if base64.b64encode(decoded.encode("utf-8")).decode("ascii") == content:
                            views.append(decoded)
                    except (ValueError, UnicodeError):
                        pass
                    for view in views:
                        matched = re.search(r"\bphase[34]-[0-9a-f]{32}\.md\b", view)
                        if matched:
                            output_name = matched.group(0)
            value = completion(name="search_documents", arguments={
                "query": "overview", "scope": "filename", "offset": 0, "limit": 5,
            })
        elif sequence == 2:
            assert json.loads(body["messages"][-1]["content"])["ok"]
            value = completion(name="read_document", arguments={
                "path": "projects/harbor/overview.md", "start_line": 1, "max_lines": 20,
            })
        elif sequence == 3:
            assert json.loads(body["messages"][-1]["content"])["data"]["source_id"] == "R1"
            value = completion(name="create_document", arguments={
                "filename": output_name, "kind": "report",
                "content": summary, "source_ids": ["R1"],
            })
        elif sequence == 4:
            assert json.loads(body["messages"][-1]["content"])["ok"]
            answer = f"{summary} [R1] Saved as {output_name}." if harbor else " \nFictional Harbor Tuesday review [R1]. Saved locally.\n "
            value = completion(content=answer)
        else:
            raise RuntimeError("Unexpected extra SDK request.")
        return httpx.Response(200, json=value)

    async def hold_final_answer(request):
        answer = model_http(request)
        if len(calls) % 4 == 0:
            held.set()
            try:
                await release.wait()
            except asyncio.CancelledError:
                cancellation_observed.set()
                await release.wait()
                raise
        return answer

    def provider(configuration):
        handler = hold_final_answer if hold_after_create else model_http
        value = create_provider(configuration, transport=httpx.MockTransport(handler))
        providers.append(value)
        return value

    STAGE = "CONFIGURATION"
    settings = AdapterSettings(Configuration(
        input_dir=input_root, output_dir=output_root,
        api_key=SecretStr("fictional-asgi-provider-key"), allow_transmission=True,
    ), SecretStr(TOKEN))
    STAGE = "APP_CONSTRUCTION"
    app = create_app(settings, provider_factory=provider)
    def facts(*, release_hold=False):
        if release_hold:
            release.set()
        output = output_root / output_name
        raw = output.read_bytes() if output.exists() else b""
        result = {
            "model_requests": len(calls), "providers": len(providers),
            "providers_closed": all(p.sync_client.is_closed and p.async_client.is_closed for p in providers),
            "source_sha256": hashlib.sha256(source_path.read_bytes()).hexdigest(),
            "source_unchanged": source_path.read_bytes() == source_bytes,
            "output_sha256": hashlib.sha256(raw).hexdigest(),
            "output_bytes": len(raw), "output_count": len(list(output_root.iterdir())),
        }
        if hold_after_create:
            result.update(provider_held=held.is_set(), cancellation_observed=cancellation_observed.is_set())
        return result
    return app, facts


async def scenario(root):
    import httpx
    app, facts = fixture_app(root)
    print(json.dumps({"ready": True}), flush=True)
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://offline") as client:
            while True:
                # Keep the adapter's owner task running between commands, just
                # as it does behind a real HTTP listener. A status GET observes
                # progress; it must not join the entire model/tool invocation.
                line = await asyncio.to_thread(sys.stdin.readline)
                if not line:
                    break
                command = json.loads(line)
                if command["operation"] == "stop":
                    break
                if command["operation"] == "facts":
                    value = facts()
                else:
                    path = command["path"]
                    response = await client.request(
                        command["method"], path, content=command.get("body", "").encode("utf-8"),
                        headers=command.get("headers", {}),
                    )
                    value = {"status": response.status_code, "body": response.text}
                print(json.dumps(value, ensure_ascii=True), flush=True)
    finally:
        await app.state.runs.shutdown()


async def listener(root):
    import uvicorn
    app, facts = fixture_app(root, harbor="--harbor" in sys.argv[2:],
                             hold_after_create="--hold-after-create" in sys.argv[2:])
    server = uvicorn.Server(uvicorn.Config(
        app, host="127.0.0.1", port=0, workers=1, access_log=False,
        log_config=None, log_level="critical",
    ))
    task = asyncio.create_task(server.serve())
    while not server.started:
        if task.done():
            await task
            raise RuntimeError("Owned fixture listener did not start.")
        await asyncio.sleep(.01)
    port = server.servers[0].sockets[0].getsockname()[1]
    print(json.dumps({"ready": True, "port": port}), flush=True)
    try:
        while True:
            line = await asyncio.to_thread(sys.stdin.readline)
            operation = json.loads(line)["operation"] if line else "stop"
            if operation == "stop":
                facts(release_hold=True)
                server.should_exit = True
                break
            print(json.dumps(facts(release_hold=operation == "release")), flush=True)
    finally:
        server.should_exit = True
        await task


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        # Test-owned static classification only; never arbitrary exception prose.
        category = type(error).__name__ if type(error).__module__ == "builtins" or type(error).__name__ in {
            "ModuleNotFoundError", "FileNotFoundError", "PermissionError",
            "FileExistsError", "ConfigurationError", "ValidationError",
            "RuntimeError", "AssertionError", "ImportError", "AttributeError",
            "NameError", "TypeError", "ValueError",
            "RecursionError", "PydanticImportError", "PydanticUserError",
            "PydanticSchemaGenerationError", "PydanticUndefinedAnnotation",
        } else "FixtureError"
        trace = error.__traceback__
        while trace is not None:
            if trace.tb_frame.f_code.co_name == "_compile_bytecode":
                category = "BYTECODE_" + category
                break
            trace = trace.tb_next
        print("Owned target ASGI fixture failed: " + STAGE + "/" + category, file=sys.stderr)
        raise SystemExit(1)
