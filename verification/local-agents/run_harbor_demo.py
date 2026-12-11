"""Verified local Harbor launcher; production universal-only CLI, no auto acknowledgment."""
import ctypes
from ctypes import wintypes as W
import hashlib
import json
import os
from pathlib import Path
import zipfile
import argparse

REPO=Path(__file__).resolve().parents[2]
HERE=REPO/"verification/local-agents/harbor-demo-20261130"


def main():
    global HERE
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session",type=Path,default=HERE)
    args=parser.parse_args()
    HERE=args.session.resolve(strict=True)
    assert HERE.is_relative_to(REPO/"verification/local-agents/harbor-demo-20261130")
    from secmate_local_agent_adapter.contracts import parse_json,digest
    from local_document_agent.http_cli import main as cli
    preparation=json.loads((HERE/"preparation.json").read_bytes())
    build=json.loads((REPO/"verification/local-agents/shared-adapter-build-budget-amendment.json").read_bytes())
    blueprint=REPO/"Documents/SECMATE_UNIVERSAL_LOCAL_AGENT_CONTRACT_BLUEPRINT.md"
    assert hashlib.sha256(blueprint.read_bytes()).hexdigest()==build["approved_blueprint_sha256"]
    wheel=REPO/"local-agent-adapter/dist"/build["wheel_filename"]
    assert hashlib.sha256(wheel.read_bytes()).hexdigest()==build["wheel_sha256"]
    import secmate_local_agent_adapter
    installed=Path(secmate_local_agent_adapter.__file__).parent
    for name,expected in build["producer_source_files"].items():
        assert hashlib.sha256((REPO/name).read_bytes()).hexdigest()==expected
        if name.endswith(".py"):
            assert hashlib.sha256((installed/Path(name).name).read_bytes()).hexdigest()==expected
    for kind in ("manifest","spec"):
        assert digest(parse_json((HERE/(kind+".json")).read_bytes(),32768))==preparation[kind+"_sha256"]
    native=json.loads((REPO/"verification/local-agents/offline-native-20261130-final/provenance.json").read_bytes())
    assert all(hashlib.sha256((REPO/name).read_bytes()).hexdigest()==sha for name,sha in native["native_sources"].items())
    k=ctypes.WinDLL("kernel32",use_last_error=True)
    k.GetCurrentProcess.restype=W.HANDLE
    k.GetProcessTimes.argtypes=[W.HANDLE,*([ctypes.POINTER(W.FILETIME)]*4)]
    times=[W.FILETIME() for _ in range(4)]
    assert k.GetProcessTimes(k.GetCurrentProcess(),*(ctypes.byref(t) for t in times))
    receipt=dict(service="UNIVERSAL_HARBOR_DEMO",status="START_REQUESTED_NOT_ADMISSION_PROOF",
        pid=os.getpid(),creation_identity=f"windows:{times[0].dwHighDateTime<<32|times[0].dwLowDateTime}",
        executable=os.sys.executable,port=preparation["harbor_port"],
        owner_state_dir=preparation["owner_state_dir"],manifest_sha256=preparation["manifest_sha256"])
    with (HERE/"harbor-process.json").open("x",encoding="utf-8") as stream:
        stream.write(json.dumps(receipt,indent=2)+"\n")
    print(json.dumps(dict(status=receipt["status"],pid=receipt["pid"])),flush=True)
    return cli(["--app-root",str(REPO/"local-document-agent"),"--port",str(preparation["harbor_port"]),
        "--binding-manifest",preparation["manifest_path"],"--owner-state-dir",preparation["owner_state_dir"]])


if __name__=="__main__":
    raise SystemExit(main())
