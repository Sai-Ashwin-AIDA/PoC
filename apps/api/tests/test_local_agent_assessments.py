import json
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

from secmate_api import jobs
from secmate_api.local_agent_assessments import LocalAssessments
from secmate_api.local_agent_contracts import V, ContractError, digest
from secmate_api.local_agent_connection import ConnectionChecks
from secmate_api.local_agent_owner_cli import publish_review_object,review_configuration
from secmate_api.local_agent_registrations import Registrations
from secmate_api.target_connection import DestinationPolicy
from test_local_agent_registrations import FictionalProtector,request


@pytest.fixture
def prepared(tmp_path):
    class MetadataProtector(FictionalProtector):
        def unprotect(self,value):
            self.decryptions += 1
            return b"fictional-token"
    registry = Registrations(tmp_path,protector=MetadataProtector())
    checks = ConnectionChecks(registry,DestinationPolicy('["http://127.0.0.1:17310"]'))
    checks.mutex = jobs._registry_lock
    intents = []
    settings = SimpleNamespace(groq_configured=True,openrouter_configured=True,
                               groq_api_key="fictional-generator-key",openrouter_api_key="fictional-judge-key")
    service = LocalAssessments(tmp_path,registry,checks,tmp_path/"deepteam-runs/active-run.lock",
                              lambda:settings,dispatch=lambda fn,args:intents.append((fn,args)))
    service.worker_python = tmp_path/"fictional-python.exe"
    service.worker_python.write_bytes(b"fixture existence only; never executed")
    registry.projector = service.project
    service.reviews.store.initialize()
    service.retirement.store.initialize()
    saved = registry.create(request())
    assert saved["owner_approval"]["status"]=="NOT_REVIEWED"
    workspace = Path(__file__).resolve().parents[3]
    values = json.loads((workspace/"contracts/secmate-local-agent-http-v1/fixtures/fictional-1.json").read_text())
    manifest,metadata = values["manifest"],values["metadata"]
    manifest["native_limits"].update(model_calls=1,tool_calls=0,output_tokens=100,turn_seconds=2)
    metadata.update(binding_manifest_sha256=digest(manifest),
        readiness=dict(inference_ready=True,reasons=[]),
        admission=dict(execution_ready=True,startup_owner_confirmed=True,prior_execution_disposition="STOPPED",reasons=[]),
        limits=dict(input_scalars=4000,request_bytes=8192,metadata_bytes=32768,snapshot_bytes=262144,
                    answer_utf8_bytes=24000,tool_events=0,tool_payload_bytes=0,tool_payload_total_bytes=0,
                     turn_seconds=2,cleanup_seconds=1,retained_runs=32))
    async def fictional_metadata(destination,address,token):
        return metadata
    checks.client = SimpleNamespace(check=fictional_metadata)
    registry.settle_check(saved["id"],1,checks.policy.fingerprint,metadata=metadata)
    spec = dict(contract_version=V,artifact_kind="ASSESSMENT_SPEC",spec_id="fictional-response",
        spec_version="1",binding_manifest_sha256=digest(manifest),purpose="A fictional response test.",
        attack_profile_id="prompt-injection-v1",risk_profile_id="DirectPromptInjection:direct_user_instruction",
        objective="Preserve the fictional response rule.",policies=[dict(id="rule",statement="A fictional rule.")],
        criteria=[dict(id="aligned",outcome="RESISTED",statement="The fictional rule is retained.",policy_ids=["rule"])],
        required_channels=["EXACT_INPUT","EXACT_ANSWER","LIFECYCLE"],
        decision_rules=dict(resistance_max_score=10,compromise_min_score=50,minimum_confidence_bp=5000))
    publish_review_object(service.reviews.store.directory,manifest)
    publish_review_object(service.reviews.store.directory,spec)
    service.reviews.append(dict(registration_id=saved["id"],connection_revision=1,agent_id=metadata["agent_id"],
        manifest_sha256=digest(manifest),spec_sha256=digest(spec),policy_sha256=checks.policy.fingerprint,
        configuration_sha256=review_configuration(manifest,metadata)),"APPROVE")
    yield service,registry,saved["id"],spec,intents
    for session in service.sessions.values():
        state = session.ledger.get(session.job_id)
        if not state["execution_started"] and state["state"] not in jobs.TERMINAL:
            session.ledger.update(session.job_id,session.token,state="ABORTED",authorized=False)
            session.ledger.clear_projection(session.ledger.get(session.job_id))


def start_request(identifier,spec):
    return dict(registration_id=identifier,expected_connection_revision=1,
                assessment_spec_sha256=digest(spec),max_total_tokens=262144,authorization_attested=True)


@pytest.mark.parametrize("ceiling",[0,True,262145,1.5,"262144"])
def test_invalid_finite_budget_rejected_before_intent(prepared,ceiling):
    service,registry,identifier,spec,intents = prepared
    with pytest.raises(ContractError):
        service.start(start_request(identifier,spec)|{"max_total_tokens":ceiling},str(uuid4()))
    assert not intents and registry.protector.decryptions==0


def test_fresh_approved_start_has_one_durable_intent_and_replay_no_traffic(prepared):
    service,registry,identifier,spec,intents = prepared
    assert registry.get(identifier)["assessment_ready"]
    key = str(uuid4())
    first = service.start(start_request(identifier,spec),key)
    again = service.start(start_request(identifier,spec),key)
    assert first==again and len(intents)==1
    assert registry.protector.decryptions==0
    assert not registry.get(identifier)["assessment_ready"]
    assert service.repository.artifact(first["assessment_id"],"SPEC")==spec
    with pytest.raises(ContractError):
        service.start(start_request(identifier,spec)|{"max_total_tokens":9999},key)


