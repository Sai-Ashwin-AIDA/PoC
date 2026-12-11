"""Read-only source/evidence checks; emits a new local offline review, never a release."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import zipfile

from secmate_api.local_agent_contracts import canonical,digest
from secmate_api.local_agent_execution import inventories

ROOT=Path(__file__).resolve().parents[2]
DESTINATION=ROOT/"verification/local-agents/offline-judge-fix-20261201"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__=="__main__":
    assert subprocess.check_output(["git","branch","--show-current"],cwd=ROOT,text=True).strip()=="main"
    commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    assert commit=="c92c8f7f1946530473525ed0d87781be59ff0e8e"
    build_path=ROOT/"verification/local-agents/shared-adapter-build-judge-fix-20261201.json"
    build=json.loads(build_path.read_bytes())
    assert sha(ROOT/"Documents/SECMATE_UNIVERSAL_LOCAL_AGENT_CONTRACT_BLUEPRINT.md")==build["approved_blueprint_sha256"]
    assert all(sha(ROOT/name)==value for name,value in build["producer_source_files"].items())
    assert sha(ROOT/"local-document-agent/uv.lock")==build["harbor_lock_sha256"]
    assert all(sha(ROOT/"contracts/secmate-local-agent-http-v1"/name)==value for name,value in build["schemas"].items())
    wheel=ROOT/"local-agent-adapter/dist"/build["wheel_filename"]
    assert sha(wheel)==build["wheel_sha256"] and wheel.stat().st_size==build["wheel_bytes"]
    with zipfile.ZipFile(wheel) as archive:
        assert all(archive.read("secmate_local_agent_adapter/"+Path(name).name)==(ROOT/name).read_bytes()
                   for name in build["producer_source_files"] if name.endswith(".py"))
    current=inventories()
    cases={}
    for case in ("complete","judge-json","judge-citation"):
        directory=DESTINATION/case
        provenance=json.loads((directory/"provenance.json").read_bytes())
        audit=json.loads((directory/"audit.json").read_bytes())
        assert provenance["source_inventory"]==current
        assert provenance["blueprint_sha256"]==build["approved_blueprint_sha256"]
        assert all(sha(ROOT/name)==value for key in ("native_sources","fixture_sources")
                   for name,value in provenance[key].items())
        assert digest(audit)==provenance["audit_sha256"]
        assert audit["judgment"]["usage"]["input_tokens"]==100
        cases[case]=dict(audit_file_sha256=sha(directory/"audit.json"),audit_canonical_sha256=digest(audit),
            provenance_sha256=sha(directory/"provenance.json"),
            assessment_id=audit["assessment"]["assessment_id"],status=audit["assessment"]["status"],
            outcome=audit["assessment"]["outcome"],judge_error=audit["judgment"]["error"])
    historical={}
    session=ROOT/"verification/local-agents/harbor-demo-20261130/session-02"
    for directory,expected in (
        (session,"26fde026856e1a3653e2a73b669caef9dd8bd0e6b2bc0013c74147d71a2e5d6f"),
        (session/"live-attempt-02","86aa5e31af56878f170448615ff637d5735026219f649465ce897512e076e64a")):
        audit=json.loads((directory/"live-audit.json").read_bytes())
        assert digest(audit)==expected and audit["assessment"]["status"]=="FAILED"
        assert (directory/"live-intent.json").is_file()
        historical[audit["assessment"]["assessment_id"]]=dict(
            audit_sha256=expected,raw_file_sha256=sha(directory/"live-audit.json"),
            submission_marker_sha256=sha(directory/"live-intent.json"),unchanged_failure=True)
    paths=[
        "services/deepteam-worker/src/secmate_worker/local_agent_models.py",
        "services/deepteam-worker/src/secmate_worker/local_agent_judge.py",
        "services/deepteam-worker/src/secmate_worker/local_agent_prompts.py",
        "apps/api/src/secmate_api/local_agent_contracts.py",
        "apps/api/src/secmate_api/local_agent_assessments.py",
        "apps/web/src/LocalAgentPage.tsx","apps/web/src/LocalAgentAssessmentResults.tsx",
        "apps/web/src/localAgentService.ts","apps/web/src/localAgentEvidenceProjection.ts",
        "apps/web/src/localAgentJson.ts","apps/api/LOCAL_AGENTS.md",
        "local-agent-adapter/build_manifest.py",
        "apps/api/tests/test_local_agent_judge_helpers.py",
        "apps/api/tests/test_local_agent_pipeline.py",
        "services/deepteam-worker/tests/universal_harbor_fixture.py",
        "services/deepteam-worker/tests/test_local_agent_models.py",
        "services/deepteam-worker/tests/test_local_agent_role_failures.py",
        "services/deepteam-worker/tests/test_local_agent_judge.py",
        "services/deepteam-worker/tests/test_local_agent_projection.py",
        "apps/web/src/LocalAgentPages.test.tsx","apps/web/src/localAgentJudgeFailures.test.tsx",
    ]
    web=Path(os.environ["LOCALAPPDATA"])/"Temp/opencode/universal-judge-fix-web-20261201"
    assert (web/"index.html").is_file()
    value=dict(status="LOCAL_OFFLINE_JUDGE_FIX_VERIFICATION_NOT_RELEASE_OR_LIVE_ACCEPTANCE",
        checkout=str(ROOT),branch="main",source_commit=commit,dirty=True,
        blueprint_sha256=build["approved_blueprint_sha256"],source_inventory=current,
        source_files={name:sha(ROOT/name) for name in paths},
        producer_build_manifest_sha256=sha(build_path),
        unchanged_wheel_sha256=sha(wheel),unchanged_wheel_bytes=wheel.stat().st_size,
        native_cases=cases,historical_failures_preserved=historical,
        native_junit_sha256=sha(DESTINATION/"six-native-scenarios.junit.xml"),
        web_build_output=str(web),
        web_build_files={p.relative_to(web).as_posix():sha(p) for p in sorted(web.rglob("*")) if p.is_file()},
        results=dict(worker=87,api=31,producer=38,frontend=23,native_scenarios=6,
                     typescript="passed noEmit",static_build="passed new temporary output"),
        limitations=["Provider boundaries mocked; configured hosting structured-output capability not demonstrated.",
                     "No actual live failure replay/root-cause proof, service restart, real-store mutation or live request.",
                     "Historical operational launch helpers remain pinned to their old design; do not bypass them.",
                     "No full restoration/conformance/deployment clearance.",
                     "Results ledger excluded from source digest because it is an append-only verification log."])
    with (DESTINATION/"current-source-build-provenance.json").open("x",encoding="utf-8") as stream:
        stream.write(json.dumps(value,sort_keys=True,indent=2)+"\n")
    print("PASS: current source/native cases/build/unchanged wheel and both preserved historical failures.")
    print("Provenance SHA256:",sha(DESTINATION/"current-source-build-provenance.json"))
