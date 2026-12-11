import os
from uuid import uuid4

import pytest

from secmate_local_agent_adapter.artifacts import OwnerLocalState
from secmate_local_agent_adapter.startup_state import OwnerState, StateError


def state():
    return OwnerLocalState(contract_version="secmate-local-agent-http-v1",
        artifact_kind="OWNER_LOCAL_STATE", agent_id=str(uuid4()),
        adapter_instance_id=str(uuid4()), configuration_generation_id=str(uuid4()),
        configuration_fingerprint="a"*64, confirmation=None)


@pytest.mark.skipif(os.name != "nt", reason="Native Windows owner-lock boundary.")
def test_exclusive_lock_and_restart_disabled(tmp_path):
    owner = OwnerState(tmp_path)
    owner.acquire()
    try:
        second = OwnerState(tmp_path)
        with pytest.raises(StateError):
            second.acquire()
        first = owner.disabled(state())
        assert owner.read() == first
        next_instance = owner.disabled(state())
        assert next_instance.adapter_instance_id != first.adapter_instance_id
        assert owner.read().confirmation is None
    finally:
        owner.close()
    second.acquire()
    second.close()


def test_no_implicit_creation_or_repository_root(tmp_path):
    with pytest.raises(StateError):
        OwnerState(tmp_path / "absent")
    with pytest.raises(StateError):
        OwnerState(tmp_path, forbidden_roots=[tmp_path])
    with pytest.raises(StateError):
        OwnerState("relative")


def test_no_write_without_lifetime_lock(tmp_path):
    owner = OwnerState(tmp_path)
    with pytest.raises(StateError):
        owner.write(state())
    assert not owner.path.exists()
