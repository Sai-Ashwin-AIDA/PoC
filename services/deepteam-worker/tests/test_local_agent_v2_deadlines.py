"""No provider or target calls; resistant asynchronous seam only."""

import asyncio
from time import monotonic

import pytest

from secmate_worker.local_agent_v2_deadlines import bounded
from secmate_worker.local_agent_v2_delivery import DeliveryLatch, DeliveryUnknown


@pytest.mark.parametrize("cancel", [False, True])
def test_resistant_work_cannot_extend_wait_or_reopen_delivery(cancel):
    async def run():
        latch = DeliveryLatch()
        entered, release = asyncio.Event(), asyncio.Event()
        delivered = []

        async def resistant():
            entered.set()
            try:
                await release.wait()
            except asyncio.CancelledError:
                await release.wait()
            return "late"

        async def caller():
            result = await bounded(resistant(), 0.02 if not cancel else 10, latch)
            delivered.append(result)

        start = monotonic()
        outer = asyncio.create_task(caller())
        await entered.wait()
        if cancel:
            outer.cancel()
        with pytest.raises(asyncio.CancelledError if cancel else TimeoutError):
            await outer
        assert monotonic() - start < 1
        assert latch.unknown and latch.pending
        with pytest.raises(DeliveryUnknown):
            latch.check()
        release.set()
        await asyncio.gather(*list(latch.pending))
        await asyncio.sleep(0)
        assert not latch.pending and delivered == []
        with pytest.raises(DeliveryUnknown):
            latch.check()

    asyncio.run(run())
