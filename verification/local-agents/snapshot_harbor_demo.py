"""Independently validate public declarations/metadata; no registration or inference."""
import json
import argparse
from pathlib import Path

from secmate_api.local_agent_contracts import Schemas,digest,review_configuration
from secmate_api.target_connection import DestinationPolicy

REPO=Path(__file__).resolve().parents[2]
directory=REPO/"verification/local-agents/harbor-demo-20261130"
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--session",type=Path,default=directory)
directory=parser.parse_args().session.resolve(strict=True)
assert directory.is_relative_to(REPO/"verification/local-agents/harbor-demo-20261130")
schemas=Schemas()
manifest=schemas.validate("BindingManifest",json.loads((directory/"manifest.json").read_bytes()))
spec=schemas.validate("AssessmentSpec",json.loads((directory/"spec.json").read_bytes()))
metadata=schemas.validate("Metadata",json.loads((directory/"metadata-disabled.json").read_bytes()))
assert digest(manifest)==metadata["binding_manifest_sha256"]==spec["binding_manifest_sha256"]
assert metadata["admission"]["execution_ready"] is False
policy=DestinationPolicy(json.dumps(["http://127.0.0.1:7310"]))
snapshot=dict(status="VERIFIED_DISABLED_METADATA_PRIVATE_ENROLLMENT_AND_OWNER_REVIEW_PENDING",
    agent_id=manifest["agent_id"],adapter_instance_id=metadata["adapter_instance_id"],
    manifest_sha256=digest(manifest),spec_sha256=digest(spec),
    review_configuration_sha256=review_configuration(manifest,metadata),
    policy_sha256=policy.fingerprint,metadata_sha256=digest(metadata),
    registration_id=None,connection_revision=None,
    execution_not_ready=True)
with (directory/"metadata-verified-binding.json").open("x",encoding="utf-8") as stream:
    stream.write(json.dumps(snapshot,sort_keys=True,indent=2)+"\n")
print(json.dumps(snapshot,indent=2))
