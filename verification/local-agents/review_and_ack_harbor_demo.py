"""Real interactive owner review and startup acknowledgment; never supplies their answers."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO=Path(__file__).resolve().parents[2]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session",type=Path,required=True)
    directory=parser.parse_args().session.resolve(strict=True)
    if not sys.stdin.isatty():
        raise SystemExit("Use a real local interactive terminal. No redirected owner confirmations.")
    assert directory.is_relative_to(REPO/"verification/local-agents/harbor-demo-20261130")
    preparation=json.loads((directory/"preparation.json").read_bytes())
    binding=json.loads((directory/"registration-binding.json").read_bytes())
    stop=json.loads((directory/"api-stop-before-owner-review.json").read_bytes())
    assert stop["status"]=="OWNED_IDLE_API_EXIT_PROVEN_CONTROLLER_LOCK_AVAILABLE"
    assert stop["active_jobs_after"]==0
    for name in ("manifest","spec"):
        assert hashlib.sha256((directory/(name+".json")).read_bytes()).hexdigest()==binding[name+"_sha256"]
    print("Registration:",binding["registration_id"],"revision",binding["connection_revision"])
    print("Agent:",binding["agent_id"],"Instance:",binding["adapter_instance_id"])
    print("Manifest:",binding["manifest_sha256"])
    print("Spec:",binding["spec_sha256"])
    print("Scope: verified fictional documents, BASIC gaps, confined read/create. No inference in this script.")
    print("First: type CONFIRM at the trusted stopped-API review prompt only if you approve these declarations.",flush=True)
    result=subprocess.run([str(REPO/"apps/api/.venv/Scripts/python.exe"),"-I","-m",
        "secmate_api.local_agent_owner_cli","--data-root",preparation["data_root"],"review",
        "--registration-id",binding["registration_id"],"--revision",str(binding["connection_revision"]),
        "--manifest",str(directory/"manifest.json"),"--spec",str(directory/"spec.json"),
        "--policy-sha256",binding["policy_sha256"]])
    if result.returncode:
        print("Owner review did not complete. Startup acknowledgment was NOT attempted. Report status; do not retry automatically.")
        return result.returncode
    print("Second: startup acknowledgment is your assertion, not technical proof or an UNKNOWN bypass.",flush=True)
    print("Type ACKNOWLEDGE only after confirming prior execution is stopped and persistent effects are understood.",flush=True)
    result=subprocess.run([str(REPO/"local-document-agent/.venv/Scripts/python.exe"),"-I","-m",
        "secmate_local_agent_adapter.owner_cli","--owner-state-dir",preparation["owner_state_dir"],
        "acknowledge","--disposition","STOPPED","--owner-ref",preparation["owner_ref"]])
    if result.returncode:
        print("Startup acknowledgment did not complete. Review may already be recorded; report status without automatic retry.")
        return result.returncode
    print("Owner review and startup acknowledgment commands completed. No assessment or inference performed.")
    print("Report completion; actual review/state, API restart, final metadata and readiness must still be verified.")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
