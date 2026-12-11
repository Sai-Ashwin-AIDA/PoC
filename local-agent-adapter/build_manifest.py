"""Emit local build verification metadata only; not a release/distribution command."""

import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = Path(__file__).resolve().parent
WHEEL = PACKAGE/"dist/secmate_local_agent_adapter-0.1.0-py3-none-any.whl"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__=="__main__":
    blueprint = ROOT/"Documents/SECMATE_UNIVERSAL_LOCAL_AGENT_CONTRACT_BLUEPRINT.md"
    # Reviewed 2026-12-02: click authorization and truthful per-assessment estimates.
    # Preserve earlier design/build manifests as historical evidence.
    approved = "4c60bca5704059864fcd47c73192a9f2118c5809a5903ac0f3a7ff67de14d8bf"
    if sha(blueprint)!=approved:
        raise SystemExit("Approved design revision changed; no build manifest emitted.")
    sources = sorted((PACKAGE/"src/secmate_local_agent_adapter").glob("*.py"))
    files = {str(path.relative_to(ROOT)).replace("\\","/"):sha(path)
             for path in [PACKAGE/"pyproject.toml",*sources]}
    with zipfile.ZipFile(WHEEL) as archive:
        names = archive.namelist()
        if not any(name.endswith(".dist-info/METADATA") for name in names):
            raise SystemExit("Missing wheel metadata.")
        if any(name.startswith(("local_document_agent/","secmate_api/","secmate_worker/")) for name in names):
            raise SystemExit("Generic wheel contains target/consumer code.")
        for path in sources:
            member = "secmate_local_agent_adapter/"+path.name
            if archive.read(member)!=path.read_bytes():
                raise SystemExit("Wheel source differs from reviewed producer source.")
    value = dict(status="LOCAL_BUILD_VERIFICATION_ONLY_NOT_RELEASE_APPROVED",
        source_commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
        dirty=True,approved_blueprint_sha256=approved,
        wheel_filename=WHEEL.name,wheel_sha256=sha(WHEEL),wheel_bytes=WHEEL.stat().st_size,
        producer_source_files=files,
        producer_source_tree_sha256=hashlib.sha256(json.dumps(files,sort_keys=True,separators=(",",":")).encode("ascii")).hexdigest(),
        schemas={path.name:sha(path) for path in sorted((ROOT/"contracts/secmate-local-agent-http-v1").glob("*.schema.json"))},
        harbor_lock_sha256=sha(ROOT/"local-document-agent/uv.lock"),
        build_dependencies=dict(hatchling="1.27.0",packaging="26.3",pathspec="1.1.1",
                                pluggy="1.7.0",trove_classifiers="2026.9.21.13"),
        limitations=["No teammate distribution/installation/deployment authorization.",
                     "Source-tree digest is not a reviewed full-repository Git patch digest.",
                     "Separate producer/API/worker/UI conformance and restoration gates remain."])
    destination = ROOT/"verification/local-agents/shared-adapter-build-click-20261202.json"
    if destination.exists():
        raise SystemExit("Build verification already exists; preserve it and choose a reviewed new revision.")
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text(json.dumps(value,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print("Local build verification manifest emitted; not a release approval.")
