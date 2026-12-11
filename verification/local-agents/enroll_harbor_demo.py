"""Private interactive fresh enrollment only. Never submits an assessment or target run."""
import argparse
import getpass
import json
from pathlib import Path
import subprocess
import sys
import time
from uuid import uuid4

import httpx
from secmate_api import jobs
from secmate_api.local_agent_contracts import Schemas,canonical,digest,review_configuration

REPO=Path(__file__).resolve().parents[2]
DIRECTORY=REPO/"verification/local-agents/harbor-demo-20261130"
BASE="http://127.0.0.1:8000"
REGISTRATIONS="/api/v1/local-agent-registrations"

class EnrollmentStop(ValueError):
    """Only trusted static codes, never provider or credential text."""
    def __init__(self,code):
        self.code=code
        super().__init__(code)


def verify_owned_services():
    preparation=json.loads((DIRECTORY/"preparation.json").read_bytes())
    lifetime=preparation.get("service_host_lifetime_seconds",3600)
    for filename,port in (("api-process.json",8000),("harbor-process.json",7310)):
        receipt=json.loads((DIRECTORY/filename).read_bytes())
        if jobs.process_identity(receipt["pid"])!=receipt["creation_identity"]:
            raise EnrollmentStop(filename.split("-")[0].upper()+"_IDENTITY_CHANGED")
        identity=receipt["creation_identity"]
        if not identity.startswith("windows:"):
            raise EnrollmentStop("UNSUPPORTED_SERVICE_IDENTITY")
        started=int(identity.split(":")[1])/10_000_000-11_644_473_600
        if started+lifetime-time.time()<600:
            raise EnrollmentStop("INSUFFICIENT_SERVICE_HOST_LIFETIME")
        output=subprocess.check_output(["netstat","-ano","-p","tcp"],text=True)
        owners=[int(fields[4]) for line in output.splitlines()
                if len(fields:=line.split())>=5 and fields[0]=="TCP" and
                fields[1]==f"127.0.0.1:{port}" and fields[3]=="LISTENING"]
        if owners!=[receipt["pid"]]:
            raise EnrollmentStop(filename.split("-")[0].upper()+"_LISTENER_MISMATCH")
    selection=json.loads((REPO/"verification/local-agents/universal-demo-root-20261130.json").read_bytes())
    api=json.loads((DIRECTORY/"api-process.json").read_bytes())
    if api["data_root"]!=selection["selected_data_root"]:
        raise ValueError("Demo root binding changed.")


