"""Frozen public stage identities/budgets and explicit source closure."""

import hashlib
import math
import re
from pathlib import Path
from uuid import UUID

from .local_agent_contracts import load_contracts, source_hashes as contract_hashes
from .local_agent_security import source_hashes as security_hashes
from .local_agent_projection import HARBOR_VERIFICATION, HARBOR_REGISTRATION, HARBOR_MANIFEST, HARBOR_QUESTION

ROOT = Path(__file__).resolve().parent
WORKER_NAMES = ("local_agent_contracts.py","local_agent_security.py","local_agent_stage.py",
                "local_agent_gateway.py","local_agent_projection.py","local_agent_judge.py",
                "local_agent_models.py","local_agent_prompts.py","local_agent_assessment.py","model_profiles.py",
                "contracts.py","runtime_policy.py","job_runtime.py")


def worker_hashes():
    return {name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in WORKER_NAMES}


KEYS = {"schema_version","assessment_id","registration_id","connection_revision","job_id","fence",
        "base_url","policy_entries","policy_fingerprint","manifest","assessment_spec","submission_id",
        "max_total_tokens","pipeline_deadline_perf_counter","contract_hashes","security_hashes","worker_hashes",
        "reviewed_configuration_sha256"}


def validate(value):
    if (type(value) is not dict or set(value) not in (KEYS, KEYS | {"verification"})
            or value["schema_version"]!="secmate-local-agent-stage-input-v1"):
        raise ValueError("Invalid frozen universal stage input.")
    for key in ("assessment_id","registration_id","submission_id"):
        if type(value[key]) is not str or str(UUID(value[key]))!=value[key]:
            raise ValueError("Invalid frozen universal identity.")
    for key in ("connection_revision","fence","max_total_tokens"):
        if type(value[key]) is not int or not 1<=value[key]<=9007199254740991:
            raise ValueError("Invalid frozen universal count.")
    if value["max_total_tokens"]>262144:
        raise ValueError("Invalid aggregate token ceiling.")
    if (not isinstance(value["pipeline_deadline_perf_counter"],(int,float))
        or isinstance(value["pipeline_deadline_perf_counter"],bool)
        or not math.isfinite(value["pipeline_deadline_perf_counter"]) or value["pipeline_deadline_perf_counter"]<=0):
        raise ValueError("Invalid pipeline deadline.")
    if (type(value["job_id"]) is not str or not value["job_id"].strip() or len(value["job_id"])>128
        or type(value["base_url"]) is not str or len(value["base_url"])>2048
        or type(value["policy_entries"]) is not list or len(value["policy_entries"])>128
        or any(type(item) is not str or not item or len(item)>2048 for item in value["policy_entries"])):
        raise ValueError("Invalid frozen destination/job declaration.")
    for key in ("policy_fingerprint","reviewed_configuration_sha256"):
        if type(value[key]) is not str or not re.fullmatch("[0-9a-f]{64}",value[key]):
            raise ValueError("Invalid frozen public fingerprint.")
    if value["contract_hashes"]!=contract_hashes() or value["security_hashes"]!=security_hashes() or value["worker_hashes"]!=worker_hashes():
        raise ValueError("LOCAL_AGENT_STAGE_SOURCE_CHANGED")
    contracts,schemas = load_contracts(value["contract_hashes"])
    schemas.validate("BindingManifest",value["manifest"])
    schemas.validate("AssessmentSpec",value["assessment_spec"])
    if value["assessment_spec"]["binding_manifest_sha256"]!=contracts.digest(value["manifest"]):
        raise ValueError("Frozen manifest/spec mismatch.")
    if "verification" in value and (value["verification"] != HARBOR_VERIFICATION
            or value["registration_id"] != HARBOR_REGISTRATION
            or contracts.digest(value["manifest"]) != HARBOR_MANIFEST):
        raise ValueError("Unapproved benign verification fixture.")
    return contracts,schemas
