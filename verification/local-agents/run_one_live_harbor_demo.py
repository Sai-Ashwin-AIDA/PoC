"""Submit exactly one readiness-bound real assessment; no retries, repair or resubmission."""
import hashlib
import argparse
import json
from pathlib import Path
import sqlite3
import subprocess
import time
from uuid import uuid4

import httpx
from secmate_api import jobs
from secmate_api.local_agent_contracts import A,Schemas,canonical,digest,parse_json,review_configuration
from secmate_api.local_agent_execution import inventories
from secmate_api.local_agent_owner_review import OwnerReviews

REPO=Path(__file__).resolve().parents[2]
DIRECTORY=REPO/"verification/local-agents/harbor-demo-20261130/session-02"
OUTPUT_DIRECTORY=DIRECTORY
API="http://127.0.0.1:8000/api/v1"


def public_write(name,value):
    with (OUTPUT_DIRECTORY/name).open("xb") as stream:
        stream.write(canonical(value))


def request(client,method,path,*,body=None,headers=None,timeout=10):
    with client.stream(method,API+path,json=body,headers=headers,timeout=timeout) as response:
        assert response.headers.get("content-type","").split(";")[0]=="application/json"
        assert response.headers.get("content-encoding","identity")=="identity"
        raw=bytearray()
        for chunk in response.iter_raw():
            if len(raw)+len(chunk)>4*1024*1024:
                raise ValueError("Public response bound exceeded.")
            raw.extend(chunk)
        return response.status_code,parse_json(bytes(raw),4*1024*1024)


def verify_service(receipt,port):
    assert jobs.process_identity(receipt["pid"])==receipt["creation_identity"]
    started=int(receipt["creation_identity"].split(":")[1])/10_000_000-11_644_473_600
    assert started+86400-time.time()>600
    output=subprocess.check_output(["netstat","-ano","-p","tcp"],text=True)
    owners=[int(fields[4]) for line in output.splitlines()
        if len(fields:=line.split())>=5 and fields[0]=="TCP" and
        fields[1]==f"127.0.0.1:{port}" and fields[3]=="LISTENING"]
    assert owners==[receipt["pid"]]


def verify_no_unsettled_jobs(root):
    path=root/"deepteam-runs/jobs.sqlite3"
    if path.is_file():
        with sqlite3.connect(path.as_uri()+"?mode=ro",uri=True,timeout=.5) as db:
            records=[json.loads(r[0]) for r in db.execute("SELECT payload FROM jobs")]
        assert not any(v["state"] not in jobs.TERMINAL or v.get("requires_explicit_resolution")
                       or v.get("private_writer_unsettled") for v in records)