def main():
    global DIRECTORY
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session",type=Path,default=DIRECTORY)
    DIRECTORY=parser.parse_args().session.resolve(strict=True)
    if not DIRECTORY.is_relative_to(REPO/"verification/local-agents/harbor-demo-20261130"):
        raise ValueError("Unexpected session location.")
    if not sys.stdin.isatty():
        print("Use a private interactive local terminal; no redirected credential input.")
        return 2
    token=None
    try:
        verify_owned_services()
        expected=json.loads((DIRECTORY/"metadata-verified-binding.json").read_bytes())
        manifest=json.loads((DIRECTORY/"manifest.json").read_bytes())
        spec=json.loads((DIRECTORY/"spec.json").read_bytes())
        if digest(manifest)!=expected["manifest_sha256"] or digest(spec)!=expected["spec_sha256"]:
            raise ValueError("Frozen declarations changed.")
        if (DIRECTORY/"enrollment-intent.json").exists():
            raise ValueError("An enrollment intent already exists; inspect saved state, never automatically retry.")
        with httpx.Client(trust_env=False,follow_redirects=False,timeout=10,
                headers={"X-SecMate-Local-Run":"confirmed","Accept":"application/json",
                         "Accept-Encoding":"identity"}) as client:
            listing=client.get(BASE+REGISTRATIONS)
            if listing.status_code!=200 or listing.json()["items"]:
                raise ValueError("Fresh-root registry is not empty or unavailable; stop for review.")
            token=getpass.getpass("Harbor ADAPTER connection token (not a provider key; hidden): ")
            if not 1<=len(token)<=4096 or not token.isascii() or any(not 33<=ord(c)<=126 for c in token):
                raise ValueError("Invalid bounded printable adapter token.")
            marker=dict(kind="PRIVATE_ENROLLMENT_CLIENT_INTENT_NOT_EXECUTION_APPROVAL",
                id=str(uuid4()),endpoint_url="http://127.0.0.1:7310",
                adapter_instance_id=expected["adapter_instance_id"])
            with (DIRECTORY/"enrollment-intent.json").open("x",encoding="utf-8") as stream:
                stream.write(json.dumps(marker,indent=2)+"\n")
            response=client.post(BASE+REGISTRATIONS,json=dict(
                protocol="secmate-local-agent-http-v1",name="Harbor universal local demo",
                description="Fictional BASIC demo; one bounded live test conditionally authorized; enrollment performs no inference.",
                endpoint_url=marker["endpoint_url"],connection_token=token))
            if response.status_code!=201:
                raise ValueError("Fresh enrollment did not return 201; inspect outcome without automatic retry.")
            if token in response.text:
                raise ValueError("Secret exclusion failure; do not persist the response.")
            registration=response.json()
            identifier=registration["id"]
            if registration["connection_revision"]!=1 or registration["connection_status"]!="NOT_CHECKED":
                raise ValueError("Unexpected fresh-registration state.")
            with (DIRECTORY/"registration-created.json").open("xb") as stream:
                stream.write(canonical(registration))
            # One deliberate metadata-only check, never a provider/target run.
            checked=client.post(BASE+REGISTRATIONS+"/"+identifier+"/connection-check")
            if checked.status_code!=200 or token in checked.text:
                raise ValueError("Metadata check failed or excluded data appeared; no retry.")
            saved=checked.json()
            if saved["connection_status"]!="CONNECTED":
                raise ValueError("Metadata did not verify; inspect the saved safe error code.")
            metadata=Schemas().validate("Metadata",saved["metadata"])
            if (metadata["adapter_instance_id"]!=expected["adapter_instance_id"] or
                metadata["binding_manifest_sha256"]!=expected["manifest_sha256"] or
                review_configuration(manifest,metadata)!=expected["review_configuration_sha256"]):
                raise ValueError("Current metadata differs from the frozen binding.")
            if metadata["admission"]["execution_ready"] or metadata["admission"]["startup_owner_confirmed"]:
                raise ValueError("Unexpected enabled startup state; stop for owner review.")
            with (DIRECTORY/"registration-checked-disabled.json").open("xb") as stream:
                stream.write(canonical(saved))
            freeze={**{k:v for k,v in expected.items() if k!="no_inference_approval"},
                    "status":"FRESH_REGISTRATION_CHECKED_DISABLED_OWNER_REVIEW_PENDING",
                    "execution_not_ready":True,
                    "registration_id":identifier,"connection_revision":saved["connection_revision"],
                    "checked_metadata_sha256":digest(metadata)}
            with (DIRECTORY/"registration-binding.json").open("x",encoding="utf-8") as stream:
                stream.write(json.dumps(freeze,sort_keys=True,indent=2)+"\n")
        print("Fresh universal registration saved and metadata verified; Harbor remains disabled.")
        print("Registration:",identifier,"Revision:",saved["connection_revision"])
        print("No assessment, inference or owner approval was performed.")
        return 0
    except Exception as error:
        # Static messages only: never print HTTP exceptions, request bodies or tokens.
        print("Private enrollment stopped safely:",error.code if isinstance(error,EnrollmentStop) else type(error).__name__)
        print("Do not retry automatically. Report this status, not credentials; inspect saved public state.")
        return 2
    finally:
        token=None


if __name__=="__main__":
    raise SystemExit(main())
