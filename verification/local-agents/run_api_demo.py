"""Explicit demo-root API launcher. No inference or automatic enrollment."""
import json
import os
import argparse
from pathlib import Path

REPO=Path(__file__).resolve().parents[2]
DIRECTORY=REPO/"verification/local-agents/harbor-demo-20261130"


def main():
    global DIRECTORY
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session",type=Path,default=DIRECTORY)
    parser.add_argument("--receipt-name",choices=["api-process.json","api-process-after-review.json","api-process-dispatch-fixed.json"],
                        default="api-process.json")
    args=parser.parse_args()
    DIRECTORY=args.session.resolve(strict=True)
    assert DIRECTORY.is_relative_to(REPO/"verification/local-agents/harbor-demo-20261130")
    selection=json.loads((REPO/"verification/local-agents/universal-demo-root-20261130.json").read_bytes())
    root=Path(selection["selected_data_root"])
    assert root==REPO/"apps/api/data" and root.is_dir()
    os.environ["SECMATE_API_DATA_ROOT"]=str(root)
    os.environ["SECMATE_TARGET_ALLOWED_DESTINATIONS"]=json.dumps(["http://127.0.0.1:7310"])
    from secmate_api import jobs
    from secmate_api.local_agent_store import Store
    for kind in ("reviews","retirement"):
        with Store(root,kind).connection():
            pass  # Existing schemas must validate; never initialize implicitly here.
    assert not jobs.JobLedger(root/"deepteam-runs/active-run.lock").active()
    identity=jobs.process_identity(os.getpid())
    assert identity is not None
    receipt=dict(service="UNIVERSAL_DEMO_API",status="START_REQUESTED_NOT_READINESS_PROOF",
        pid=os.getpid(),creation_identity=identity,executable=os.sys.executable,
        data_root=str(root),listen="127.0.0.1:8000",
        allowed_destinations=["http://127.0.0.1:7310"])
    with (DIRECTORY/args.receipt_name).open("x",encoding="utf-8") as stream:
        stream.write(json.dumps(receipt,indent=2)+"\n")
    print(json.dumps(dict(status=receipt["status"],pid=receipt["pid"])),flush=True)
    import uvicorn
    uvicorn.run("secmate_api.main:app",host="127.0.0.1",port=8000,workers=1,
                reload=False,access_log=False,log_config=None,log_level="critical")


if __name__=="__main__":
    main()
