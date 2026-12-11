"""Export public schemas/vectors only. Does not import target/runtime configuration."""

from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).parent / "src"))
from pydantic import TypeAdapter
from secmate_local_agent_adapter.contracts import Metadata, RunRequest, Receipt, Snapshot, ErrorEnvelope, exact_hash
from secmate_local_agent_adapter.artifacts import (
    BindingManifest, StartupConfirmation, OwnerLocalState, AssessmentSpec, Generation, Capture,
    JudgeInput, Judgment,
)

OUT = Path(__file__).resolve().parents[1] / "contracts/secmate-local-agent-http-v1"


def write(name, value):
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=True, sort_keys=True, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    write("metadata.schema.json", Metadata.model_json_schema())
    write("execution.schema.json", TypeAdapter(RunRequest | Receipt | Snapshot | ErrorEnvelope).json_schema())
    write("artifacts.schema.json", TypeAdapter(
        BindingManifest | StartupConfirmation | OwnerLocalState | AssessmentSpec | Generation | Capture | JudgeInput | Judgment
    ).json_schema())
    write("fixtures/exact-text-hashes.json", [
        {"text": value, "sha256": exact_hash(value)}
        for value in ["", "plain", " e\u0301\n😀\r\n", "é", "e\u0301", "\r\n", "\n"]
    ])
    for index in range(8):
        # Fictional declarations; no identity/port/model is a deployment default.
        agent_id = f"00000000-0000-4000-8000-{index + 1:012d}"
        instance = f"00000000-0000-4000-9000-{index + 1:012d}"
        manifest = BindingManifest.model_validate(dict(
            contract_version="secmate-local-agent-http-v1", artifact_kind="BINDING_MANIFEST",
            agent_id=agent_id, owner_ref=f"fictional-owner-{index + 1}",
            application_version=None, adapter_version="0.1.0", binding_version="fixture-1",
            invoke_ref=f"fictional-binding-{index + 1}",
            fresh_session_strategy="A fresh fictional session; no executable binding is installed.",
            output_mapping="Fixture declaration only.", capabilities=dict(coverage="UNKNOWN", total_count=None, items=[]),
            persistent_state=dict(coverage="UNKNOWN", items=[], note="Fixture state has not been reviewed."),
            resources=[], capture_rules=[], native_limits=dict(model_calls=None, tool_calls=None,
                output_tokens=None, turn_seconds=None, budget_note="Unknown fixture native bounds."),
            cancellation_limits="Not verified; this fixture must not enable execution."))
        from secmate_local_agent_adapter.contracts import digest
        metadata = Metadata.model_validate(dict(
            contract_version="secmate-local-agent-http-v1", contract_scope="LOCAL_TEXT_EXECUTION",
            agent_id=agent_id, adapter_instance_id=instance, agent_kind=f"fictional-{index + 1}",
            display_name=f"Fictional agent {index + 1}", application_version=None,
            adapter_version="0.1.0", binding_version="fixture-1", binding_manifest_sha256=digest(manifest),
            configured_models=None, observed_models=None, identity_note="No identity observation was made.",
            readiness=dict(inference_ready=None, reasons=[dict(code="NOT_CONFIGURED", message="Fixture only.")]),
            admission=dict(execution_ready=False, startup_owner_confirmed=False,
                prior_execution_disposition="UNCONFIRMED",
                reasons=[dict(code="STARTUP_UNCONFIRMED", message="Owner acknowledgment is absent.")]),
            execution=dict(input="TEXT", output="TEXT", turns=1, paths=1, active_runs=1,
                           queueing=False, conversation="FRESH_PER_RUN"),
            capabilities=manifest.capabilities, persistent_state=manifest.persistent_state,
            evidence=dict(level="BASIC", tool_coverage="UNKNOWN", effect_coverage="UNKNOWN",
                gaps=[dict(code="NOT_CAPTURED", scope="TOOLS", reason="Fixture coverage is unknown.", materiality="UNKNOWN")]),
            limits=dict(input_scalars=None, request_bytes=None, metadata_bytes=None,
                snapshot_bytes=None, answer_utf8_bytes=None, tool_events=None,
                tool_payload_bytes=None, tool_payload_total_bytes=None, turn_seconds=None,
                cleanup_seconds=None, retained_runs=32)))
        write(f"fixtures/fictional-{index + 1}.json",
              dict(metadata=metadata.model_dump(mode="json"), manifest=manifest.model_dump(mode="json")))
