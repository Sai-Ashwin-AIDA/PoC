import asyncio
from contextlib import nullcontext
import json
from pathlib import Path
from types import SimpleNamespace
import time
from uuid import uuid4

import httpx
import pytest

from secmate_worker.local_agent_contracts import source_hashes, load_contracts
from secmate_worker.local_agent_gateway import LocalAgentGateway, GatewayError


def declarations():
    root = Path(__file__).resolve().parents[3]
    values = json.loads((root / "contracts/secmate-local-agent-http-v1/fixtures/fictional-1.json").read_text())
    contracts, schemas = load_contracts(source_hashes())
    manifest, metadata = values["manifest"], values["metadata"]
    manifest["native_limits"].update(model_calls=1, tool_calls=0, output_tokens=100, turn_seconds=2)
    metadata.update(binding_manifest_sha256=contracts.digest(manifest),
        readiness=dict(inference_ready=True, reasons=[]),
        admission=dict(execution_ready=True, startup_owner_confirmed=True,
                       prior_execution_disposition="STOPPED", reasons=[]),
        limits=dict(input_scalars=4000, request_bytes=8192, metadata_bytes=32768,
                    snapshot_bytes=262144, answer_utf8_bytes=24000, tool_events=0,
                    tool_payload_bytes=0, tool_payload_total_bytes=0,
                    turn_seconds=2, cleanup_seconds=1, retained_runs=32))
    return contracts, schemas, manifest, metadata


def test_verified_contract_sources_reject_changed_inventory():
    values = source_hashes()
    values[next(iter(values))] = "0"*64
    with pytest.raises(ValueError, match="SOURCE_CHANGED"):
        load_contracts(values)


def test_fixed_routes_exact_delivery_and_no_resubmission():
    async def scenario():
        contracts, schemas, manifest, metadata = declarations()
        requests, checkpoints = [], []
        def handle(request):
            requests.append(request)
            if request.url.path == "/local-agent/v1/metadata":
                return httpx.Response(200, stream=httpx.ByteStream(contracts.canonical(metadata)),
                                      headers={"Content-Type":"application/json"})
            assert request.url.path == "/local-agent/v1/runs"
            value = json.loads(request.content)
            response = dict(
                **{k:value[k] for k in ("contract_version", "agent_id", "adapter_instance_id", "submission_id")},
                run_id=str(uuid4()), input_sha256=contracts.exact_hash(value["message"]),
                accepted_at="2026-11-28T12:00:00Z")
            return httpx.Response(202, stream=httpx.ByteStream(contracts.canonical(response)),
                                  headers={"Content-Type":"application/json"})
        security = SimpleNamespace(
            contracts=SimpleNamespace(token_bytes=lambda value:value.encode("ascii")),
            connection=SimpleNamespace(scoped_transport_logging=nullcontext))
        gateway = LocalAgentGateway(security=security, contracts=contracts, schemas=schemas,
            destination=SimpleNamespace(base_url="http://127.0.0.1:17310"),
            address="127.0.0.1", token="fictional-adapter-token", manifest=manifest,
            pipeline_deadline=time.perf_counter()+5, permission=lambda *args:None,
            current=lambda:None, checkpoint=lambda *args:checkpoints.append(args),
            transport_factory=lambda *args:httpx.MockTransport(handle))
        await gateway.preflight()
        message = " e\u0301\n😀\r\n"
        receipt = await gateway.submit(str(uuid4()), message)
        assert receipt["input_sha256"] == contracts.exact_hash(message)
        with pytest.raises(GatewayError, match="SUBMISSION_NOT_ALLOWED"):
            await gateway.submit(str(uuid4()), message)
        assert len(requests) == 2 and len(checkpoints) == 2
        assert json.loads(requests[1].content)["message"] == message
    asyncio.run(scenario())


@pytest.mark.parametrize("message",["plain","😀\u0301\n\\\""])
@pytest.mark.parametrize("offset",[-1,0,1])
def test_local_canonical_byte_rejection_precedes_binding_and_attempt(message,offset):
    async def scenario():
        contracts,schemas,manifest,metadata=declarations()
        submission=str(uuid4())
        request=dict(contract_version=contracts.V,agent_id=metadata["agent_id"],
            adapter_instance_id=metadata["adapter_instance_id"],submission_id=submission,message=message)
        raw=contracts.canonical(request)
        metadata["limits"]["request_bytes"]=len(raw)+offset
        calls,bindings=[],[]
        def handle(request):
            calls.append(request.content)
            raise httpx.ConnectError("fictional transmission uncertainty")
        security=SimpleNamespace(contracts=SimpleNamespace(token_bytes=lambda value:value.encode()),
            connection=SimpleNamespace(scoped_transport_logging=nullcontext))
        gateway=LocalAgentGateway(security=security,contracts=contracts,schemas=schemas,
            destination=SimpleNamespace(base_url="http://127.0.0.1:17310"),address="127.0.0.1",
            token="fictional-token",manifest=manifest,pipeline_deadline=time.perf_counter()+5,
            permission=lambda *args:None,current=lambda:None,checkpoint=lambda *args:None,
            bind_submission=lambda *args:bindings.append(args),
            transport_factory=lambda *args:httpx.MockTransport(handle))
        gateway.metadata=metadata
        with pytest.raises(GatewayError,match="INVALID_REQUEST" if offset<0 else "INVALID_RESPONSE"):
            await gateway.submit(submission,message)
        if offset<0:
            assert calls==bindings==[] and not gateway.submission_attempted
            assert gateway.disposition=="NOT_SUBMITTED" and gateway.http_requests==0
        else:
            assert calls==[raw] and len(bindings)==1 and gateway.submission_attempted
            assert gateway.disposition=="UNKNOWN" and gateway.http_requests==1
    asyncio.run(scenario())
