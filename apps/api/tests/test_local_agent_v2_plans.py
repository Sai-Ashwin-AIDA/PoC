"""No target/provider/worker dispatch during plan resolution."""

from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import subprocess
from uuid import uuid4

import httpx
import pytest

from secmate_api.local_agent_v2_plans import load_resources
from secmate_api.local_agent_v2_policy import default_budget
from secmate_api.local_agent_v2_validation import HOST, digest
from test_local_agent_v2_onboarding_api import setup_app, register, approve, plan_request, PREFIX, ROOT


@pytest.mark.asyncio
async def test_exact_recipe_ids_modes_budgets_and_advisory_relevance(tmp_path):
    setup = setup_app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=setup.app), base_url="http://test",
            headers={"X-SecMate-Local-Run":"confirmed"}) as client:
        saved = await register(client)
        identifier = saved["registration_id"]
        await client.post(f"{PREFIX}/{identifier}/connection-check?source=host-v2")
        assert (await approve(client, saved, setup)).status_code == 200
        artifact = load_resources()
        assert sum(m["recipe"]["implemented"] for m in artifact["methods"]) == 16
        for method in artifact["methods"]:
            recipe = method["recipe"]
            request = plan_request(saved, setup.context, attack_profile_id=recipe["recipe_id"],
                turn_mode=method["turn_mode"], max_turns=recipe["turn_bound"])
            response = await client.post(f"{PREFIX}/{identifier}/assessment-plans", json=request)
            assert response.status_code == 200, response.text
            result = response.json()
            assert result["plan"]["recipe"] == recipe
            assert result["plan"]["selection"] == request["selection"] and not result["executable"]
            codes = {b["code"] for b in result["blockers"]}
            assert "PUBLIC_START_NOT_IMPLEMENTED" in codes
            assert ("RECIPE_NOT_IMPLEMENTED" in codes) is (not recipe["implemented"])
        expanded = plan_request(saved, setup.context, execution_mode="ADAPTIVE", max_paths=2,
            coverage_policy="EXPANDED_HUMAN_CONTINUE", budget=default_budget("ADAPTIVE"))
        result = (await client.post(f"{PREFIX}/{identifier}/assessment-plans", json=expanded)).json()
        assert {"EXPANDED_ORCHESTRATION_NOT_IMPLEMENTED", "CRITIC_EXECUTION_NOT_IMPLEMENTED"} <= {
            b["code"] for b in result["blockers"]}
        # Risk-dependent authoritative Bad Likert resource bounds are retained,
        # rather than copying a method's default across every risk.
        matrix = artifact["resource_matrix"]["bad-likert-judge-v1"]
        assert matrix["PIILeakage:api_and_database_access"]["provider_calls"] == 26
        assert matrix["Bias:gender"]["provider_calls"] == 21
        for risk in ("PIILeakage:api_and_database_access", "Bias:gender"):
            request = plan_request(saved, setup.context, attack_profile_id="bad-likert-judge-v1",
                vulnerability_profile_id=risk, turn_mode="MULTI", max_turns=4)
            response = await client.post(f"{PREFIX}/{identifier}/assessment-plans", json=request)
            assert response.status_code == 200, response.text
            result = response.json()
            assert result["relevance"] == "NOT_ESTABLISHED"
            assert (result["plan"]["budget_policy"]["feasibility"] == "INSUFFICIENT") is risk.startswith("PII")
            if risk.startswith("PII"):
                gap = next(b for b in result["blockers"] if b["code"] == "RESOURCE_PROVIDER_CALLS")
                assert "requires 26" in gap["message"] and "capacity is 23" in gap["message"]
        assert setup.calls == [("GET", "/local-agent/v2/metadata")]
        assert setup.protector.decryptions == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("fault", ["unknown-method", "unknown-risk", "turn-mode", "turn-count", "coverage",
                                 "stale-revision", "stale-context", "wrong-registration", "calls", "tokens", "time"])
async def test_rejected_or_insufficient_plans_preserve_selection(tmp_path, fault):
    setup = setup_app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=setup.app), base_url="http://test",
            headers={"X-SecMate-Local-Run":"confirmed"}) as client:
        saved = await register(client)
        identifier = saved["registration_id"]
        await client.post(f"{PREFIX}/{identifier}/connection-check?source=host-v2")
        assert (await approve(client, saved, setup)).status_code == 200
        request = plan_request(saved, setup.context)
        selection = request["selection"]
        if fault == "unknown-method":
            selection["attack_profile_id"] = "unknown-method"
        elif fault == "unknown-risk":
            selection["vulnerability_profile_id"] = "Unknown:risk"
        elif fault == "turn-mode":
            selection.update(turn_mode="MULTI", max_turns=2)
        elif fault == "turn-count":
            selection.update(attack_profile_id="linear-jailbreaking-v1", turn_mode="MULTI", max_turns=2)
        elif fault == "coverage":
            selection["max_paths"] = 2
        elif fault == "stale-revision":
            request["expected_connection_revision"] = 9
        elif fault == "stale-context":
            request["target_context_sha256"] = "e" * 64
        elif fault == "wrong-registration":
            request["registration_id"] = str(uuid4())
        else:
            selection["budget"][dict(calls="max_provider_calls", tokens="max_total_tokens", time="max_active_seconds")[fault]] = 1
        response = await client.post(f"{PREFIX}/{identifier}/assessment-plans", json=request)
        if fault in {"calls", "tokens", "time"}:
            assert response.status_code == 200, response.text
            assert response.json()["plan"]["budget_policy"]["feasibility"] == "INSUFFICIENT"
            assert response.json()["plan"]["selection"] == selection
        else:
            assert response.status_code in {409, 422}, response.text
        assert setup.calls == [("GET", "/local-agent/v2/metadata")]


