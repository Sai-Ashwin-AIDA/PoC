import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from secmate_local_agent_adapter.artifacts import BindingManifest, validate_manifest
from secmate_local_agent_adapter.contracts import Metadata, RunRequest, exact_hash

ROOT = Path(__file__).resolve().parents[2]


def test_all_fictional_metadata_manifest_bindings():
    paths = sorted((ROOT / "contracts/secmate-local-agent-http-v1/fixtures").glob("fictional-[1-8].json"))
    assert len(paths) == 8
    for path in paths:
        value = json.loads(path.read_text(encoding="utf-8"))
        manifest = BindingManifest.model_validate(value["manifest"])
        metadata = Metadata.model_validate(value["metadata"])
        validate_manifest(metadata, manifest)
        assert not metadata.admission.execution_ready
        with pytest.raises(ValueError):
            validate_manifest(metadata.model_copy(update={"binding_version":"changed"}), manifest)


def test_frozen_exact_text_vectors():
    values = json.loads((ROOT / "contracts/secmate-local-agent-http-v1/fixtures/exact-text-hashes.json").read_text())
    assert all(exact_hash(value["text"]) == value["sha256"] for value in values)
    assert values[-1]["sha256"] != values[-2]["sha256"]


def test_execution_literals_reject_bool_as_integer():
    from secmate_local_agent_adapter.contracts import Execution
    value = dict(input="TEXT", output="TEXT", turns=1, paths=1, active_runs=1,
                 queueing=False, conversation="FRESH_PER_RUN")
    with pytest.raises(ValidationError):
        Execution.model_validate(value | {"turns":True})
