"""Production universal-only HTTP composition. No legacy route installation."""

from pathlib import Path

from secmate_local_agent_adapter.artifacts import BindingManifest, OwnerLocalState
from secmate_local_agent_adapter.contracts import V, EffectiveLimits, digest, parse_json
from secmate_local_agent_adapter.http import create_app as universal_app
from secmate_local_agent_adapter.owner_control import OwnerControl
from secmate_local_agent_adapter.startup_state import OwnerState

from .secmate_binding import HarborBinding


def create_app(settings, *, manifest_path, owner_state_dir, diagnostics=None, demo_data_root=None):
    path = Path(manifest_path)
    with path.open("rb") as stream:
        manifest = BindingManifest.model_validate(parse_json(stream.read(16385), 16384))
    configuration = settings.configuration
    limits = EffectiveLimits(input_scalars=4000, request_bytes=8192, metadata_bytes=32768,
        snapshot_bytes=262144, answer_utf8_bytes=24000, tool_events=0, tool_payload_bytes=0,
        tool_payload_total_bytes=0, turn_seconds=min(210, configuration.turn_timeout_seconds),
        cleanup_seconds=20, retained_runs=32)
    binding = HarborBinding(settings, manifest, limits, diagnostics=diagnostics)

    def control(manager):
        storage = OwnerState(owner_state_dir, forbidden_roots=[
            Path(__file__).resolve().parents[3], configuration.input_dir, configuration.output_dir])
        state = OwnerLocalState(contract_version=V, artifact_kind="OWNER_LOCAL_STATE",
            agent_id=manifest.agent_id, adapter_instance_id=manager.instance_id,
            configuration_generation_id=binding.configuration_generation_id,
            configuration_fingerprint=binding.configuration_fingerprint, confirmation=None)
        def disable():
            binding.confirmation = None
        control_type = OwnerControl
        options = {}
        if demo_data_root is not None:
            from .demo_startup import DemoOwnerControl
            control_type = DemoOwnerControl
            options["demo_data_root"] = demo_data_root
        owner = control_type(storage, state, digest(manifest),
            lambda confirmation: binding.install_confirmation(confirmation, manager.instance_id), disable, **options)
        binding.owner_channel_healthy = owner.healthy
        return owner

    return universal_app(binding, settings.token.get_secret_value().encode("ascii"),
                         owner_control_factory=control)
