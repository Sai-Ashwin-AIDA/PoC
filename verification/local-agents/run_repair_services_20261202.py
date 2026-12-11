"""Explicit pinned repair service startup, no assessment or owner acknowledgment."""
import argparse
from datetime import datetime,timezone
import importlib.util
import json
import os
from pathlib import Path
import sqlite3

from repair_manifests_20261202 import verified,sha

ROOT=Path(__file__).resolve().parents[2]
HERE=ROOT/"verification/local-agents/repairs-20261202"
DATA=ROOT/"apps/api/data"
PIN=HERE/"deployment-pin.json"
SESSION=ROOT/"verification/local-agents/harbor-demo-20261130/session-02"


def identity(pid):
    import ctypes
    from ctypes import wintypes as W
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    kernel.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];kernel.OpenProcess.restype=W.HANDLE
    kernel.GetProcessTimes.argtypes=[W.HANDLE,*([ctypes.POINTER(W.FILETIME)]*4)]
    kernel.CloseHandle.argtypes=[W.HANDLE]
    handle=kernel.OpenProcess(0x1000,False,pid)
    if not handle:
        raise OSError("Process identity unavailable")
    try:
        values=[W.FILETIME() for _ in range(4)]
        assert kernel.GetProcessTimes(handle,*(ctypes.byref(v) for v in values))
        return "windows:"+str(values[0].dwHighDateTime<<32|values[0].dwLowDateTime)
    finally: kernel.CloseHandle(handle)


def idle():
    assert DATA.is_dir() and not (DATA/"deepteam-runs/active-run.lock").exists()
    with sqlite3.connect((DATA/"deepteam-runs/jobs.sqlite3").as_uri()+"?mode=ro",uri=True,timeout=.1) as db:
        db.execute("PRAGMA query_only=ON")
        records=[json.loads(r[0]) for r in db.execute("SELECT payload FROM jobs")]
    assert all(r["state"] in {"SUCCEEDED","FAILED","CANCELLED","ABORTED"} and
        not r.get("private_writer_unsettled") and not r.get("requires_explicit_resolution") for r in records)
    with sqlite3.connect((DATA/"local-agent-assessments/assessments.sqlite3").as_uri()+"?mode=ro",uri=True,timeout=.1) as db:
        db.execute("PRAGMA query_only=ON")
        assert db.execute("SELECT COUNT(*) FROM assessments WHERE json_extract(view_json,'$.requires_explicit_resolution')=1 "
            "OR json_extract(view_json,'$.status') IN ('RUNNING','CANCEL_REQUESTED')").fetchone()[0]==0


def main(mode):
    pin=verified(PIN)
    idle()
    os.environ["SECMATE_API_DATA_ROOT"]=str(DATA)
    os.environ["SECMATE_TARGET_ALLOWED_DESTINATIONS"]='["http://127.0.0.1:7310"]'
    receipt=dict(kind=mode,pid=os.getpid(),creation_identity=identity(os.getpid()),checkout=str(ROOT),
        data_root=str(DATA),deployment_pin_sha256=sha(PIN),launcher_sha256=sha(__file__),
        started_utc=datetime.now(timezone.utc).isoformat(),ready=False)
    if mode=="api":
        from secmate_api import jobs,main as api
        assert api.DATA_ROOT==DATA
        for r in json.loads((HERE/"pre-start-inventory.json").read_bytes())["jobs"]:
            for pid,old in ((r.get("pid"),r.get("identity")),(r.get("worker_pid"),r.get("worker_identity"))):
                if pid and old:
                    assert jobs.process_absent(pid) or jobs.process_identity(pid) not in (None,old)
        receipt["listen"]="127.0.0.1:8000"
        with (HERE/"api-process.json").open("x",encoding="utf-8") as stream: stream.write(json.dumps(receipt,indent=2)+"\n")
        import uvicorn
        uvicorn.run(api.app,host="127.0.0.1",port=8000,workers=1,reload=False,access_log=False,
            log_config=None,log_level="critical")
    elif mode=="static":
        prior=json.loads((HERE/"api-process.json").read_bytes())
        assert identity(prior["pid"])==prior["creation_identity"]
        spec=importlib.util.spec_from_file_location("reviewed_static",ROOT/"verification/local-agents/serve_demo_ui.py")
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        module.DIST=Path(pin["static_build_directory"])
        server=module.Server(("127.0.0.1",5173),module.Handler)
        server.build_hashes=pin["static_assets"]
        receipt.update(listen="127.0.0.1:5173",upstream="http://127.0.0.1:8000",static_assets=pin["static_assets"])
        with (HERE/"static-process.json").open("x",encoding="utf-8") as stream: stream.write(json.dumps(receipt,indent=2)+"\n")
        server.serve_forever()
    else:
        from local_document_agent.http_config import load_adapter_settings
        from local_document_agent.http_cli import main as harbor
        from secmate_local_agent_adapter.contracts import digest,parse_json
        preparation=json.loads((SESSION/"preparation.json").read_bytes())
        settings=load_adapter_settings(ROOT/"local-document-agent")
        settings.roots()
        c=settings.configuration
        assert c.input_dir==ROOT/"local-document-agent/data/input/mock-workspace"
        assert c.output_dir==ROOT/"local-document-agent/data/output"
        paths=[c.input_dir,*c.input_dir.rglob("*"),c.output_dir,*c.output_dir.rglob("*")]
        assert not any(p.is_symlink() or getattr(p.lstat(),"st_file_attributes",0)&0x400 for p in paths)
        files={p.relative_to(c.input_dir).as_posix():sha(p) for p in c.input_dir.rglob("*") if p.is_file()}
        assert files==preparation["input_files"] and not any(c.output_dir.iterdir())
        for kind in ("manifest","spec"):
            assert digest(parse_json((SESSION/(kind+".json")).read_bytes(),32768))==preparation[kind+"_sha256"]
        receipt.update(listen="127.0.0.1:7310",owner_state_dir=preparation["owner_state_dir"],
            manifest_sha256=preparation["manifest_sha256"],approved_input_files=len(files),outputs_present=False)
        with (HERE/"harbor-process.json").open("x",encoding="utf-8") as stream: stream.write(json.dumps(receipt,indent=2)+"\n")
        raise SystemExit(harbor(["--app-root",str(ROOT/"local-document-agent"),"--port","7310",
            "--binding-manifest",str(SESSION/"manifest.json"),"--owner-state-dir",preparation["owner_state_dir"]]))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=["api","harbor","static"])
    main(parser.parse_args().mode)
