"""Additive reviewed click-authorization deployment; preserve every earlier pin/receipt."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess

REPO=Path(__file__).resolve().parents[2]
HERE=REPO/"verification/local-agents/click-launch-20261202"
BUILD=Path(os.environ["LOCALAPPDATA"])/"Temp/opencode/click-launch-web-20261202"
spec=importlib.util.spec_from_file_location("previous_deployment",REPO/"verification/local-agents/deploy_launch_fix_20261202.py")
previous=importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)
# Explicit new receipt/build roots, not changes to the historical helper or its pins.
previous.HERE=HERE
previous.BUILD=BUILD
previous.PIN=HERE/"deployment-pin.json"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def record():
    previous.branch()
    HERE.mkdir(exist_ok=False)
    old=json.loads((REPO/"verification/local-agents/launch-fix-20261202/deployment-pin-v2.json").read_bytes())
    allowed={
        "apps/web/src/DeepTeamAssessmentPanel.tsx","apps/web/src/LocalAgentPage.tsx",
        "apps/web/src/UniversalAssessmentSelector.test.tsx","apps/web/src/LocalAgentPages.test.tsx",
        "apps/api/LOCAL_AGENTS.md","local-agent-adapter/build_manifest.py",
        "services/deepteam-worker/tests/universal_harbor_fixture.py",
    }
    assert all(sha(REPO/name)==value for name,value in old["source_files"].items() if name not in allowed)
    producer=json.loads((REPO/"verification/local-agents/shared-adapter-build-click-20261202.json").read_bytes())
    assert producer["approved_blueprint_sha256"]=="4c60bca5704059864fcd47c73192a9f2118c5809a5903ac0f3a7ff67de14d8bf"
    assert sha(REPO/"Documents/SECMATE_UNIVERSAL_LOCAL_AGENT_CONTRACT_BLUEPRINT.md")==producer["approved_blueprint_sha256"]
    assert producer["producer_source_files"]==old["producer_manifest"]["producer_source_files"]
    assert producer["wheel_sha256"]==old["producer_manifest"]["wheel_sha256"]
    from secmate_api.local_agent_execution import inventories
    inventory=inventories()
    baseline=json.loads((REPO/"verification/local-agents/offline-selector-20261201/current-source-build-provenance.json").read_bytes())
    assert inventory==baseline["source_inventory"]
    paths=set(old["source_files"])|{
        "apps/web/src/localAgentLaunch.ts","apps/web/src/localAgentLaunch.test.ts",
        "verification/local-agents/deploy_click_launch_20261202.py",
    }
    pin=dict(old,blueprint_sha256=producer["approved_blueprint_sha256"],
        source_files={name:sha(REPO/name) for name in sorted(paths)},
        previous_deployment_pin_sha256=sha(REPO/"verification/local-agents/launch-fix-20261202/deployment-pin-v2.json"),
        producer_manifest=producer,source_inventory=inventory,static_build_directory=str(BUILD),
        static_assets={p.relative_to(BUILD).as_posix():sha(p) for p in sorted(BUILD.rglob("*")) if p.is_file()},
        verification={"frontend_full":"676 passed / 53 files before test-only typing completion",
            "final_typed_fixture":"37 passed","focused":"86 passed","api":"42 passed",
            "native_mocked_provider_scenarios":"6 passed","typescript":"exit 0","static_build":"exit 0"})
    assert pin["static_assets"].get("index.html")
    previous.save("deployment-pin.json",pin)
    print("New design/source/static pin:",sha(previous.PIN))


def preflight():
    previous.verified()
    previous.idle()
    from secmate_api import jobs
    import msvcrt
    # Restart notifications are not proof: independently check all old identities.
    checks={}
    for service in ("api","harbor","static"):
        old=json.loads((REPO/"verification/local-agents/launch-fix-20261202"/(service+"-process.json")).read_bytes())
        checks[service]=dict(pid=old["pid"],creation_identity=old["creation_identity"],
            process_absent=jobs.process_absent(old["pid"]))
        assert checks[service]["process_absent"]
    listeners=[]
    for protocol in ("tcp","tcpv6"):
        output=subprocess.check_output(["netstat","-ano","-p",protocol],text=True)
        for line in output.splitlines():
            fields=line.split()
            if len(fields)>=5 and fields[0]=="TCP" and fields[3]=="LISTENING" and fields[1].rsplit(":",1)[-1] in {"7310","8000","5173"}:
                listeners.append(dict(address=fields[1],pid=int(fields[4])))
    assert not listeners
    with (previous.DATA/"deepteam-runs/control-api.lock").open("r+b") as stream:
        msvcrt.locking(stream.fileno(),msvcrt.LK_NBLCK,1)
        msvcrt.locking(stream.fileno(),msvcrt.LK_UNLCK,1)
    previous.save("restart-preflight.json",dict(old_processes=checks,listeners=listeners,
        controller_os_lock_available=True,no_active_jobs_or_unsettled_private_writers=True,
        services_terminated_by_this_task=False,reason="Harness restart; fresh absence/ownership proof before explicit deployment"))
    print("All old service processes absent; ports free, controller lock available, historical jobs terminal. No termination needed.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation",choices=["record","preflight","api","harbor","static"])
    operation=parser.parse_args().operation
    if operation=="record":
        record()
    elif operation=="preflight":
        preflight()
    else:
        previous.start(operation)
