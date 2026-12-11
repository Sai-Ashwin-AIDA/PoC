"""Explicit local-demo startup policy, not a human acknowledgment or a run retry."""

import json
from pathlib import Path
import sqlite3

from secmate_local_agent_adapter.artifacts import StartupConfirmation
from secmate_local_agent_adapter.contracts import V
from secmate_local_agent_adapter.lifecycle import now
from secmate_local_agent_adapter.owner_control import OwnerControl


def require_settled_demo(data_root):
    """Do not turn a crashed/uncertain assessment into demo restart permission."""
    root = Path(data_root).resolve(strict=True)
    jobs = root / "deepteam-runs/jobs.sqlite3"
    assessments = root / "local-agent-assessments/assessments.sqlite3"
    if (root / "deepteam-runs/active-run.lock").exists():
        raise ValueError("An assessment is active; demo startup remains disabled.")
    for path, query in (
        (jobs, "SELECT payload FROM jobs"),
        (assessments, "SELECT view_json FROM assessments"),
    ):
        # This launcher is for the already configured demo, not onboarding.
        with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1) as db:
            db.execute("PRAGMA query_only=ON")
            for (raw,) in db.execute(query):
                value = json.loads(raw)
                terminal = {"SUCCEEDED", "FAILED", "CANCELLED", "ABORTED"} if path == jobs else {
                    "COMPLETED", "FAILED", "CANCELLED"}
                if (value.get("state" if path == jobs else "status") not in terminal
                    or value.get("requires_explicit_resolution")
                    or value.get("private_writer_unsettled")
                    or value.get("remote_disposition") == "UNKNOWN"):
                    raise ValueError("Prior assessment ownership is unresolved; demo startup remains disabled.")


class DemoOwnerControl(OwnerControl):
    """Owner-authorized demo policy replaces the interactive startup ceremony.

    Keeps the exclusive agent lifetime lock and current-instance binding. Never
    labels the record as a human CLI acknowledgment or resets persistent effects.
    """

    def __init__(self, *args, demo_data_root, **kwargs):
        super().__init__(*args, **kwargs)
        self.demo_data_root = demo_data_root

    async def start(self):
        await super().start()
        try:
            require_settled_demo(self.demo_data_root)
            confirmation = StartupConfirmation(
                contract_version=V, artifact_kind="STARTUP_CONFIRMATION",
                agent_id=self.state.agent_id, adapter_instance_id=self.state.adapter_instance_id,
                binding_manifest_sha256=self.manifest_hash,
                configuration_fingerprint=self.state.configuration_fingerprint,
                configuration_generation_id=self.state.configuration_generation_id,
                confirmed_at=now(), owner_ref="local-demo-startup-policy",
                prior_execution_disposition="STOPPED", isolation_summary=None,
                persistent_effects_acknowledged=True, acknowledgment_not_technical_proof=True,
                operator_note="Automatic local-demo policy explicitly authorized by the operator. "
                    "Not an interactive human acknowledgment. Prior assessment records were settled; "
                    "exclusive agent lifetime lock acquired. Existing persistent effects are retained.")
            await self.apply({"operation": "ACKNOWLEDGE", "confirmation": confirmation.model_dump(mode="json")})
        except BaseException:
            await self.close()
            raise