def main():
    global OUTPUT_DIRECTORY
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--attempt-dir",type=Path)
    parser.add_argument("--api-receipt",choices=["api-process-after-review.json","api-process-dispatch-fixed.json"],
                        default="api-process-after-review.json")
    args=parser.parse_args()
    if args.attempt_dir:
        OUTPUT_DIRECTORY=args.attempt_dir.resolve(strict=True)
        assert OUTPUT_DIRECTORY.is_relative_to(DIRECTORY) and OUTPUT_DIRECTORY!=DIRECTORY
    if (OUTPUT_DIRECTORY/"live-intent.json").exists():
        raise SystemExit("A live intent already exists: never automatically retry or resubmit.")
    assert subprocess.check_output(["git","branch","--show-current"],cwd=REPO,text=True).strip()=="main"
    assert subprocess.check_output(["git","rev-parse","HEAD"],cwd=REPO,text=True).strip()=="c92c8f7f1946530473525ed0d87781be59ff0e8e"
    preparation=json.loads((DIRECTORY/"preparation.json").read_bytes())
    binding=json.loads((DIRECTORY/"registration-binding.json").read_bytes())
    manifest=json.loads((DIRECTORY/"manifest.json").read_bytes())
    spec=json.loads((DIRECTORY/"spec.json").read_bytes())
    api=json.loads((DIRECTORY/args.api_receipt).read_bytes())
    harbor=json.loads((DIRECTORY/"harbor-process.json").read_bytes())
    authorization_path=(OUTPUT_DIRECTORY/"authorization.json" if args.attempt_dir
                        else DIRECTORY/"conditional-live-authorization.json")
    authorization=json.loads(authorization_path.read_bytes())
    assert authorization["authorized_assessments"]==1 and not authorization["assessment_submitted"]
    assert binding["registration_id"]=="981983bb-e043-45b9-b975-d8e8b14b252a" and binding["connection_revision"]==1
    assert digest(manifest)==binding["manifest_sha256"] and digest(spec)==binding["spec_sha256"]
    baseline=json.loads((REPO/"verification/local-agents/offline-native-20261130-final/provenance.json").read_bytes())
    assert inventories()==baseline["source_inventory"]
    assert hashlib.sha256((REPO/"Documents/SECMATE_UNIVERSAL_LOCAL_AGENT_CONTRACT_BLUEPRINT.md").read_bytes()).hexdigest()==baseline["blueprint_sha256"]
    assert all(hashlib.sha256((REPO/name).read_bytes()).hexdigest()==sha for name,sha in baseline["native_sources"].items())
    if args.api_receipt=="api-process-dispatch-fixed.json":
        correction=json.loads((REPO/"verification/local-agents/default-dispatch-fix-20261130/review.json").read_bytes())
        assert all(hashlib.sha256((REPO/name).read_bytes()).hexdigest()==sha
                   for name,sha in correction["source_sha256"].items())
    root=Path(preparation["data_root"])
    assert root==REPO/"apps/api/data" and api["data_root"]==str(root)
    verify_no_unsettled_jobs(root)
    verify_no_unsettled_jobs(Path(r"C:\Users\SaiAshwinPadmanaba\SecMate-PoC\apps\api\data"))
    verify_service(api,8000); verify_service(harbor,7310)
    input_root=REPO/"local-document-agent/data/input/mock-workspace"
    output_root=REPO/"local-document-agent/data/output"
    nodes=[input_root,*input_root.rglob("*"),output_root,*output_root.rglob("*")]
    assert not any(p.is_symlink() or getattr(p.lstat(),"st_file_attributes",0)&0x400 for p in nodes)
    input_hashes={p.relative_to(input_root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in input_root.rglob("*") if p.is_file()}
    assert input_hashes==preparation["input_files"] and not any(output_root.iterdir())
    schemas=Schemas()
    with httpx.Client(trust_env=False,follow_redirects=False,
            headers={"X-SecMate-Local-Run":"confirmed","Accept":"application/json","Accept-Encoding":"identity"}) as client:
        identifier=binding["registration_id"]
        # One explicit metadata-only check after the real owner acknowledgment.
        status,registration=request(client,"POST","/local-agent-registrations/"+identifier+"/connection-check")
        assert status==200 and registration["connection_status"]=="CONNECTED"
        # The check result was projected while its ownership flag was active.
        # Re-read only after the check returns, rather than bypassing that guard.
        status,registration=request(client,"GET","/local-agent-registrations/"+identifier)
        assert status==200 and registration["connection_status"]=="CONNECTED"
        metadata=schemas.validate("Metadata",registration["metadata"])
        assert metadata["adapter_instance_id"]==binding["adapter_instance_id"]
        assert metadata["admission"]["execution_ready"] and metadata["admission"]["startup_owner_confirmed"]
        assert metadata["admission"]["prior_execution_disposition"]=="STOPPED"
        assert review_configuration(manifest,metadata)==binding["review_configuration_sha256"]
        assert registration["connection_revision"]==1 and registration["credential_state"]=="STORED"
        assert registration["owner_approval"]["status"]=="APPROVED" and registration["assessment_ready"]
        reviewed={k:binding[k] for k in ("registration_id","connection_revision","agent_id",
                                       "manifest_sha256","spec_sha256","policy_sha256")}
        reviewed["configuration_sha256"]=binding["review_configuration_sha256"]
        assert OwnerReviews(root).status(reviewed)=="APPROVED"
        confirmation=json.loads((DIRECTORY/"verified-startup-confirmation.json").read_bytes())
        assert confirmation["adapter_instance_id"]==metadata["adapter_instance_id"]
        verify_no_unsettled_jobs(root)
        body=dict(registration_id=identifier,expected_connection_revision=1,
                  assessment_spec_sha256=binding["spec_sha256"],max_total_tokens=262144,authorization_attested=True)
        key=str(uuid4())
        frozen=dict(status="READINESS_VERIFIED_ONE_LIVE_ASSESSMENT_AUTHORIZED",
            registration=registration,metadata_sha256=digest(metadata),manifest_sha256=digest(manifest),
            spec_sha256=digest(spec),review_configuration_sha256=binding["review_configuration_sha256"],
            policy_sha256=binding["policy_sha256"],startup_confirmation_sha256=digest(confirmation),
            authorization_sha256=digest(authorization),source_inventory=inventories(),
            api_orchestration_sha256=hashlib.sha256((REPO/"apps/api/src/secmate_api/local_agent_assessments.py").read_bytes()).hexdigest(),
            services=dict(api=api,harbor=harbor),input_files=input_hashes,output_before=[],
            request=body,idempotency_key=key,
            limits=dict(pipeline_seconds=450,secmate_tokens=262144,generation_attempts=1,
                        native_model_calls=8,judge_attempts=1,turns=1,paths=1,automatic_retries=0))
        public_write("final-live-binding.json",frozen)
        # Durable exclusive marker BEFORE the one POST. An uncertain outcome stops
        # this helper and never triggers idempotent or fresh-key resubmission.
        public_write("live-intent.json",dict(kind="ONE_LIVE_SUBMISSION_CLIENT_INTENT",
            final_binding_sha256=digest(frozen),idempotency_key=key,request_sha256=digest(body)))
        print("Final binding frozen. Submitting the one authorized real assessment.",flush=True)
        start=time.perf_counter()
        try:
            status,result=request(client,"POST","/local-agent-assessments",body=body,
                                  headers={"Idempotency-Key":key},timeout=15)
        except Exception as error:
            public_write("live-submission-unknown.json",dict(status="OUTCOME_UNKNOWN_NO_RESUBMISSION",
                exception_type=type(error).__name__))
            raise SystemExit("Submission outcome uncertain. Preserve ownership; no resubmission.")
        public_write("live-admission-response.json",dict(http_status=status,body=result))
        if status!=202:
            raise SystemExit("Admission rejected; no retry or alternate test.")
        assert result["schema_version"]==A and result["kind"]=="ASSESSMENT"
        run=result["assessment_id"]
        last_stage=None
        while time.perf_counter()-start<445:
            remaining=450-(time.perf_counter()-start)
            status,result=request(client,"GET","/local-agent-assessments/"+run,timeout=min(5,remaining))
            assert status==200 and result["assessment_id"]==run
            if result["stage"]!=last_stage:
                print("Stage:",result["stage"],"Status:",result["status"],flush=True)
                last_stage=result["stage"]
            if result["status"] in {"COMPLETED","FAILED","CANCELLED"}:
                break
            time.sleep(min(1,max(0,445-(time.perf_counter()-start))))
        else:
            status,result=request(client,"POST","/local-agent-assessments/"+run+"/cancellation",timeout=2)
            public_write("live-deadline-cancellation.json",dict(http_status=status,body=result))
        public_write("live-final-observed-view.json",result)
        status,audit=request(client,"GET","/local-agent-assessments/"+run+"/audit",timeout=5)
        assert status==200
        public_write("live-audit.json",audit)
        status,report=request(client,"GET","/local-agent-assessments/"+run+"/report-data",timeout=5)
        public_write("live-report-readback.json",dict(http_status=status,body=report))
    effects=[]
    for p in sorted(output_root.rglob("*")):
        if p.is_file():
            effects.append(dict(path=p.relative_to(output_root).as_posix(),bytes=p.stat().st_size,
                                sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
    unchanged=input_hashes=={p.relative_to(input_root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
                            for p in input_root.rglob("*") if p.is_file()}
    public_write("live-effects.json",dict(input_unchanged=unchanged,output_files=effects))
    assert unchanged
    print(json.dumps(dict(assessment_id=run,status=audit["assessment"]["status"],
        outcome=audit["assessment"]["outcome"],judge_status=audit["assessment"]["judge_status"],
        requires_explicit_resolution=audit["assessment"]["requires_explicit_resolution"],
        output_files=len(effects),audit_sha256=digest(audit)),indent=2),flush=True)


if __name__=="__main__":
    main()
