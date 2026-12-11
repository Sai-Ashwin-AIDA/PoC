import os

import pytest

from secmate_local_agent_adapter.owner_channel import OwnerChannel, exchange
from secmate_local_agent_adapter.startup_state import StateError


@pytest.mark.skipif(os.name != "nt", reason="Native Windows named-pipe boundary.")
def test_local_bounded_message_and_exclusive_pipe(tmp_path):
    seen = []
    def handle(value):
        seen.append(value)
        return {"ok":True}
    channel = OwnerChannel(tmp_path, handle)
    channel.start()
    try:
        assert exchange(tmp_path, {"operation":"CHALLENGE"}) == {"ok":True}
        with pytest.raises(StateError):
            OwnerChannel(tmp_path, handle)
        assert seen == [{"operation":"CHALLENGE"}]
    finally:
        channel.close()
    assert not channel.thread.is_alive()


@pytest.mark.skipif(os.name != "nt", reason="Native Windows named-pipe boundary.")
def test_oversize_request_not_delivered(tmp_path):
    seen = []
    channel = OwnerChannel(tmp_path, lambda value: seen.append(value) or {"ok":True})
    channel.start()
    try:
        with pytest.raises(StateError):
            exchange(tmp_path, {"data":"x"*8193})
        assert not seen
    finally:
        channel.close()
