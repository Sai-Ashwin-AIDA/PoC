import json
from pathlib import Path
import subprocess
import sys

import pytest

from secmate_api.connected_assessment_artifacts import (
    ArtifactImportError, connected_artifact_models, pure_source_hashes,
)


def test_pure_artifact_import_boundary_under_actual_api_interpreter():
    script = """
import json, socket, sys
def denied(*args, **kwargs):
    raise RuntimeError("Network forbidden in pure DTO import proof.")
socket.socket.connect = denied
socket.socket.sendto = denied
socket.getaddrinfo = denied
from secmate_api.connected_assessment_artifacts import connected_artifact_models, pure_source_hashes
before = set(sys.modules)
models = connected_artifact_models(pure_source_hashes())
assert models.document_spec().target_profile_id == "secmate.connected-document-agent.http-v1"
assert models.TargetInput.model_fields["schema_version"].is_required()
assert models.JudgeResult.model_fields["provider_attempts"].is_required()
for name in set(sys.modules) - before:
    assert not name.startswith(("deepteam", "deepeval", "local_document_agent"))
    assert name not in ("dotenv", "secmate_api.main", "secmate_api.config",
        "secmate_worker.model_clients", "secmate_worker.model_adapters", "secmate_worker.document_agent_gateway")
print("PURE_CONNECTED_DTO_IMPORT_PROVED")
"""
    process = subprocess.run(
        [sys.executable, "-I", "-c", script], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        timeout=30, check=False,
    )
    assert process.returncode == 0, "API pure connected DTO import-isolation proof failed."
    assert process.stdout.strip() == b"PURE_CONNECTED_DTO_IMPORT_PROVED"
    assert not process.stderr


def test_pure_dto_hash_drift_rejected_before_loading():
    hashes = pure_source_hashes()
    hashes["connected_assessment.py"] = "0" * 64
    with pytest.raises(ArtifactImportError):
        connected_artifact_models(hashes)


def test_api_can_validate_public_worker_shape_without_loading_providers():
    models = connected_artifact_models(pure_source_hashes())
    spec = models.document_spec().model_dump(mode="json")
    assert spec["vulnerability_profile_id"] == "DirectPromptInjection:direct_user_instruction"
    assert "connection_token" not in json.dumps(models.TargetResult.model_json_schema())
    assert "ciphertext" not in json.dumps(models.JudgeInput.model_json_schema())
