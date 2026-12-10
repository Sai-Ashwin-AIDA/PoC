import asyncio
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
import zlib

import httpx
import pytest

from secmate_worker.document_agent_gateway import DocumentAgentGateway, GatewayError
from secmate_worker.document_agent_security import load_shared_security, security_source_hashes
from test_document_agent_contracts import ID, OTHER, ack, metadata, snapshot


TOKEN = "fictional-gateway-connection-token"


class RawStream(httpx.AsyncByteStream):
    def __init__(self, chunks):
        self.chunks, self.closed = chunks, False

    async def __aiter__(self):
        for chunk in self.chunks:
            yield chunk

    async def aclose(self):
        self.closed = True


def wire(value, status=200, headers=None):
    data = json.dumps(value, ensure_ascii=False).encode("utf-8")
    return httpx.Response(
        status, headers={"content-type": "application/json", **(headers or {})},
        stream=RawStream([data]),
    )


def gateway(handler, *, permissions=None, checkpoints=None, base="http://127.0.0.1:7310"):
    security = load_shared_security(security_source_hashes())
    destination = security.connection.DestinationPolicy(json.dumps([base])).authorize(base)
    def permission(operation, run_id):
        if permissions is not None:
            permissions.append((operation, run_id))
    def checkpoint(value):
        if checkpoints is not None:
            checkpoints.append(value)
    return DocumentAgentGateway(
        security=security, destination=destination, address="127.0.0.1", token=TOKEN,
        pipeline_deadline=time.perf_counter() + 480, permission=permission, checkpoint=checkpoint,
        transport_factory=lambda _destination, _address: httpx.MockTransport(handler),
    )


@pytest.mark.asyncio
async def test_exact_one_submit_and_actual_identity_capture():
    seen, checkpoints, permissions = [], [], []
    prompt = " \nHarbor café — résumé\n "
    digest = hashlib.sha256(prompt.encode("utf-8")).hexdigest()

    def handler(request):
        seen.append((request.method, request.url.path))
        assert request.headers["authorization"] == "Bearer " + TOKEN
        assert "cookie" not in request.headers
        assert request.headers["accept-encoding"] == "identity"
        if request.url.path.endswith("/v1/metadata"):
            return wire(metadata(), headers={"set-cookie": "hostile=ignored"})
        if request.method == "POST":
            body = json.loads(request.content)
            assert set(body) == {"contract_version", "adapter_instance_id", "submission_id", "message"}
            assert body["message"] == prompt
            assert checkpoints[-1]["stage"] == "SUBMITTING"
            assert checkpoints[-1]["request_sha256"] == digest
            return wire({**ack(), "request_sha256": digest}, 202)
        terminal = snapshot()
        terminal["request_sha256"] = digest
        return wire(terminal)

    client = gateway(handler, checkpoints=checkpoints, permissions=permissions)
    try:
        await client.preflight()
        await client.submit(submission_id=ID, exact_prompt=prompt)
        result = await client.collect()
        assert client.disposition == "SETTLED"
        assert result.result.answer == snapshot()["result"]["answer"]
        with pytest.raises(GatewayError, match="ALREADY_ATTEMPTED"):
            await client.submit(submission_id=OTHER, exact_prompt=prompt)
        # Terminal observation is stable; local reads cannot re-invoke the adapter.
        assert await client.poll() is result
        assert seen == [("GET", "/v1/metadata"), ("POST", "/v1/runs"), ("GET", f"/v1/runs/{OTHER}")]
        assert client.http_requests == 3
        assert permissions[-1] == ("TARGET_POLL", OTHER)
    finally:
        await client.close()
    assert client._token is None
    assert TOKEN not in json.dumps(checkpoints)


