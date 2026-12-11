"""Explicit metadata-only check and public readback; no start, credential output or inference."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sqlite3

import httpx

REPO = Path(__file__).resolve().parents[2]
HERE = REPO / "verification/local-agents/launch-fix-20261202"
IDENTIFIER = "981983bb-e043-45b9-b975-d8e8b14b252a"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("label")
    parser.add_argument("--explicit-metadata-check", action="store_true")
    args = parser.parse_args()
    assert args.label.replace("-", "").isalnum()
    trace = []
    with httpx.Client(trust_env=False, follow_redirects=False, timeout=10) as client:
        def request(method, path):
            response = client.request(method, "http://127.0.0.1:5173/api/v1" + path,
                headers={"Origin": "http://127.0.0.1:5173", "X-SecMate-Local-Run": "confirmed",
                    "Accept": "application/json", "Accept-Encoding": "identity"})
            trace.append(dict(method=method, path="/api/v1" + path, status=response.status_code))
            return response
        if args.explicit_metadata_check:
            checked = request("POST", "/local-agent-registrations/" + IDENTIFIER + "/connection-check")
            assert checked.status_code == 200
        saved_response = request("GET", "/local-agent-registrations/" + IDENTIFIER)
        assert saved_response.status_code == 200
        saved = saved_response.json()
        reviewed = request("GET", "/local-agent-registrations/" + IDENTIFIER + "/assessment-spec")
        legacy = request("GET", "/connected-assessments/connected-assessment-c01af8cb-3592-456d-8fd4-4f9c7e8cbdb7")
        pin = json.loads((HERE / "deployment-pin-v2.json").read_bytes())
        asset_checks = {}
        for name, expected in pin["static_assets"].items():
            response = client.get("http://127.0.0.1:5173/" + name)
            asset_checks[name] = response.status_code == 200 and hashlib.sha256(response.content).hexdigest() == expected
        assert all(asset_checks.values())
    metadata = saved["metadata"]
    result = dict(checked_utc=datetime.now(timezone.utc).isoformat(), registration_id=saved["id"],
        connection_revision=saved["connection_revision"], protocol=saved["protocol"],
        connection_status=saved["connection_status"], connection_error=saved["connection_error"],
        credential_state=saved["credential_state"], owner_approval=saved["owner_approval"],
        assessment_ready=saved["assessment_ready"], requests=trace,
        served_asset_hashes_match_pin=asset_checks, metadata=None,
        legacy_requested_run_status=legacy.status_code, reviewed_spec_status=reviewed.status_code)
    if reviewed.status_code == 200:
        spec = reviewed.json()
        result["reviewed_spec"] = {key: spec[key] for key in
            ("assessment_spec_sha256", "binding_manifest_sha256", "execution")}
        result["reviewed_spec"]["selection"] = {key: spec["assessment_spec"][key] for key in
            ("attack_profile_id", "risk_profile_id", "required_channels")}
    else:
        result["reviewed_spec_error"] = reviewed.json()["error"]["code"]
    if metadata:
        result["metadata"] = {key: metadata[key] for key in
            ("agent_id", "adapter_instance_id", "binding_manifest_sha256", "readiness", "admission")}
    with (HERE / (args.label + ".json")).open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(result, sort_keys=True, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
