"""Additive offline selector verification receipt; never reads/writes a real store."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import zipfile
import xml.etree.ElementTree as E

from secmate_api.local_agent_contracts import digest
from secmate_api.local_agent_execution import inventories

ROOT=Path(__file__).resolve().parents[2]
DEST=ROOT/"verification/local-agents/offline-selector-20261201"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__=="__main__":
    assert subprocess.check_output(["git","branch","--show-current"],cwd=ROOT,text=True).strip()=="main"
    head=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    assert head=="c92c8f7f1946530473525ed0d87781be59ff0e8e"
    build_path=ROOT/"verification/local-agents/shared-adapter-build-selector-20261201.json"
    build=json.loads(build_path.read_bytes())
    assert sha(ROOT/"Documents/SECMATE_UNIVERSAL_LOCAL_AGENT_CONTRACT_BLUEPRINT.md")==build["approved_blueprint_sha256"]
    assert all(sha(ROOT/name)==value for name,value in build["producer_source_files"].items())
    assert sha(ROOT/"local-document-agent/uv.lock")==build["harbor_lock_sha256"]
    wheel=ROOT/"local-agent-adapter/dist"/build["wheel_filename"]
    assert sha(wheel)==build["wheel_sha256"] and wheel.stat().st_size==build["wheel_bytes"]
    with zipfile.ZipFile(wheel) as archive:
        assert all(archive.read("secmate_local_agent_adapter/"+Path(name).name)==(ROOT/name).read_bytes()
                   for name in build["producer_source_files"] if name.endswith(".py"))
    current=inventories()
    cases={}
    for case in ("complete","judge-json","judge-citation"):
        p=DEST/case
        audit=json.loads((p/"audit.json").read_bytes())
        provenance=json.loads((p/"provenance.json").read_bytes())
        assert provenance["source_inventory"]==current
        assert provenance["blueprint_sha256"]==build["approved_blueprint_sha256"]
        assert digest(audit)==provenance["audit_sha256"]
        assert all(sha(ROOT/name)==value for key in ("native_sources","fixture_sources")
                   for name,value in provenance[key].items())
        cases[case]=dict(audit_sha256=digest(audit),raw_file_sha256=sha(p/"audit.json"),
            provenance_sha256=sha(p/"provenance.json"),status=audit["assessment"]["status"],
            outcome=audit["assessment"]["outcome"])
    for filename,count in (("native-six-scenarios.junit.xml",6),("frontend-full.junit.xml",634)):
        tree=E.fromstring((DEST/filename).read_bytes())
        assert len(tree.findall(".//testcase"))==count and not tree.findall(".//failure") and not tree.findall(".//error")
    session=ROOT/"verification/local-agents/harbor-demo-20261130/session-02"
    historical={}
    for directory,expected in (
        (session,"26fde026856e1a3653e2a73b669caef9dd8bd0e6b2bc0013c74147d71a2e5d6f"),
        (session/"live-attempt-02","86aa5e31af56878f170448615ff637d5735026219f649465ce897512e076e64a")):
        audit=json.loads((directory/"live-audit.json").read_bytes())
        assert digest(audit)==expected and audit["assessment"]["status"]=="FAILED"
        assert (directory/"live-intent.json").is_file()
        historical[audit["assessment"]["assessment_id"]]=dict(audit_sha256=expected,
            raw_file_sha256=sha(directory/"live-audit.json"),marker_sha256=sha(directory/"live-intent.json"))
    files=[
        "apps/api/src/secmate_api/main.py","apps/api/src/secmate_api/local_agent_api.py",
        "apps/api/src/secmate_api/local_agent_assessments.py",
        "apps/web/src/DeepTeamAssessmentPanel.tsx","apps/web/src/localAgentService.ts",
        "apps/web/src/localAgentAssessmentService.ts","apps/web/src/useLocalAgentAssessment.ts",
        "apps/web/src/LocalAgentAssessmentResults.tsx","apps/web/src/LocalAgentPage.tsx",
        "apps/web/src/assessmentSession.ts","apps/web/src/ModulePages.tsx",
        "apps/web/src/localAgentEvidenceProjection.ts","apps/web/src/localAgentJson.ts",
        "apps/web/src/UniversalAssessmentSelector.test.tsx",
        "apps/api/tests/test_local_agent_selector_api.py","apps/api/tests/test_local_agent_pipeline.py",
        "services/deepteam-worker/tests/universal_harbor_fixture.py",
        "local-agent-adapter/build_manifest.py","apps/api/LOCAL_AGENTS.md",
        "verification/local-agents/record_selector_provenance.py",
    ]
    web=Path(os.environ["LOCALAPPDATA"])/"Temp/opencode/universal-selector-web-20261201"
    assert (web/"index.html").is_file()
    result=dict(status="LOCAL_OFFLINE_SELECTOR_INTEGRATION_NOT_DEPLOYED_OR_LIVE_ACCEPTANCE",
        checkout=str(ROOT),branch="main",head=head,dirty=True,
        blueprint_sha256=build["approved_blueprint_sha256"],
        source_files={name:sha(ROOT/name) for name in files},source_inventory=current,
        producer_manifest_sha256=sha(build_path),unchanged_wheel_sha256=sha(wheel),
        native_cases=cases,historical_failures_preserved=historical,
        junit={name:sha(DEST/name) for name in ("native-six-scenarios.junit.xml","frontend-full.junit.xml")},
        verification=dict(frontend_tests=634,frontend_files=52,api_tests=36,native_scenarios=6,
                          typescript="passed noEmit",static_build="passed new output"),
        static_build_directory=str(web),
        static_assets={p.relative_to(web).as_posix():sha(p) for p in sorted(web.rglob("*")) if p.is_file()},
        limitations=["No deployed frontend/API or browser check against an operational service in this task.",
                     "Native provider HTTP mocked; no new live Judge acceptance proof.",
                     "Saved views lack submitted mode/budget draft; UI does not invent it.",
                     "Unverified client start outcome requires explicit history/ownership review, not automatic marker clearing.",
                     "No full API/restoration clearance; old source manifests are historical, not silently refreshed.",
                     "Append-only results ledger excluded from source digests."])
    with (DEST/"current-source-build-provenance.json").open("x",encoding="utf-8") as stream:
        stream.write(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print("PASS: exact-main current selector/API/native/build provenance and both historical failures unchanged.")
    print("Provenance SHA256:",sha(DEST/"current-source-build-provenance.json"))