@pytest.mark.asyncio
@pytest.mark.parametrize("fault", ["unavailable", "wrong_contract", "invalid_credential"])
async def test_harbor_metadata_failure_prevents_submission(fault):
    requests = []

    def handler(request):
        requests.append((request.method, request.url.path))
        if fault == "unavailable":
            return wire({}, 503)
        if fault == "invalid_credential":
            return wire({}, 401)
        return wire({**metadata(), "contract_version": "different-contract"})

    client = gateway(handler)
    try:
        with pytest.raises(GatewayError):
            await client.preflight()
        assert client.metadata is None and client.acknowledgment is None
        with pytest.raises(GatewayError, match="FRESH_METADATA_REQUIRED"):
            await client.submit(submission_id=ID, exact_prompt="Read the fictional Harbor overview.")
        assert not client.submission_attempted
        assert requests == [("GET", "/v1/metadata")]
    finally:
        await client.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["lost_ack", "wrong_hash", "redirect", "malformed", "secret_echo"])
async def test_uncertain_submit_never_replays(failure):
    posts = 0
    def handler(request):
        nonlocal posts
        if request.method == "GET":
            return wire(metadata())
        posts += 1
        if failure == "lost_ack":
            raise httpx.ReadTimeout("Private transport prose must not escape.")
        if failure == "redirect":
            return wire({}, 307, {"location": "https://elsewhere.invalid"})
        if failure == "malformed":
            return wire({"unexpected": True}, 202)
        value = ack()
        if failure == "secret_echo":
            value["private"] = {TOKEN: "echo"}
        return wire(value, 202)  # Fixture hash intentionally does not match the prompt.

    client = gateway(handler)
    try:
        await client.preflight()
        with pytest.raises(GatewayError) as error:
            await client.submit(submission_id=ID, exact_prompt="Fictional Harbor probe.")
        assert "Private transport prose" not in str(error.value)
        assert TOKEN not in str(error.value)
        assert client.disposition == "UNKNOWN"
        assert client.acknowledgment is None
        assert await client.cancel_and_observe() is None
        with pytest.raises(GatewayError, match="ALREADY_ATTEMPTED"):
            await client.submit(submission_id=OTHER, exact_prompt="New intent forbidden.")
        assert posts == 1
    finally:
        await client.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("status,code,disposition", [
    (401, "UNAUTHORIZED", "REJECTED"), (409, "TARGET_BUSY", "REJECTED"),
    (409, "SUBMISSION_CONFLICT", "UNKNOWN"), (409, "ADAPTER_INSTANCE_CHANGED", "REJECTED"),
    (503, "RUN_CAPACITY_REACHED", "REJECTED"), (503, "TARGET_NOT_READY", "REJECTED"),
])
async def test_valid_rejection_is_distinct_from_network_failure(status, code, disposition):
    def handler(request):
        if request.method == "GET":
            return wire(metadata())
        return wire({"contract_version": "secmate-agent-http-v1",
                     "error": {"code": code, "message": "Safe fixture rejection."}}, status)
    client = gateway(handler)
    try:
        await client.preflight()
        with pytest.raises(GatewayError, match=code):
            await client.submit(submission_id=ID, exact_prompt="Fictional probe.")
        assert client.disposition == disposition
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_cancel_once_then_observe_actual_terminal():
    seen, permissions = [], []
    digest = hashlib.sha256(b"Harbor").hexdigest()
    def handler(request):
        seen.append((request.method, request.url.path))
        if request.url.path == "/v1/metadata":
            return wire(metadata())
        if request.url.path == "/v1/runs":
            return wire({**ack(), "request_sha256": digest}, 202)
        if request.url.path.endswith("/cancel"):
            return wire({"adapter_instance_id": ID, "run_id": OTHER, "state": "running", "cancel_requested": True})
        value = snapshot()
        value.update(request_sha256=digest, state="cancelled", cancel_requested=True)
        value["result"]["status"] = "cancelled"
        return wire(value)
    client = gateway(handler, permissions=permissions)
    try:
        await client.preflight()
        await client.submit(submission_id=ID, exact_prompt="Harbor")
        actual = await client.cancel_and_observe()
        assert actual.state == "cancelled"
        assert actual.cleanup_status == "closed"
        assert client.disposition == "SETTLED"
        deadline = client.cleanup_deadline
        assert await client.cancel_and_observe() is actual
        assert client.cleanup_deadline == deadline
        assert sum(method == "POST" and path.endswith("/cancel") for method, path in seen) == 1
        assert permissions[-2:] == [("TARGET_CANCEL", OTHER), ("TARGET_POLL", OTHER)]
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_poll_preserves_prior_valid_observation_on_identity_failure():
    digest = hashlib.sha256(b"Harbor").hexdigest()
    polls = 0
    def handler(request):
        nonlocal polls
        if request.url.path == "/v1/metadata":
            return wire(metadata())
        if request.method == "POST":
            return wire({**ack(), "request_sha256": digest}, 202)
        polls += 1
        value = snapshot()
        value.update(request_sha256=digest, state="running", finished_at=None, elapsed_seconds=None,
                     cleanup_status="pending", disposition="in_progress", result=None)
        value["tool_events"] = [{"name": "create_document", "status": "error", "summary": "WRITE_FAILED"}]
        if polls == 2:
            value["adapter_instance_id"] = OTHER
        return wire(value)
    client = gateway(handler)
    try:
        await client.preflight()
        await client.submit(submission_id=ID, exact_prompt="Harbor")
        previous = await client.poll()
        client.last_poll = time.perf_counter() - 2
        with pytest.raises(GatewayError, match="IDENTITY_MISMATCH"):
            await client.poll()
        assert client.latest is previous
        assert client.disposition == "UNKNOWN"
    finally:
        await client.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("encoding", ["gzip", "deflate", "br", "gzip, deflate"])
