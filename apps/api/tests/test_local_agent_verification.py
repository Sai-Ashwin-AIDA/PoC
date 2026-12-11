"""Private benign admission and isolation, without a worker or target."""

from types import SimpleNamespace
from uuid import uuid4

import pytest

from secmate_api import jobs, local_agent_assessments as assessments
from secmate_api.local_agent_assessment_runs import BenignVerificationRepository, LocalAgentRepository
from secmate_api.local_agent_contracts import ContractError, digest
from test_local_agent_assessments import prepared, start_request


@pytest.mark.asyncio
async def test_verification_admits_into_private_history_only(prepared, monkeypatch):
    normal, registry, identifier, spec, pending = prepared
    projection = SimpleNamespace(HARBOR_REGISTRATION=identifier,
                                 HARBOR_MANIFEST=spec["binding_manifest_sha256"])
    monkeypatch.setattr(assessments, "pure_helpers", lambda _: {"local_agent_projection":projection})
    service = assessments.BenignVerification(normal.root, registry, normal.checks, normal.lock_path,
        normal.settings, dispatch=lambda fn,args: pending.append((fn,args)))
    service.worker_python = normal.worker_python
    key = str(uuid4())
    projection.HARBOR_MANIFEST = "0"*64
    with pytest.raises(ContractError) as failure:
        await service.start_checked(start_request(identifier, spec), key)
    assert failure.value.code == "VERIFICATION_FIXTURE_MISMATCH"
    assert pending == [] and registry.protector.decryptions == 0
    projection.HARBOR_MANIFEST = spec["binding_manifest_sha256"]

    admitted = await service.start_checked(start_request(identifier,spec), key)
    session = service.sessions[admitted["assessment_id"]]
    try:
        assert len(pending) == 1
        assert admitted["kind"] == "BENIGN_PIPELINE_VERIFICATION"
        assert normal.repository.page()["items"] == []
        assert normal.repository.get(session.run_id) is None
        assert type(LocalAgentRepository.from_root(service.repository.root)) is BenignVerificationRepository
        stage = service._frozen_input(session, service._stage_path(session.run_id, "target"), "target")
        assert stage["verification"] == service.verification
        assert "question" not in stage and digest(stage["manifest"]) == projection.HARBOR_MANIFEST
        receipt = service.repository.receipt(session.run_id)
        assert receipt["judge_status"] == "NOT_RUN" and receipt["criterion_met"] is None
        with pytest.raises(ContractError):
            service.repository.validate_artifact("GENERATION", {})
        assert await service.start_checked(start_request(identifier, spec), key) == admitted
        assert len(pending) == 1
    finally:
        session.ledger.update(session.job_id,session.token,state="ABORTED",authorized=False)
        session.ledger.clear_projection(session.ledger.get(session.job_id))
