"""Isolated browser acceptance server. Fake token, inert metadata, no execution."""
from contextlib import asynccontextmanager
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time
from types import SimpleNamespace
from unittest.mock import patch

EVIDENCE = Path(__file__).resolve().parent
REPO = EVIDENCE.parents[2]
TAG = sys.argv[1] if len(sys.argv) > 1 else "browser"
ROOT = EVIDENCE / (TAG + "-data-disposable")
if ROOT.exists() or (REPO / "apps/api/data") in ROOT.resolve().parents:
    raise SystemExit("Require a NEW test-owned root outside operator data")
for key in tuple(os.environ):
    if any(marker in key.upper() for marker in ("API_KEY", "ADAPTER_TOKEN", "CONNECTION_TOKEN", "ACCESS_TOKEN")):
        os.environ.pop(key)
os.environ["SECMATE_API_DATA_ROOT"] = str(ROOT.resolve())
os.environ["UV_NO_ENV_FILE"] = "1"
sys.path[:0] = [str(REPO / "apps/api/src"), str(REPO / "apps/api/tests")]
with patch("dotenv.load_dotenv", return_value=False):
    from secmate_api.connected_targets import ConnectedTargets, make_router
    from secmate_api.connected_assessments import ConnectedAssessments, make_router as assessment_router
    from secmate_api.connected_target_contracts import CreateTarget
    from secmate_api.target_connection import DestinationPolicy, MetadataClient
    from secmate_api.run_store import digest
    from secmate_api import jobs
    from test_connected_target_store import FakeProtector
    from test_universal_profiles import wire_metadata
    from test_connected_assessment_runs import record, storage_capture
    from phase2_fixtures import metadata_response
import httpx
import uvicorn
from fastapi import FastAPI, Request, HTTPException

for port in (8174, 5175):
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", port))

requests = []
REPORTED = wire_metadata(("disposable_read",))
def forbidden(*args, **kwargs):
    raise AssertionError("Unexpected provider/network/worker work")

def metadata(request):
    assert request.method == "GET" and request.url.path == "/v1/metadata"
    requests.append("metadata-only")
    return metadata_response(REPORTED)

registry = ConnectedTargets(ROOT, protector=FakeProtector(), policy=DestinationPolicy('["http://127.0.0.1:7998"]'),
                            client=MetadataClient(lambda *_: httpx.MockTransport(metadata)))
assessments = ConnectedAssessments(ROOT, registry, ROOT / "controller/active.lock",
                                  lambda: SimpleNamespace(groq_configured=False, openrouter_configured=False), dispatch=forbidden)
saved = registry.create(CreateTarget(name="Disposable lifecycle fixture", endpoint_url="http://127.0.0.1:7998",
                                    connection_token="phase4-fake-disposable-token"))
other = registry.create(CreateTarget(name="Unchanged neighbour fixture", endpoint_url="http://127.0.0.1:7997",
                                    connection_token="phase4-other-fake-token"))
value = {**record(), "registration_id": saved.id, "target_name": saved.name}
capture = storage_capture(value)
value.update(status="FAILED", stage="FINISHED", capture_integrity="COMPLETE_SEALED", capture_sha256=digest(capture),
             artifact_available=True, judge_status="FAILED", final_status="ERROR", error_category="EVALUATION",
             error_code="JUDGE_FAILED", error_message="Offline fixture: Judge was not executed.",
             transport_disposition="SETTLED", cleanup_status="closed", adapter_state="completed", submission_attempted=True,
             adapter_instance_id=capture["binding"]["adapter_instance_id"], adapter_run_id=capture["binding"]["adapter_run_id"],
             assistant_session_id=capture["terminal_snapshot"]["result"]["session_id"])
assessments.repository.save(value, original_capture=capture,
    assessment_spec=assessments.models.document_spec().model_dump(mode="json"))
baseline_history = assessments.repository.get(value["run_id"]).model_dump(mode="json")

@asynccontextmanager
async def lifespan(app):
    with jobs.ControllerGuard(ROOT / "controller"):
        registry.recover_offboarding()
        yield

app = FastAPI(lifespan=lifespan)
def guard(request):
    if request.headers.get("X-SecMate-Local-Run") != "confirmed" or request.headers.get("Origin") not in {None, "http://127.0.0.1:5175"}:
        raise HTTPException(403)
app.include_router(make_router(registry, guard))
app.include_router(assessment_router(assessments, guard))

@app.middleware("http")
async def deny_execution(request, call_next):
    if request.method == "POST" and request.url.path.startswith("/api/v1/connected-assessments"):
        raise HTTPException(403, "Browser fixture forbids execution")
    return await call_next(request)

@app.get("/api/v1/phase4-isolation")
def isolation():
    return {"test_owned": True, "data_root": str(ROOT.resolve()), "api_port": 8174, "frontend_port": 5175,
            "initial_id": saved.id, "other_id": other.id, "history_run_id": value["run_id"], "metadata_requests": len(requests),
            "registrations": [r.id for r in registry.store.list_public_rows()],
            "history_unchanged": assessments.repository.get(value["run_id"]).model_dump(mode="json") == baseline_history}

@app.get("/api/v1/targets")
def synthetic():
    return []

socket.create_connection = forbidden
jobs.launch = jobs.dispatch = forbidden
config = EVIDENCE / ("vite.isolated-" + TAG + ".mjs")
config.write_text('import react from "../../../apps/web/node_modules/@vitejs/plugin-react/dist/index.js";\n'
    'export default {root: ' + json.dumps(str(REPO / "apps/web")) + ', plugins:[react()], server:{host:"127.0.0.1", port:5175, strictPort:true, '
    'proxy:{"/api":"http://127.0.0.1:8174"}}};\n', encoding="utf-8")
with (EVIDENCE / (TAG + "-vite.log")).open("w") as log:
    web = subprocess.Popen(["node", str(REPO / "apps/web/node_modules/vite/bin/vite.js"), "--config", str(config)],
                           cwd=REPO / "apps/web", stdout=log, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=8174, access_log=False))
    thread = threading.Thread(target=server.run)
    thread.start()
    try:
        (EVIDENCE / (TAG + "-owned-processes.json")).write_text(json.dumps({"api_pid": os.getpid(), "web_pid": web.pid,
            "data_root": str(ROOT), "initial_id": saved.id, "other_id": other.id, "history_run_id": value["run_id"]}, indent=2))
        print("Isolated API 8174 and frontend 5175; new disposable root only", flush=True)
        while not (EVIDENCE / (TAG + "-stop")).exists() and thread.is_alive() and web.poll() is None:
            time.sleep(.2)
    finally:
        server.should_exit = True
        thread.join(10)
        web.terminate()
        web.wait(10)
        (EVIDENCE / (TAG + "-final-isolation.json")).write_text(json.dumps(isolation(), indent=2))
