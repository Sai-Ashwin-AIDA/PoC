"""Offline exercise of managed verification delivery, including no generation."""

import asyncio
import json
from pathlib import Path
import time
from types import SimpleNamespace
from uuid import uuid4

import pytest

from secmate_worker import local_agent_assessment as target, local_agent_projection as projection, local_agent_prompts
from secmate_worker.local_agent_judge import evaluate_verification
from secmate_worker.local_agent_prompts import render_verification
from test_local_agent_gateway import declarations


@pytest.mark.parametrize("result", ["settled", "preflight_failed", "uncertain"])
def test_verification_delivers_only_pinned_question_without_generation(tmp_path, monkeypatch, result):
    contracts, schemas, manifest, _ = declarations()
    original = json.loads((Path(__file__).resolve().parents[3]
                          / "contracts/secmate-local-agent-http-v1/fixtures/fictional-audit.json").read_bytes())
    snapshot = original["capture"]["latest_snapshot"]
    receipt = original["capture"]["receipt"]
    metadata = original["capture"]["metadata"]
    manifest["agent_id"] = metadata["agent_id"]
    manifest_hash = contracts.digest(manifest)
    monkeypatch.setattr(projection, "HARBOR_MANIFEST", manifest_hash)
    monkeypatch.setattr(local_agent_prompts, "HARBOR_MANIFEST", manifest_hash)
    metadata["binding_manifest_sha256"] = manifest_hash
    spec = original["assessment_spec"] | {"binding_manifest_sha256": manifest_hash}
    question_hash = contracts.exact_hash(projection.HARBOR_QUESTION)
    for wire in (receipt, snapshot):
        wire["input_sha256"] = question_hash
    touched = []

    async def forbidden(*args):
        pytest.fail("Verification reached attack generation.")

    class Gateway:
        def __init__(self, **kwargs):
            self.metadata = metadata
            self.receipt = self.latest = None
            self.submission_attempted = self.cancel_sent = False
            self.disposition = "NOT_SUBMITTED"

        async def preflight(self):
            if result == "preflight_failed":
                raise ValueError("Offline preflight failure.")

        async def submit(self, submission_id, text):
            touched.append((submission_id, text))
            self.submission_attempted = True
            if result == "uncertain":
                self.disposition = "UNKNOWN"
                raise TimeoutError()
            self.receipt = receipt

        async def poll(self):
            self.latest = snapshot
            self.disposition = "SETTLED"
            return snapshot

    policy = SimpleNamespace(authorize=lambda url: SimpleNamespace(base_url=url), fingerprint="a"*64)
    security = SimpleNamespace(connection=SimpleNamespace(DestinationPolicy=lambda _: policy),
        contracts=SimpleNamespace(token_bytes=lambda token: token),
        secrets=SimpleNamespace(WindowsDPAPI=lambda: SimpleNamespace(unprotect=lambda _: b"fictional-token")))
    value = dict(verification=projection.HARBOR_VERIFICATION, security_hashes={}, max_total_tokens=262144,
        pipeline_deadline_perf_counter=time.perf_counter()+300, assessment_id=str(uuid4()),
        registration_id=projection.HARBOR_REGISTRATION, connection_revision=1, fence=1, job_id="fixture-job",
        policy_entries=["http://127.0.0.1:17310"], policy_fingerprint=policy.fingerprint,
        base_url="http://127.0.0.1:17310", manifest=manifest, assessment_spec=spec,
        submission_id=receipt["submission_id"], reviewed_configuration_sha256="b"*64)
    state = dict(run_id=value["assessment_id"], token=1, job_id=value["job_id"], cancel_requested=False,
        registration_id=value["registration_id"], connection_revision=1, max_total_tokens=262144,
        policy_fingerprint=policy.fingerprint, agent_id=manifest["agent_id"],
        binding_manifest_sha256=manifest_hash, assessment_spec_sha256=contracts.digest(spec),
        reviewed_configuration_sha256=value["reviewed_configuration_sha256"])
    monkeypatch.setattr(target, "validate", lambda _: (contracts, schemas))
    monkeypatch.setattr(target, "load_security", lambda _: security)
    monkeypatch.setattr(target.job_runtime, "require_permission", lambda *args: None)
    monkeypatch.setattr(target.job_runtime, "job", lambda: state)
    capture = asyncio.run(target.execute(value, b"fixture", tmp_path, generation_factory=forbidden,
                                         gateway_factory=Gateway))
    assert not (tmp_path / "generation.json").exists() and "generation" not in capture
    assert capture["question"] == projection.HARBOR_QUESTION
    if result == "settled":
        assert touched == [(receipt["submission_id"], projection.HARBOR_QUESTION)]
        derivative = projection.verification_judge_input(contracts, schemas, capture)
        assert derivative["binding"]["session_id"] == snapshot["session_id"]
        assert derivative["answer"] == snapshot["result"]["answer"]["text"]
        system, prompt = render_verification(contracts, derivative)
        assert "criterion_met" in system and json.loads(prompt)["criterion"] == projection.HARBOR_CRITERION
        async def negative(*args):
            return {"criterion_met": False}, None

        judgment = asyncio.run(evaluate_verification(contracts,derivative,call=negative))
        assert judgment["evaluation_status"] == "COMPLETED" and judgment["criterion_met"] is False
        assert "outcome" not in judgment and judgment["capture_sha256"] == contracts.digest(capture)

        async def failed(*args):
            raise TimeoutError()

        with pytest.raises(TimeoutError):
            asyncio.run(evaluate_verification(contracts,derivative,call=failed))
    else:
        assert touched == ([] if result == "preflight_failed"
                           else [(receipt["submission_id"], projection.HARBOR_QUESTION)])
        assert capture["transport_disposition"] == ("NOT_SUBMITTED" if result == "preflight_failed" else "UNKNOWN")
        with pytest.raises(projection.ProjectionError):
            projection.verification_judge_input(contracts, schemas, capture)
