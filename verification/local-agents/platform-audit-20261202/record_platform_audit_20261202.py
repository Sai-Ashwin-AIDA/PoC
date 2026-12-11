"""Capture bounded public status and additive audit provenance; never mutate runtime stores."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import shutil

import httpx

ROOT=Path(r"C:\Users\SaiAshwinPadmanaba\PoC")
DEST=ROOT/"verification/local-agents/platform-audit-20261202"
PIN=ROOT/"verification/local-agents/click-launch-20261202/deployment-pin.json"
REG="981983bb-e043-45b9-b975-d8e8b14b252a"
RUN="9413812d-7f90-441c-bf4e-336daf8e22c7"

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def canonical(value): return json.dumps(value,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")
def save(name,value):
    with (DEST/name).open("x",encoding="utf-8") as stream: stream.write(json.dumps(value,indent=2,sort_keys=True)+"\n")

trace=[]
with httpx.Client(trust_env=False,follow_redirects=False,timeout=10) as client:
    def get(path):
        r=client.get("http://127.0.0.1:5173/api/v1"+path)
        trace.append(dict(method="GET",path=path,status=r.status_code))
        return r
    reg=get("/local-agent-registrations/"+REG).json()
    declaration=get("/local-agent-registrations/"+REG+"/assessment-spec").json()
    history=get("/local-agent-assessments").json()
    console=get("/console-summary?days=30").json()
    old=get("/connected-assessments/connected-assessment-c01af8cb-3592-456d-8fd4-4f9c7e8cbdb7")
    audit=get("/local-agent-assessments/"+RUN+"/audit").json()
    run=audit["assessment"];cap=audit["capture"];judge=audit["judgment"]
    result=dict(checked_utc=datetime.now(timezone.utc).isoformat(),
        registration={key:reg[key] for key in ("id","connection_revision","connection_status","assessment_ready","owner_approval")},
        reviewed_execution=declaration["execution"],
        universal_history=history["items"],console_counts=console["counts"],
        console_has_active_runs_global=console["has_active_runs_global"],
        missing_legacy_status=old.status_code,
        run={key:run[key] for key in ("assessment_id","status","stage","judge_status","outcome","requires_explicit_resolution","error")},
        judge={key:judge[key] for key in ("provider_attempts","usage","score","error","configured_models")},
        generation={key:cap["generation"][key] for key in ("provider_attempts","usage")},
        capture={key:cap[key] for key in ("integrity","transport_disposition")},
        native={key:cap["latest_snapshot"][key] for key in ("state","cleanup_status","execution_disposition","slot_owned")},
        hashes={key:hashlib.sha256(canonical(audit[field])).hexdigest()
            for key,field in (("capture_sha256","capture"),("judge_input_sha256","judge_input"),("judgment_sha256","judgment"))},
        requests=trace)
    assert all(result["hashes"][key]==run[key] for key in result["hashes"])
save("public-runtime-snapshot.json",result)
pin=json.loads(PIN.read_bytes())
changes=[name for name,expected in pin["source_files"].items() if sha(ROOT/name)!=expected]
assert not changes
helpers={}
for source in (Path(__file__),Path(__file__).with_name("audit_platform_ui_20261202.py"),
    Path(__file__).with_name("measure_universal_layout_20261202.py")):
    with (DEST/source.name).open("xb") as stream: stream.write(source.read_bytes())
    helpers[source.name]=sha(source)
previous=Path(__file__).with_name("universal-layout-diagnosis-5224802bbfb04922a590db693a907600.json")
with (DEST/"layout-before-temporary-css.json").open("xb") as stream: stream.write(previous.read_bytes())
save("audit-provenance.json",dict(checkout=str(ROOT),branch="main",
    head="c92c8f7f1946530473525ed0d87781be59ff0e8e",read_only_runtime=True,
    deployed_source_pin_sha256=sha(PIN),source_files_match_deployment_pin=True,
    blueprint_sha256=sha(ROOT/"Documents/SECMATE_UNIVERSAL_LOCAL_AGENT_CONTRACT_BLUEPRINT.md"),
    helpers=helpers,evidence={p.name:sha(p) for p in DEST.iterdir() if p.is_file()},
    scope_limitations=["No original user profile storage read or changed.",
        "No live Start, generation, target execution, Judge, diagnostics or mutations.",
        "No full API/worker/security/OS/browser matrix clearance.",
        "Source traces and isolated mocked diagnostics are not live reproductions.",
        "This audit cannot establish absence of all other bugs."]))
print(json.dumps(dict(ready=result["registration"]["assessment_ready"],
    universal_history_count=len(result["universal_history"]),console_counts=result["console_counts"],
    actual_judge_output_tokens=judge["usage"]["output_tokens"],source_files_match_pin=True,
    audit_provenance_sha256=sha(DEST/"audit-provenance.json")),indent=2))
