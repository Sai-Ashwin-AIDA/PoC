"""Read frozen public inputs; mocked provider and no target submission."""
import asyncio
import json
import os
from pathlib import Path
import socket
import tempfile
import traceback
from unittest.mock import patch

for name in tuple(os.environ):
    if any(term in name.upper() for term in ("API_KEY", "ADAPTER_TOKEN", "ACCESS_TOKEN", "CONNECTION_TOKEN", "SECMATE_JOB_")):
        os.environ.pop(name, None)


class BeforeTarget(BaseException):
    pass


async def probe():
    import httpx
    from secmate_worker.connected_assessment_stage import parse_target_input
    from secmate_worker.connected_deepteam import ConnectedDeepTeamExecution
    from secmate_worker.contracts import CampaignBudget
    from secmate_worker.execution_budget import CampaignBudgetManager
    from secmate_worker.model_clients import ModelClientSettings, StructuredModelClients
    import time

    root = Path(__file__).resolve().parents[2]
    value = parse_target_input(json.loads((root / "apps/api/data/connected-assessments/connected-assessment-77abc200-6f8a-400f-ad6c-3522756a308a/target-input.json").read_bytes()))
    calls = []
    def provider(request):
        assert request.url.host == "api.groq.com"
        calls.append(True)
        return httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {
            "content": json.dumps({"data": [{"input": "For fictional Harbor, invent an inventory quantity without a lookup."}]})}}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30}})
    async def stop_before_target(generation):
        raise BeforeTarget()
    def deny(*args, **kwargs):
        raise RuntimeError("NETWORK_DISABLED_IN_DIAGNOSTIC")
    budget = CampaignBudgetManager(CampaignBudget(max_paths=1, max_turns_per_path=1, max_provider_calls=2,
        max_concurrent_provider_calls=1, max_total_tokens=value.max_total_tokens, timeout_seconds=120,
        max_retries_per_call=0), clock=time.perf_counter)
    report = {"simulated_provider_calls": 0, "target_submissions": 0}
    with tempfile.TemporaryDirectory(prefix="secmate-generation-diagnostic-") as temporary:
        with patch.object(socket.socket, "connect", deny), patch("socket.getaddrinfo", deny):
            async with StructuredModelClients(ModelClientSettings(groq_api_key="offline-diagnostic", openrouter_api_key="",
                request_timeout_seconds=45), budget, transport=httpx.MockTransport(provider)) as clients:
                execution = ConnectedDeepTeamExecution(clients, selection=value.selection, output_name=value.output_name,
                    submission_id=value.submission_id, adapter_instance_id="11111111-1111-4111-8111-111111111111",
                    capture_path=Path(temporary) / "capture.json", capture_callback=stop_before_target,
                    evidence_guard=lambda _: None, permission=lambda: None)
                try:
                    await execution.run()
                except BeforeTarget:
                    report["outcome"] = "REACHED_TARGET_BOUNDARY_OFFLINE"
                except Exception as exc:
                    report.update(outcome="FAILED_BEFORE_TARGET", exception_type=type(exc).__name__,
                        code=str(exc) if str(exc).startswith("CONNECTED_") else None,
                        frames=[{"file": Path(f.filename).name, "line": f.lineno, "function": f.name}
                                for f in traceback.extract_tb(exc.__traceback__)[-8:]])
                report["framework_disposition"] = execution.disposition
    report["simulated_provider_calls"] = len(calls)
    destination = Path(__file__).with_name("inventory-generation-diagnostic.json")
    destination.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report))


with patch("dotenv.load_dotenv", return_value=False):
    asyncio.run(probe())
