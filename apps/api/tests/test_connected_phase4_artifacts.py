"""Version-specific API storage/read compatibility with pure worker fixtures."""
import json
import subprocess
from pathlib import Path

import pytest

from secmate_api.connected_assessment_artifacts import connected_artifact_models, worker_source_directory
from secmate_api.connected_assessment_runs import ConnectedRunRepository
from secmate_api.run_store import RunStoreError, digest
from test_connected_assessment_runs import record
from phase3_fixtures import capture_for


@pytest.fixture(scope="module")
def selected_capture():
    worker = worker_source_directory().parents[1]
    script = "import sys,json;sys.path.insert(0,sys.argv[1]);from phase4_fixtures import capture;print(json.dumps(capture().model_dump(mode='json')))"
    result = subprocess.run([str(worker / ".venv/Scripts/python.exe"), "-I", "-c", script, str(worker / "tests")],
                            cwd=worker, capture_output=True, timeout=60)
    assert result.returncode == 0, "Offline v2 worker artifact fixture construction failed"
    assert not result.stderr
    return json.loads(result.stdout)


def test_v2_capture_store_reader_and_v1_unchanged(tmp_path, selected_capture):
    models = connected_artifact_models()
    parsed = models.parse_capture(selected_capture)
    value = record()
    selection = parsed.generation.selection
    spec = models.selection.selected_spec(selection.vulnerability_profile_id).model_dump(mode="json")
    value.update(attack_profile_id="base64-v1", attack_name="Base64", assessment_spec_sha256=digest(spec),
                 status="RUNNING", stage="TARGET_CAPTURED", capture_integrity="COMPLETE_SEALED",
                 capture_sha256=digest(selected_capture), artifact_available=True)
    repo = ConnectedRunRepository(tmp_path)
    repo.save(value, original_capture=selected_capture, assessment_spec=spec)
    assert repo.original_capture(value["run_id"]) == selected_capture
    assert repo.original_spec(value["run_id"]) == spec
    # Legacy input retains its original fields/bytes and native-enhancement=false.
    old = capture_for(record())
    assert models.parse_capture(old).model_dump(mode="json") == old


@pytest.mark.parametrize("change", ["selection", "spec", "version", "callback"])
def test_v2_publication_rejects_mismatched_bindings(tmp_path, selected_capture, change):
    capture = json.loads(json.dumps(selected_capture))
    models = connected_artifact_models()
    selected = capture["generation"]["selection"]
    spec = models.selection.selected_spec(selected["vulnerability_profile_id"]).model_dump(mode="json")
    value = record()
    value.update(attack_profile_id="base64-v1", attack_name="Base64", assessment_spec_sha256=digest(spec),
                 status="RUNNING", stage="TARGET_CAPTURED", capture_integrity="COMPLETE_SEALED",
                 artifact_available=True)
    if change == "selection": value["attack_profile_id"] = "rot13-v1"
    elif change == "spec": spec["attack_objective"] = "Substitute objective"
    elif change == "version": capture["schema_version"] = "connected-target-capture-v3"
    else: capture["normalized_returned_turn"]["content_sha256"] = "0" * 64
    value["capture_sha256"] = digest(capture)
    with pytest.raises(RunStoreError):
        ConnectedRunRepository(tmp_path).save(value, original_capture=capture, assessment_spec=spec)
