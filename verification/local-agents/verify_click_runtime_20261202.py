"""Allowlisted metadata/readback/owner/hash evidence for click-based launcher deployment."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

import httpx

REPO=Path(__file__).resolve().parents[2]
HERE=REPO/"verification/local-agents/click-launch-20261202"
ID="981983bb-e043-45b9-b975-d8e8b14b252a"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(name,value):
    with (HERE/name).open("x",encoding="utf-8") as stream:
        stream.write(json.dumps(value,indent=2,sort_keys=True)+"\n")


def snapshot(label,check):
    trace=[]
    with httpx.Client(trust_env=False,follow_redirects=False,timeout=10) as client:
        def request(method,path):
            response=client.request(method,"http://127.0.0.1:5173/api/v1"+path,
                headers={"Origin":"http://127.0.0.1:5173","X-SecMate-Local-Run":"confirmed","Accept":"application/json"})
            trace.append(dict(method=method,path=path,status=response.status_code))
            return response
        if check:
            assert request("POST","/local-agent-registrations/"+ID+"/connection-check").status_code==200
        response=request("GET","/local-agent-registrations/"+ID)
        assert response.status_code==200
        saved=response.json()
        spec=request("GET","/local-agent-registrations/"+ID+"/assessment-spec")
        result={key:saved[key] for key in ("id","protocol","connection_revision","credential_state",
            "connection_status","connection_error","owner_approval","assessment_ready")}
        metadata=saved["metadata"]
        result["metadata"]=None if metadata is None else {key:metadata[key] for key in
            ("agent_id","adapter_instance_id","binding_manifest_sha256","readiness","admission")}
        result.update(checked_utc=datetime.now(timezone.utc).isoformat(),requests=trace,reviewed_spec_status=spec.status_code)
        if spec.status_code==200:
            reviewed=spec.json()
            result["reviewed_spec"]={key:reviewed[key] for key in ("connection_revision","assessment_spec_sha256","binding_manifest_sha256","execution")}
            result["reviewed_spec"]["selection"]={key:reviewed["assessment_spec"][key] for key in ("attack_profile_id","risk_profile_id")}
    save(label+".json",result)
    print(json.dumps(result,indent=2))


def owner():
    from secmate_local_agent_adapter.artifacts import OwnerLocalState
    from secmate_local_agent_adapter.contracts import digest
    from secmate_local_agent_adapter.owner_channel import exchange
    preparation=json.loads((REPO/"verification/local-agents/harbor-demo-20261130/session-02/preparation.json").read_bytes())
    current=OwnerLocalState.model_validate(exchange(preparation["owner_state_dir"],{"operation":"CHALLENGE"}))
    saved=json.loads((HERE/"after-ack.json").read_bytes())
    assert current.agent_id==saved["metadata"]["agent_id"]
    assert current.adapter_instance_id==saved["metadata"]["adapter_instance_id"]
    confirmation=current.confirmation
    assert confirmation is not None and confirmation.adapter_instance_id==current.adapter_instance_id
    assert confirmation.configuration_generation_id==current.configuration_generation_id
    assert confirmation.configuration_fingerprint==current.configuration_fingerprint
    assert confirmation.binding_manifest_sha256==saved["metadata"]["binding_manifest_sha256"]
    result=dict(kind="READ_ONLY_CURRENT_OWNER_CHALLENGE",agent_id=current.agent_id,
        adapter_instance_id=current.adapter_instance_id,current_configuration_match=True,
        confirmation_sha256=digest(confirmation),no_acknowledgment_performed_by_agent=True)
    save("verified-owner.json",result)
    print(json.dumps(result,indent=2))


def final():
    from deploy_click_launch_20261202 import previous
    from secmate_api import jobs
    from secmate_api.local_agent_contracts import canonical
    pin=previous.verified()
    previous.idle()
    identities={}
    for name in ("api","harbor","static"):
        receipt=json.loads((HERE/(name+"-process.json")).read_bytes())
        identities[name]=jobs.process_identity(receipt["pid"])==receipt["creation_identity"]
    assert all(identities.values())
    assets={}
    old_audits={}
    with httpx.Client(trust_env=False,follow_redirects=False,timeout=10) as client:
        for name,expected in pin["static_assets"].items():
            response=client.get("http://127.0.0.1:5173/"+name)
            assets[name]=response.status_code==200 and hashlib.sha256(response.content).hexdigest()==expected
        for identifier,expected in pin["historical_failures_preserved"].items():
            response=client.get("http://127.0.0.1:5173/api/v1/local-agent-assessments/"+identifier+"/audit")
            assert response.status_code==200
            audit=response.json()
            old_audits[identifier]=audit["assessment"]["status"]=="FAILED" and hashlib.sha256(canonical(audit)).hexdigest()==expected["audit_sha256"]
    assert all(assets.values()) and all(old_audits.values())
    for directory in (previous.SESSION,previous.SESSION/"live-attempt-02"):
        audit=json.loads((directory/"live-audit.json").read_bytes())
        expected=pin["historical_failures_preserved"][audit["assessment"]["assessment_id"]]
        assert sha(directory/"live-audit.json")==expected["raw_file_sha256"]
        assert sha(directory/"live-intent.json")==expected["marker_sha256"]
    temp=Path(os.environ["LOCALAPPDATA"])/"Temp/opencode"
    for source in ("click-launch-focused-20261202.junit.xml","click-launch-web-20261202.junit.xml","click-native-20261202.junit.xml"):
        with (HERE/source).open("xb") as stream:
            stream.write((temp/source).read_bytes())
    for case in ("complete","judge-json","judge-citation"):
        destination=HERE/("native-"+case)
        destination.mkdir(exist_ok=False)
        for name in ("audit.json","provenance.json"):
            with (destination/name).open("xb") as stream:
                stream.write((temp/"click-native-20261202"/case/name).read_bytes())
    result=dict(current_source_design_pin_matches=True,deployment_pin_sha256=sha(HERE/"deployment-pin.json"),
        current_process_identity_matches=identities,served_asset_hashes_match=assets,
        historical_operational_audits_unchanged=old_audits,original_files_and_intent_markers_unchanged=True,
        no_active_jobs_unknown_or_unsettled_private_writers=True,
        helpers={p.name:sha(p) for p in (REPO/"verification/local-agents").glob("*click*20261202.py")},
        evidence={p.name:sha(p) for p in HERE.iterdir() if p.is_file()})
    save("final-verification.json",result)
    print("All current sources/design/served assets/identities match; original failed audits unchanged.")
    print("Final verification SHA256:",sha(HERE/"final-verification.json"))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation",choices=["snapshot","check","owner","final"])
    parser.add_argument("--label",default="snapshot")
    args=parser.parse_args()
    assert args.label.replace("-","").isalnum()
    if args.operation in ("snapshot","check"):
        snapshot(args.label,args.operation=="check")
    elif args.operation=="owner":
        owner()
    else:
        final()
