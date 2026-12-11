import asyncio
from uuid import uuid4

import pytest

from secmate_local_agent_adapter.artifacts import OwnerLocalState
from secmate_local_agent_adapter.owner_channel import exchange
from secmate_local_agent_adapter.owner_control import OwnerControl
from secmate_local_agent_adapter.startup_state import OwnerState


def test_native_challenge_commit_disable_and_stale_instance(tmp_path):
    async def scenario():
        state = OwnerLocalState(contract_version="secmate-local-agent-http-v1",
            artifact_kind="OWNER_LOCAL_STATE", agent_id=str(uuid4()),
            adapter_instance_id=str(uuid4()), configuration_generation_id=str(uuid4()),
            configuration_fingerprint="a"*64, confirmation=None)
        installed = []
        control = OwnerControl(OwnerState(tmp_path), state, "b"*64,
                               installed.append, lambda:installed.clear())
        await control.start()
        try:
            challenge = await asyncio.to_thread(exchange, tmp_path, {"operation":"CHALLENGE"})
            assert challenge == state.model_dump(mode="json")
            confirmation = dict(contract_version="secmate-local-agent-http-v1",
                artifact_kind="STARTUP_CONFIRMATION", agent_id=state.agent_id,
                adapter_instance_id=state.adapter_instance_id,
                binding_manifest_sha256="b"*64, configuration_fingerprint="a"*64,
                configuration_generation_id=state.configuration_generation_id,
                confirmed_at="2026-11-28T12:00:00Z", owner_ref="fictional-owner",
                prior_execution_disposition="STOPPED", isolation_summary=None,
                persistent_effects_acknowledged=True, acknowledgment_not_technical_proof=True,
                operator_note=None)
            assert await asyncio.to_thread(exchange, tmp_path,
                {"operation":"ACKNOWLEDGE", "confirmation":confirmation}) == {"ok":True}
            assert len(installed) == 1
            assert control.storage.read().confirmation == installed[0]
            from secmate_local_agent_adapter.startup_state import StateError
            with pytest.raises((OSError, StateError)):
                await asyncio.to_thread(exchange, tmp_path,
                    {"operation":"ACKNOWLEDGE",
                     "confirmation":confirmation | {"adapter_instance_id":str(uuid4())}})
            assert len(installed) == 1
            assert await asyncio.to_thread(exchange, tmp_path, {"operation":"DISABLE"}) == {"ok":True}
            assert not installed and control.storage.read().confirmation is None
        finally:
            await control.close()
        assert not control.healthy()
    asyncio.run(scenario())


def test_shared_gate_requires_matching_committed_record_and_detects_corruption(tmp_path):
    async def scenario():
        from test_lifecycle import FakeBinding
        from secmate_local_agent_adapter.http import create_app
        from secmate_local_agent_adapter.artifacts import configuration_fingerprint
        binding = FakeBinding()
        controls = []
        def factory(manager):
            metadata = binding.metadata(manager.instance_id)
            generation = str(uuid4())
            state = OwnerLocalState(contract_version="secmate-local-agent-http-v1",
                artifact_kind="OWNER_LOCAL_STATE",agent_id=metadata.agent_id,adapter_instance_id=manager.instance_id,
                configuration_generation_id=generation,configuration_fingerprint=configuration_fingerprint(
                    agent_id=metadata.agent_id,binding_manifest_sha256=metadata.binding_manifest_sha256,
                    adapter_version=metadata.adapter_version,binding_version=metadata.binding_version,
                    limits=metadata.limits,configuration_generation_id=generation),confirmation=None)
            control = OwnerControl(OwnerState(tmp_path),state,metadata.binding_manifest_sha256,
                                   lambda value:None,lambda:None)
            controls.append(control)
            return control
        app = create_app(binding,b"fictional-safe-token",owner_control_factory=factory)
        async with app.router.lifespan_context(app):
            manager = app.state.runs
            assert not manager.metadata().admission.execution_ready
            state = controls[0].state
            confirmation = dict(contract_version="secmate-local-agent-http-v1",artifact_kind="STARTUP_CONFIRMATION",
                agent_id=state.agent_id,adapter_instance_id=state.adapter_instance_id,
                binding_manifest_sha256="a"*64,configuration_fingerprint=state.configuration_fingerprint,
                configuration_generation_id=state.configuration_generation_id,
                confirmed_at="2026-11-28T12:00:00Z",owner_ref="fictional-owner",prior_execution_disposition="STOPPED",
                isolation_summary=None,persistent_effects_acknowledged=True,acknowledgment_not_technical_proof=True,operator_note=None)
            await asyncio.to_thread(exchange,tmp_path,{"operation":"ACKNOWLEDGE","confirmation":confirmation})
            assert manager.metadata().admission.execution_ready
            controls[0].storage.path.write_bytes(b"corrupt fixture")
            assert not manager.metadata().admission.execution_ready
    asyncio.run(scenario())