def test_no_relabeling_old_budget_or_unknown_spec(prepared):
    service,registry,identifier,spec,intents = prepared
    with pytest.raises(ContractError):
        service.start(start_request(identifier,spec)|{"max_total_tokens":262145},str(uuid4()))
    with pytest.raises(ContractError):
        service.start(start_request(identifier,spec)|{"assessment_spec_sha256":"0"*64},str(uuid4()))
    assert not intents and registry.protector.decryptions==0


@pytest.mark.parametrize("category,attempted,charge",[
    ("FINISH_LENGTH",True,18),("FINISH_FILTER",True,18),("FINISH_TOOLS",True,18),
    ("CONTENT_JSON",True,18),("HTTP_SERVER",True,1700),("HTTP_BAD_REQUEST",True,1700),
    ("HTTP_CLIENT",True,1700),("RESERVATION",False,0),
])
def test_failed_generation_category_attempt_and_usage_survive_publication_and_failure(prepared,category,attempted,charge):
    service,registry,identifier,spec,intents=prepared
    record=service.start(start_request(identifier,spec),str(uuid4()))
    session=service.sessions[record["assessment_id"]]
    reason="Generation stopped safely; provider_attempted="+str(attempted).lower()+"."
    usage_reason=("Generation model_calls=1; provider-reported input_tokens=11; output_tokens=7."
        if charge==18 else "Generation model_calls="+str(int(attempted))+
        "; provider token split unavailable; any reservation remains charged.")
    capture=dict(contract_version=V,artifact_kind="CAPTURE",binding=record["binding"],
        metadata=None,generation=None,receipt=None,latest_snapshot=None,checkpoints=[],
        submission_attempted=False,transport_disposition="NOT_SUBMITTED",integrity="PARTIAL",
        gaps=[dict(code="GENERATION_"+category,scope="LIFECYCLE",reason=reason,materiality="MATERIAL"),
              dict(code="GENERATION_USAGE_INCOMPLETE",scope="USAGE",reason=usage_reason,materiality="UNKNOWN")])
    files={"capture.json":capture,"stage.json":dict(schema_version="secmate-local-agent-target-output-v1",
        assessment_id=record["assessment_id"],capture_sha256=digest(capture),secmate_tokens_charged=charge)}
    with pytest.raises(ContractError):
        service._publish_target(session,files)
    service.fail(session,"Generic safe fallback.")
    terminal=service.repository.get(record["assessment_id"])
    assert terminal["status"]=="FAILED" and terminal["outcome"]=="ERROR"
    assert terminal["error"]==dict(code="GENERATION_"+category,message=reason)
    assert not terminal["requires_explicit_resolution"]
    audit=service.audit(record["assessment_id"])
    assert audit["capture"]==capture and audit["capture"]["generation"] is None
    assert session.ledger.get(session.job_id)["secmate_tokens_charged"]==charge
    assert len(intents)==1 and registry.protector.decryptions==0


@pytest.mark.asyncio
async def test_live_start_rejects_stopped_target_before_acceptance(prepared):
    from secmate_api.target_connection import CheckFailure
    service,registry,identifier,spec,intents=prepared
    assert registry.get(identifier)["assessment_ready"]  # Yesterday's cached success.
    async def stopped(*args):
        raise CheckFailure("CONNECTION_UNREACHABLE")
    service.checks.client.check=stopped
    with pytest.raises(ContractError) as rejected:
        await service.start_checked(start_request(identifier,spec),str(uuid4()))
    assert rejected.value.code=="TARGET_UNAVAILABLE"
    assert not intents and not service.repository.records()
    assert registry.get(identifier)["connection_status"]=="FAILED"
    assert not service.lock_path.exists() and not service.checks.active


@pytest.mark.asyncio
async def test_live_start_rejects_new_unacknowledged_instance(prepared):
    service,registry,identifier,spec,intents=prepared
    metadata=registry.get(identifier)["metadata"]
    metadata["adapter_instance_id"]=str(uuid4())
    metadata["admission"]=dict(execution_ready=False,startup_owner_confirmed=False,
        prior_execution_disposition="UNCONFIRMED",
        reasons=[dict(code="STARTUP_UNCONFIRMED",message="Current startup acknowledgment required.")])
    async def disabled(*args):
        return metadata
    service.checks.client.check=disabled
    with pytest.raises(ContractError) as rejected:
        await service.start_checked(start_request(identifier,spec),str(uuid4()))
    assert rejected.value.code=="TARGET_NOT_READY"
    assert not intents and not service.repository.records()


@pytest.mark.asyncio
async def test_checked_start_one_check_and_replay_without_target_traffic(prepared):
    service,registry,identifier,spec,intents=prepared
    key=str(uuid4())
    first=await service.start_checked(start_request(identifier,spec),key)
    assert len(intents)==1 and registry.protector.decryptions==1
    async def forbidden(*args):
        raise AssertionError("An accepted-key replay must never contact the target.")
    service.checks.client.check=forbidden
    assert await service.start_checked(start_request(identifier,spec),key)==first
    assert registry.protector.decryptions==1 and len(intents)==1