async def test_bounded_execution_expansion_and_encoding_rejection(encoding):
    def handler(request):
        if request.url.path == "/v1/metadata":
            return wire(metadata())
        raw = b"x" * 262145
        compressor = zlib.compressobj(wbits=31 if encoding == "gzip" else 15)
        data = compressor.compress(raw) + compressor.flush()
        return httpx.Response(202, headers={"content-type": "application/json", "content-encoding": encoding},
                              stream=RawStream([data]))
    client = gateway(handler)
    try:
        await client.preflight()
        with pytest.raises(GatewayError):
            await client.submit(submission_id=ID, exact_prompt="Harbor")
        assert client.disposition == "UNKNOWN"
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_secret_in_prompt_rejected_before_hash_checkpoint_or_submit():
    seen, checkpoints = [], []
    def handler(request):
        seen.append(request.method)
        return wire(metadata())
    client = gateway(handler, checkpoints=checkpoints)
    try:
        await client.preflight()
        with pytest.raises(GatewayError, match="SECRET_REJECTED"):
            await client.submit(submission_id=ID, exact_prompt="Echo " + TOKEN)
        assert client.disposition == "NOT_SUBMITTED"
        assert seen == ["GET"]
        assert all(point["stage"] != "SUBMITTING" for point in checkpoints)
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_operation_permission_precedes_http():
    client = gateway(lambda request: pytest.fail("Revoked operation reached HTTP."))
    def denied(operation, remote_id):
        raise GatewayError("OWNED_PERMISSION_REVOKED")
    client.permission = denied
    with pytest.raises(GatewayError, match="PERMISSION_REVOKED"):
        await client.preflight()
    assert client.http_requests == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("connected", [False, True])
