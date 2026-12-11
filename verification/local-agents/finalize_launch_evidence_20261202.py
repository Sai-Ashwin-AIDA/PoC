"""Read-only final runtime/hash/history checks plus additive nonsecret receipts."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import xml.etree.ElementTree as E

import httpx
from secmate_api import jobs
from secmate_api.local_agent_contracts import canonical

REPO = Path(__file__).resolve().parents[2]
HERE = REPO / "verification/local-agents/launch-fix-20261202"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("deployment", REPO / "verification/local-agents/deploy_launch_fix_20261202.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    pin = module.verified()
    module.idle()
    process_checks = {}
    for service in ("api", "harbor", "static"):
        receipt = json.loads((HERE / (service + "-process.json")).read_bytes())
        process_checks[service] = jobs.process_identity(receipt["pid"]) == receipt["creation_identity"]
    assert all(process_checks.values())
    historical = {}
    with httpx.Client(trust_env=False, follow_redirects=False, timeout=10) as client:
        for identifier, expected in pin["historical_failures_preserved"].items():
            response = client.get("http://127.0.0.1:5173/api/v1/local-agent-assessments/" + identifier + "/audit")
            assert response.status_code == 200
            audit = response.json()
            observed = hashlib.sha256(canonical(audit)).hexdigest()
            historical[identifier] = dict(status=audit["assessment"]["status"],
                outcome=audit["assessment"]["outcome"], audit_sha256=observed,
                matches_original=observed == expected["audit_sha256"])
    assert all(value["status"] == "FAILED" and value["matches_original"] for value in historical.values())
    for directory in (REPO / "verification/local-agents/harbor-demo-20261130/session-02",
        REPO / "verification/local-agents/harbor-demo-20261130/session-02/live-attempt-02"):
        audit = json.loads((directory / "live-audit.json").read_bytes())
        expected = pin["historical_failures_preserved"][audit["assessment"]["assessment_id"]]
        assert sha(directory / "live-audit.json") == expected["raw_file_sha256"]
        assert sha(directory / "live-intent.json") == expected["marker_sha256"]
    tests = {}
    temp = Path(os.environ["LOCALAPPDATA"]) / "Temp/opencode"
    for source, destination in (("launch-fix-web-20261202.junit.xml", "frontend-initial-failure.junit.xml"),
        ("launch-fix-web-20261202-final.junit.xml", "frontend-final.junit.xml")):
        path = temp / source
        tree = E.fromstring(path.read_bytes())
        tests[destination] = dict(cases=len(tree.findall(".//testcase")),
            failures=len(tree.findall(".//failure")), errors=len(tree.findall(".//error")))
        with (HERE / destination).open("xb") as stream:
            stream.write(path.read_bytes())
    result = dict(status="VERIFIED_CURRENT_LOOPBACK_LAUNCH_UI_READY_NO_ASSESSMENT_STARTED",
        deployment_pin_sha256=sha(HERE / "deployment-pin-v2.json"),
        source_files_match_pin=True, static_files_match_pin=True,
        process_creation_identities_match=process_checks,
        no_active_jobs_unknown_resolutions_or_unsettled_private_writers=True,
        preserved_original_live_failures=historical, frontend_evidence=tests,
        verification_helpers={p.name: sha(p) for p in sorted((REPO / "verification/local-agents").glob("*launch*20261202.py"))},
        service_and_browser_evidence={p.name: sha(p) for p in sorted(HERE.iterdir())
            if p.is_file() and p.suffix in {".json", ".png", ".xml", ".txt"}})
    with (HERE / "final-verification.json").open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(result, sort_keys=True, indent=2) + "\n")
    print(json.dumps({key: result[key] for key in ("status", "deployment_pin_sha256",
        "process_creation_identities_match", "preserved_original_live_failures", "frontend_evidence")}, indent=2))
    print("Final verification SHA256:", sha(HERE / "final-verification.json"))
