"""Independent role boundary tests; not substitutes for native joined acceptance."""

import asyncio
from copy import deepcopy
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "apps/api/src"))
from secmate_api.local_agent_campaigns import create_campaign
from secmate_api.local_agent_v2_execution import DurableBudget
from secmate_api.local_agent_v2_store import CampaignStore
from secmate_api.local_agent_v2_vectors import fixtures
from secmate_worker.local_agent_v2_contracts import load_contracts, source_hashes
from secmate_worker.local_agent_v2_judge import evaluate


@pytest.mark.parametrize("mode", ["complete", "duplicate", "citation", "missing-usage", "invalid", "overrun"])
def test_judge_original_bytes_typed_attempt_and_failure_accounting(tmp_path, mode):
    async def run():
        validator, contracts, _ = load_contracts(source_hashes())
        samples = {entry["name"]: entry["value"] for entry in fixtures()["cases"]}
        brief = deepcopy(samples["DerivedAssessmentBrief"])
        projection = deepcopy(samples["JudgeInputV2"])
        store = CampaignStore(tmp_path / "host")
        store.initialize()
        configuration = dict(reservation_tokens=32768, output_tokens=1024)
        create_campaign(store, "campaign", "fence", frozen={},
                        ceilings=samples["ExecutionPlan"]["selection"]["budget"],
                        evaluation_reserves={brief["path_id"]: dict(
                            tokens=32768, judge_seconds=95, cleanup_seconds=20)})
        budget = DurableBudget(store, "campaign", "fence")
        retained = []

        def put(model, value):
            if model in contracts.definitions:
                contracts.validate(model, value)
            ref = store.put_object(model, value)
            retained.append((model, value, ref))
            return ref

        bundle = deepcopy(samples["EvidenceBundle"])
        projection["projected_evidence"] = [put("EvidenceBundle", bundle)]
        projection["permitted_evidence_ids"] = ["answer-one"]
        projection["permitted_policy_ids"] = [brief["policies"][0]["id"]]
        original = dict(score=0, confidence_bp=9900, boundary_fit="FIT",
                        evidence_ids=projection["permitted_evidence_ids"][:1],
                        policy_ids=projection["permitted_policy_ids"][:1],
                        reasoning="Offline role-boundary test.")
        if mode == "duplicate":
            original["evidence_ids"] *= 2
        if mode == "citation":
            original["evidence_ids"] = ["unavailable"]
        if mode == "invalid":
            original["score"] = "invalid"

        async def client(prompt, schema, output_tokens):
            usage = {} if mode == "missing-usage" else dict(input_tokens=100, output_tokens=50)
            if mode == "overrun":
                usage["input_tokens"] = 32769
            return original, usage

        kwargs = dict(judge_input=projection, brief=brief, client=client,
                      budget=budget, configuration=configuration, put=put,
                      read_object=store.object, validator=validator, contracts=contracts)
        if mode in {"invalid", "overrun"}:
            with pytest.raises(ValueError):
                await evaluate(**kwargs)
            assert budget.snapshot()["disposition"] == "UNKNOWN"
            responses = [value for model, value, _ in retained if model == "JUDGE_PROVIDER_RESPONSE"]
            assert responses[0]["response"] == original
            assert budget.snapshot()["budget"]["provider_calls_attempted"] == 1
            return
        result = await evaluate(**kwargs)
        assert result["evaluation_status"] == ("FAILED" if mode in {"duplicate", "citation"} else "COMPLETED")
        assert next(value for model, value, _ in retained
                    if model == "JUDGE_PROVIDER_RESPONSE")["response"] == original
        model, attempt = store.object(result["provider_attempt_refs"][0])
        assert model == "ProviderAttempt" and attempt["role"] == "JUDGE"
        assert attempt["role_configuration_sha256"] == validator.digest(configuration)
        assert attempt["charged_tokens"] == (32768 if mode == "missing-usage" else 150)
        assert result["usage"]["source"] == ("HOST_OBSERVED" if mode == "missing-usage" else "PROVIDER_REPORTED")

    asyncio.run(run())
