"""Finite waits that do not mistake cancellation-resistant work for settlement."""

import asyncio


async def bounded(awaitable, seconds, latch):
    task = asyncio.ensure_future(awaitable)
    if not hasattr(latch, "pending"):
        latch.pending = set()
    latch.pending.add(task)

    def finished(done):
        latch.pending.discard(done)
        if not done.cancelled():
            done.exception()  # Observe late exceptions, never deliver late results.

    task.add_done_callback(finished)
    try:
        done, _ = await asyncio.wait({task}, timeout=max(0, seconds))
        if not done:
            raise TimeoutError("Owned operation did not settle within its finite grant.")
        return task.result()
    except BaseException:
        latch.unknown = True
        if not task.done():
            task.cancel()
        # Do not await cancellation acknowledgment: it may never arrive.
        # The owning managed worker/remote remains UNKNOWN and cannot be reused.
        raise
