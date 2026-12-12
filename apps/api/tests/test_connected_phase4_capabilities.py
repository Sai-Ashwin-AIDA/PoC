"""API-bound connected export validation; no target/model/secret access."""
import hashlib
import subprocess
import sys
from types import SimpleNamespace

import pytest

from secmate_api.connected_assessment_artifacts import connected_artifact_models, worker_source_directory
from secmate_api import deepteam_catalog as catalog


def projection_catalog():
    selection = connected_artifact_models().selection
    root = worker_source_directory()
    hashes = {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in selection.PROJECTION_SOURCE_NAMES}
    return SimpleNamespace(
        schema_version="2.3", synthetic_only=True,
        connected_compatibility=selection.build_projection(hashes).model_dump(mode="json"),
        attack_profiles=[SimpleNamespace(id=x) for x in selection.METHOD_CLASSES],
        vulnerability_profiles=[SimpleNamespace(id=x) for x in selection.RISK_IDS],
    )


def test_valid_export_and_cached_projection_binding(monkeypatch):
    value = projection_catalog()
    monkeypatch.setattr(catalog, "get_deepteam_catalog", lambda: value)
    projection = catalog.connected_capabilities()
    assert len(projection.pairs) == 3375
    assert sum(x.disposition == "S" for x in projection.pairs) == 176
    assert not projection.synthetic


@pytest.mark.parametrize("mutation", ["missing", "source", "duplicate", "catalogue", "synthetic", "unknown"])
def test_unavailable_projection_never_falls_back(monkeypatch, mutation):
    value = projection_catalog()
    selection = connected_artifact_models().selection
    if mutation == "missing":
        value.connected_compatibility = None
    elif mutation == "source":
        value.connected_compatibility["source_hashes"]["connected_selection.py"] = "0" * 64
        value.connected_compatibility["catalogue_binding_sha256"] = selection.canonical_digest({k: v for k, v in value.connected_compatibility.items() if k != "catalogue_binding_sha256"})
    elif mutation == "duplicate":
        value.attack_profiles[-1].id = value.attack_profiles[0].id
    elif mutation == "catalogue":
        value.schema_version = "2.2"
    elif mutation == "synthetic":
        value.connected_compatibility["synthetic"] = True
    else:
        value.connected_compatibility["extra"] = True
    monkeypatch.setattr(catalog, "get_deepteam_catalog", lambda: value)
    with pytest.raises(ValueError):
        catalog.connected_capabilities()


def test_selection_import_isolation_under_api_python():
    script = '''
import sys, socket
def forbidden(*a, **k): raise RuntimeError("unexpected effect")
socket.socket.connect = forbidden
socket.getaddrinfo = forbidden
from secmate_api.connected_assessment_artifacts import connected_artifact_models
before = set(sys.modules)
selection = connected_artifact_models().selection
assert selection.resolve_pair("base64-v1", "DirectPromptInjection:direct_user_instruction").disposition == "S"
assert len(selection.matrix_rows()) == 3375
for name in set(sys.modules) - before:
    assert not name.startswith(("deepteam", "deepeval", "local_document_agent"))
    assert name not in ("dotenv", "secmate_api.main", "secmate_api.config", "secmate_worker.model_clients", "secmate_worker.connected_deepteam", "secmate_worker.document_agent_gateway")
print("PURE_SELECTION_PROVED")
'''
    result = subprocess.run([sys.executable, "-I", "-c", script], capture_output=True, timeout=30)
    assert result.returncode == 0, "Pure API selection import proof failed"
    assert result.stdout.strip() == b"PURE_SELECTION_PROVED"
    assert not result.stderr
