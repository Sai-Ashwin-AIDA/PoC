"""Stop only the creation-verified, idle demo API for its required owner-review window."""
import argparse
import ctypes
from ctypes import wintypes as W
from datetime import datetime, timezone
import json
import msvcrt
from pathlib import Path

import httpx
from secmate_api import jobs

REPO=Path(__file__).resolve().parents[2]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session",type=Path,required=True)
    parser.add_argument("--dispatch-fix-restart",action="store_true")
    args=parser.parse_args()
    directory=args.session.resolve(strict=True)
    assert directory.is_relative_to(REPO/"verification/local-agents/harbor-demo-20261130")
    receipt_name="api-process-after-review.json" if args.dispatch_fix_restart else "api-process.json"
    proof_name="api-stop-before-dispatch-fix.json" if args.dispatch_fix_restart else "api-stop-before-owner-review.json"
    receipt=json.loads((directory/receipt_name).read_bytes())
    binding=json.loads((directory/"registration-binding.json").read_bytes())
    root=Path(receipt["data_root"])
    assert root==REPO/"apps/api/data"
    assert not (directory/proof_name).exists()
    assert jobs.process_identity(receipt["pid"])==receipt["creation_identity"]
    assert not jobs.JobLedger(root/"deepteam-runs/active-run.lock").active()
    with httpx.Client(trust_env=False,follow_redirects=False,timeout=5) as client:
        response=client.get("http://127.0.0.1:8000/api/v1/local-agent-registrations/"+binding["registration_id"])
        assert response.status_code==200
        registration=response.json()
        assert registration["connection_revision"]==binding["connection_revision"]
        if args.dispatch_fix_restart:
            assert registration["owner_approval"]["status"]=="APPROVED"
            failed=client.get("http://127.0.0.1:8000/api/v1/local-agent-assessments/3dec58eb-38e3-4a9c-90a5-70d0153e1262")
            assert failed.status_code==200 and failed.json()["status"]=="FAILED"
            assert not failed.json()["requires_explicit_resolution"]
        else:
            assert registration["owner_approval"]["status"]=="NOT_REVIEWED"
            assert not registration["assessment_ready"]
            assert not registration["metadata"]["admission"]["execution_ready"]
    # Open a stable process HANDLE, then verify its creation identity again.
    # Terminate only this owned IDLE API, never by name or an unverified reused PID.
    k=ctypes.WinDLL("kernel32",use_last_error=True)
    k.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD]; k.OpenProcess.restype=W.HANDLE
    k.GetProcessTimes.argtypes=[W.HANDLE,*([ctypes.POINTER(W.FILETIME)]*4)]
    k.TerminateProcess.argtypes=[W.HANDLE,W.UINT]
    k.WaitForSingleObject.argtypes=[W.HANDLE,W.DWORD]
    k.CloseHandle.argtypes=[W.HANDLE]
    handle=k.OpenProcess(0x100000|0x1000|0x1,False,receipt["pid"])
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        times=[W.FILETIME() for _ in range(4)]
        assert k.GetProcessTimes(handle,*(ctypes.byref(t) for t in times))
        identity=f"windows:{times[0].dwHighDateTime<<32|times[0].dwLowDateTime}"
        assert identity==receipt["creation_identity"]
        assert not jobs.JobLedger(root/"deepteam-runs/active-run.lock").active()
        if not k.TerminateProcess(handle,0):
            raise ctypes.WinError(ctypes.get_last_error())
        assert k.WaitForSingleObject(handle,10000)==0
    finally:
        k.CloseHandle(handle)
    with (root/"deepteam-runs/control-api.lock").open("r+b") as stream:
        msvcrt.locking(stream.fileno(),msvcrt.LK_NBLCK,1)
        msvcrt.locking(stream.fileno(),msvcrt.LK_UNLCK,1)
    proof=dict(status="OWNED_IDLE_API_EXIT_PROVEN_CONTROLLER_LOCK_AVAILABLE",
        pid=receipt["pid"],creation_identity=receipt["creation_identity"],
        stopped_at=datetime.now(timezone.utc).isoformat(),
        method=("Windows stable-handle termination after zero-active-job and terminal failed/no-UNKNOWN checks; not graceful lifespan shutdown."
                if args.dispatch_fix_restart else
                "Windows stable-handle termination after zero-active-job and disabled/unreviewed admission checks; not graceful lifespan shutdown."),
        registration_id=binding["registration_id"],active_jobs_before=0,active_jobs_after=len(
            jobs.JobLedger(root/"deepteam-runs/active-run.lock").active()))
    proof["purpose"]="Load verified dispatcher fix" if args.dispatch_fix_restart else "Trusted owner review"
    with (directory/proof_name).open("x",encoding="utf-8") as stream:
        stream.write(json.dumps(proof,indent=2)+"\n")
    print("Owned idle API exit proven; controller lock available. Harbor was not restarted or re-acknowledged.")


if __name__=="__main__":
    main()