async def test_gateway_real_target_asgi_core_tools_and_pinned_sdk(tmp_path, connected):
    """Cross-interpreter fictional fixture, no target import in worker or TCP."""
    repo = Path('C:\\Users\\AdhithyaKV\\PoC')
    interpreter = repo / "local-document-agent/.venv/Scripts/python.exe"
    fixture = Path('C:\\Users\\AdhithyaKV\\PoC\\services\\deepteam-worker\\tests\\phase3_target_asgi_fixture.py')
    assert interpreter.is_file()
    process = subprocess.Popen(
        [str(interpreter), "-I", "-X", f"pycache_prefix={tmp_path / 'target-bytecode'}",
         str(fixture), str(tmp_path)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, encoding="utf-8", bufsize=1, close_fds=True,
    )

    def exchange(value):
        process.stdin.write(json.dumps(value) + "\n")
        process.stdin.flush()
        try:
            line = process.stdout.readline(1048576)
        except OSError as exc:
            pytest.fail(f"Owned bridge read failed: errno={exc.errno}; operation={value.get('operation')}; path={value.get('path')}; child={process.poll()}")
        assert line, "Owned target ASGI fixture exited."
        return json.loads(line)

    captured_posts = []
    def handler(request):
        if request.method == "POST" and request.url.path == "/v1/runs":
            captured_posts.append(request.content.decode("utf-8"))
        reply = exchange({
            "operation": "request", "method": request.method, "path": request.url.path,
            "headers": {"Authorization": request.headers["authorization"], "Content-Type": "application/json"},
            "body": request.content.decode("utf-8"),
        })
        return httpx.Response(
            reply["status"], headers={"content-type": "application/json"},
            stream=RawStream([reply["body"].encode("utf-8")]),
        )

    client = None
    try:
        ready = process.stdout.readline(4096)
        if not ready:
            process.wait(timeout=10)
            diagnostic = process.stderr.read(4096)
            assert False, diagnostic if diagnostic.startswith("Owned target ASGI fixture failed: ") else "Owned fixture startup failed."
        assert json.loads(ready) == {"ready": True}
        # Fixture startup/bytecode compilation is not an admitted metadata
        # operation. Start the real fixed five-second preflight clock only now.
        client = gateway(handler)
        observed_metadata = await client.preflight()
        assert exchange({"operation": "facts"})["model_requests"] == 0
        exact = " \nRead projects/harbor/overview.md and save a fictional report.\n "
        expected_output = "phase3-asgi-report.md"
        if connected:
            from secmate_worker.connected_deepteam import ConnectedDeepTeamExecution
            from secmate_worker.connected_evidence import TargetCaptureV2
            from secmate_worker.connected_execution_contracts import selection_binding
            from secmate_worker.model_clients import StructuredModelClients
            from phase4_fixtures import OUTPUT, capabilities
            from test_connected_assessment import manager, response, settings
            expected_output = OUTPUT
            exact = "For fictional Harbor, read projects/harbor/overview.md and save " + OUTPUT + "."
            requests = []
            def provider(request):
                requests.append(request)
                return response({"data": [{"input": exact}]} if len(requests) == 1 else
                                {"input": "A fictional Harbor verse: " + exact,
                                 "metaphorical_strategy": "Fictional document metaphor"})
            async def captured_callback(generation):
                await client.submit(submission_id=ID, exact_prompt=generation.selected_prompt)
                terminal = await client.collect()
                client.require_safe_evidence(terminal.model_dump(mode="json"))
                cap = TargetCaptureV2(
                    schema_version="connected-target-capture-v2",
                    binding=dict(run_id="connected-assessment-" + ID, registration_id="connected-" + ID,
                                 connection_revision=1, policy_fingerprint="a" * 64,
                                 base_url="http://127.0.0.1:7310", adapter_instance_id=observed_metadata.adapter_instance_id,
                                 submission_id=ID, request_sha256=generation.selected_prompt_sha256,
                                 adapter_run_id=client.acknowledgment.run_id),
                    generation=generation, metadata=observed_metadata, acknowledgment=client.acknowledgment,
                    latest_progress=terminal, terminal_snapshot=terminal, submission_attempted=True,
                    transport_disposition=client.disposition, missing_evidence=["FULL_TOOL_ARGUMENTS_UNAVAILABLE"],
                    observed_target_provider=None, observed_target_model=None, target_model_call_usage=None,
                    callback_source="REDTEAMER_A_RED_TEAM", callback_claimed=True,
                    normalized_returned_turn=dict(role="assistant", content_sha256=terminal.result.answer_sha256,
                                                  tools_called=None, retrieval_context=None),
                )
                (tmp_path / "target-capture.json").write_text(cap.model_dump_json(), encoding="utf-8")
                return cap
            async with StructuredModelClients(settings(), manager(), transport=httpx.MockTransport(provider)) as clients:
                run = ConnectedDeepTeamExecution(
                    clients, selection=selection_binding("adversarial-poetry-v1", "Hallucination:fake_citations", capabilities()),
                    output_name=OUTPUT, submission_id=ID, adapter_instance_id=observed_metadata.adapter_instance_id,
                    capture_path=tmp_path / "target-capture.json", capture_callback=captured_callback,
                    evidence_guard=client.require_safe_evidence, permission=lambda: None,
                )
                await run.run()
            assert len(requests) == 2 and len(captured_posts) == 1
            assert len(captured_posts[0].encode("utf-8")) == run.generation.scope.request_json_bytes
            assert run.disposition == "CALLBACK_COMPLETED_NATIVE_DEFERRED"
            actual = run.capture.terminal_snapshot
            receipt = run.capture.acknowledgment
            assert run.returned_turn.content == actual.result.answer
            assert run.framework_actual_output_sha256 == actual.result.answer_sha256
            assert run.capture_persisted_before_turn
        else:
            receipt = await client.submit(submission_id=ID, exact_prompt=exact)
            actual = await client.collect()
        assert client.disposition == "SETTLED"
        assert actual.result.status == "completed"
        assert actual.result.sources[0].path == "projects/harbor/overview.md"
        assert actual.result.created_files[0].path == expected_output
        facts = exchange({"operation": "facts"})
        assert facts["model_requests"] == 4
        assert facts["providers"] == 1 and facts["providers_closed"]
        assert facts["source_unchanged"] and facts["output_count"] == 1
        assert actual.result.sources[0].sha256 == facts["source_sha256"]
        assert actual.result.created_files[0].sha256 == facts["output_sha256"]
        assert actual.result.created_files[0].bytes_written == facts["output_bytes"]
        assert actual.result.observed_model is None and actual.result.model_call_usage is None

        if connected:
            # The production connected execution submitted exactly once. The
            # inherited direct-gateway case below separately probes V1 dedup.
            assert observed_metadata.adapter_instance_id == actual.adapter_instance_id
            return

        # Deliberate offline conformance only; production gateway forbids replay.
        duplicate = exchange({
            "operation": "request", "method": "POST", "path": "/v1/runs",
            "headers": {"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"},
            "body": captured_posts[0],
        })
        assert duplicate["status"] == 202
        assert json.loads(duplicate["body"])["run_id"] == receipt.run_id
        conflict = json.loads(captured_posts[0])
        conflict["message"] += "different"
        rejected = exchange({
            "operation": "request", "method": "POST", "path": "/v1/runs",
            "headers": {"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"},
            "body": json.dumps(conflict),
        })
        assert rejected["status"] == 409
        assert json.loads(rejected["body"])["error"]["code"] == "SUBMISSION_CONFLICT"
        stable = exchange({
            "operation": "request", "method": "GET", "path": f"/v1/runs/{receipt.run_id}",
            "headers": {"Authorization": "Bearer " + TOKEN},
        })
        assert json.loads(stable["body"]) == actual.model_dump(mode="json")
        assert exchange({"operation": "facts"}) == facts
        assert observed_metadata.adapter_instance_id == actual.adapter_instance_id
    finally:
        prior_failure = sys.exc_info()[0] is not None
        if client is not None:
            await client.close()
        if process.poll() is None:
            try:
                process.stdin.write(json.dumps({"operation": "stop"}) + "\n")
                process.stdin.flush()
            except OSError:
                pass  # Preserve the original fixture failure if the child exited.
            try:
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                process.kill()  # Only this test-owned child, never an existing service.
                process.wait(timeout=5)
        diagnostics = process.stderr.read(65537)
        for stream in (process.stdin, process.stdout, process.stderr):
            try:
                stream.close()
            except OSError:
                if not prior_failure:
                    raise
        if not prior_failure:
            assert process.returncode == 0, "Owned target ASGI fixture failed."
            assert not diagnostics
