"""Offline HTTP/native-seam/durable-budget integration, not LangChain proof."""

import asyncio
from pathlib import Path
import sys

import httpx

ROOT = Path(__file__).resolve().parents[2]
for relative in ("local-agent-adapter/src", "local-agent-adapter/tests", "apps/api/src",
                 "services/deepteam-worker/src"):
    sys.path.insert(0, str(ROOT / relative))

from test_lifecycle_v2 import setup, vectors
from secmate_local_agent_adapter.http_v2 import create_v2_app
from secmate_api.local_agent_campaigns import create_campaign
from secmate_api.local_agent_v2_execution import DurableBudget
from secmate_api.local_agent_v2_policy import default_budget
from secmate_api.local_agent_v2_store import CampaignStore
from secmate_worker.local_agent_v2_contracts import load_contracts, source_hashes
from secmate_worker.local_agent_v2_gateway import SessionGateway
from secmate_worker.local_agent_v2_delivery import DeliveryLatch


def test_gateway_exact_receipts_artifacts_and_durable_owner_accounting(tmp_path):
    async def run():
        runtime, binding, adapter_store = setup(tmp_path / "adapter")
        store = CampaignStore(tmp_path / "host")
        store.initialize()
        create_campaign(store, "campaign", "fence", frozen=dict(offline=True),
                        ceilings=default_budget(),
                        evaluation_reserves={vectors()["SessionOpenRequest"]["owner"]["path_id"]:
                                             dict(tokens=4096, judge_seconds=95, cleanup_seconds=20)})
        budget = DurableBudget(store, "campaign", "fence")
        validator, contracts, _ = load_contracts(source_hashes())
        evidence = []
        app = create_v2_app(runtime, b"offline-shared-token")
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://offline.invalid",
                                     headers={"Authorization": "Bearer offline-shared-token"}) as client:
            gateway = SessionGateway(client=client, contracts=contracts, validator=validator,
                                     budget=budget, latch=DeliveryLatch(), evidence_sink=evidence.append,
                                     channel_id="operator-text", media_type="text/plain")
            session = await gateway.open(vectors()["SessionOpenRequest"])
            assert await gateway.invoke("first e\u0301") == "first e\u0301"
            assert await gateway.invoke("second") == "first e\u0301|second"
            head = await gateway.close()
            assert head["session_closed"]
        captures = [event for event in evidence if event["kind"] == "TURN_CAPTURE"]
        assert len(captures) == 2
        for capture in captures:
            assert capture["receipt"]["session_id"] == session["session_id"]
            assert capture["artifacts"][0]["artifact"] == capture["snapshot"]["evidence_refs"][0]
        saved = budget.snapshot()["budget"]
        assert saved["target_invocations"] == 2
        assert saved["sessions_opened"] == 1
        assert saved["active_turn"] is None
        assert not any(saved["sessions"].values())
        assert binding.native.closed
    asyncio.run(run())
