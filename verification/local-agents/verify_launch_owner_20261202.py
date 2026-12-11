"""Read the current owner-SID challenge; never acknowledge or change startup state."""
import json
from pathlib import Path

from secmate_local_agent_adapter.artifacts import OwnerLocalState
from secmate_local_agent_adapter.contracts import digest
from secmate_local_agent_adapter.owner_channel import exchange

REPO = Path(__file__).resolve().parents[2]
HERE = REPO / "verification/local-agents/launch-fix-20261202"
preparation = json.loads((REPO / "verification/local-agents/harbor-demo-20261130/session-02/preparation.json").read_bytes())
state = OwnerLocalState.model_validate(exchange(preparation["owner_state_dir"], {"operation": "CHALLENGE"}))
saved = json.loads((HERE / "metadata-after-owner-ack.json").read_bytes())
assert state.agent_id == saved["metadata"]["agent_id"]
assert state.adapter_instance_id == saved["metadata"]["adapter_instance_id"]
assert state.confirmation is not None
assert state.confirmation.adapter_instance_id == state.adapter_instance_id
assert state.confirmation.configuration_generation_id == state.configuration_generation_id
assert state.confirmation.configuration_fingerprint == state.configuration_fingerprint
assert state.confirmation.binding_manifest_sha256 == saved["metadata"]["binding_manifest_sha256"]
assert state.confirmation.prior_execution_disposition == "STOPPED"
result = dict(kind="READ_ONLY_CURRENT_OWNER_SID_CHALLENGE_VERIFIED",
    agent_id=state.agent_id, adapter_instance_id=state.adapter_instance_id,
    confirmation_sha256=digest(state.confirmation), current_instance_configuration_match=True,
    acknowledgment_is_operator_assertion_not_technical_stop_proof=True)
with (HERE / "verified-owner-ack.json").open("x", encoding="utf-8") as stream:
    stream.write(json.dumps(result, indent=2) + "\n")
print(json.dumps(result, indent=2))