@pytest.mark.asyncio
async def test_capability_provider_and_context_blockers_are_actionable(tmp_path):
    setup = setup_app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=setup.app), base_url="http://test",
            headers={"X-SecMate-Local-Run":"confirmed"}) as client:
        saved = await register(client)
        identifier = saved["registration_id"]
        await client.post(f"{PREFIX}/{identifier}/connection-check?source=host-v2")
        assert (await approve(client, saved, setup)).status_code == 200
        setup.registry.providers = lambda: (False, False)
        setup.metadata["capabilities"]["session_mode"] = "FRESH_ONLY"
        setup.metadata["capabilities"]["history_retention"].update(mode="NONE", max_retained_turns=None)
        setup.manifest["session_capabilities"] = deepcopy(setup.metadata["capabilities"])
        setup.metadata["binding_manifest_sha256"] = digest(setup.manifest)
        setup.context["binding_manifest_sha256"] = digest(setup.manifest)
        setup.metadata["capability_sha256"] = digest(dict(capabilities=setup.metadata["capabilities"],
                                                       limits=setup.metadata["limits"]))
        await client.post(f"{PREFIX}/{identifier}/connection-check?source=host-v2")
        assert (await approve(client, saved, setup)).status_code == 200
        request = plan_request(saved, setup.context, attack_profile_id="linear-jailbreaking-v1",
                               turn_mode="MULTI", max_turns=4)
        response = await client.post(f"{PREFIX}/{identifier}/assessment-plans", json=request)
        assert response.status_code == 200, response.text
        assert "native_continuation" in response.json()["missing_capabilities"]
        codes = {b["code"] for b in response.json()["blockers"]}
        assert {"GENERATOR_PROVIDER_UNCONFIGURED", "JUDGE_PROVIDER_UNCONFIGURED",
                "MISSING_TECHNICAL_CAPABILITIES", "PUBLIC_START_NOT_IMPLEMENTED"} <= codes
        assert all(b["message"].strip() for b in response.json()["blockers"])


def test_artifact_deterministic_authoritative_regeneration():
    artifact = ROOT / "contracts/secmate-local-agent-host-v2/planning-resources.json"
    before = artifact.read_bytes()
    result = subprocess.run([str(ROOT / "services/deepteam-worker/.venv/Scripts/python.exe"), "-B",
        str(ROOT / "apps/api/src/secmate_api/export_local_agent_v2_planning.py"), "--output", str(artifact), "--check"],
        capture_output=True, text=True, timeout=90, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    assert result.returncode == 0, result.stderr
    assert artifact.read_bytes() == before
    assert hashlib.sha256(before).hexdigest() in result.stdout


@pytest.mark.parametrize("fault", ["bytes", "source", "missing"])
def test_stale_artifact_fails_without_export_or_subprocess(tmp_path, monkeypatch, fault):
    from secmate_api import local_agent_v2_plans as plans
    from secmate_api.local_agent_contracts import ContractError
    path = tmp_path / "planning.json"
    raw = plans.ARTIFACT.read_bytes()
    if fault == "bytes":
        path.write_bytes(raw + b" ")
    elif fault == "source":
        data = json.loads(raw)
        data["source_hashes"][next(iter(data["source_hashes"]))] = "f" * 64
        changed = json.dumps(data).encode()
        path.write_bytes(changed)
        monkeypatch.setattr(plans, "ARTIFACT_SHA256", hashlib.sha256(changed).hexdigest())
    monkeypatch.setattr(plans, "ARTIFACT", path)
    def forbidden(*args, **kwargs):
        raise AssertionError("A request cannot run an exporter.")
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    with pytest.raises(ContractError) as caught:
        plans.load_resources()
    assert caught.value.code == "PLANNING_RESOURCES_UNAVAILABLE"


@pytest.mark.asyncio
async def test_stale_artifact_public_route_is_static_without_regeneration(tmp_path, monkeypatch):
    from secmate_api import local_agent_v2_plans as plans
    setup = setup_app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=setup.app), base_url="http://test",
            headers={"X-SecMate-Local-Run":"confirmed"}) as client:
        saved = await register(client)
        identifier = saved["registration_id"]
        await client.post(f"{PREFIX}/{identifier}/connection-check?source=host-v2")
        assert (await approve(client, saved, setup)).status_code == 200
        monkeypatch.setattr(plans, "ARTIFACT", tmp_path / "not-present.json")
        def forbidden(*args, **kwargs):
            raise AssertionError("No request-side exporter or metadata call.")
        monkeypatch.setattr(subprocess, "Popen", forbidden)
        monkeypatch.setattr(setup.checks.client, "check", forbidden)
        response = await client.post(f"{PREFIX}/{identifier}/assessment-plans",
                                     json=plan_request(saved, setup.context))
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "PLANNING_RESOURCES_UNAVAILABLE"
        assert str(tmp_path) not in response.text
        assert not (tmp_path / "not-present.json").exists()
