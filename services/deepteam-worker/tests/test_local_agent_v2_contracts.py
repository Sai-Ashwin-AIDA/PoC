"""Dormant B1 consumer/source closure/requirements. No model or adapter delivery."""

import ast
from copy import deepcopy
import json
from pathlib import Path
import sys

import pytest

from secmate_worker import deepteam_catalog as catalogue
from secmate_worker.local_agent_v2_contracts import load_contracts, source_hashes
from secmate_worker.registered_recipe_requirements import payload, MULTI, PROVIDER_BOUNDS, VERIFIED_NATIVE_METHODS

ROOT = Path(__file__).resolve().parents[3]


def test_api_worker_wire_host_consumer_parity_and_no_startup_import():
    before = set(sys.modules)
    module, contracts, policy = load_contracts(source_hashes())
    assert not (set(sys.modules) - before) & {"secmate_api.main", "secmate_api.config",
                                             "secmate_local_agent_adapter.http"}
    for directory in ("secmate-local-agent-http-v2", "secmate-local-agent-host-v2"):
        vectors = json.loads((ROOT / "contracts" / directory / "fixtures/conformance.json").read_bytes())
        for case in vectors["cases"]:
            assert contracts.validate(case["name"], case["value"]) == case["value"], case["name"]
            with pytest.raises(module.V2ContractError):
                contracts.validate(case["name"], dict(case["value"], unreviewed_field="rejected"))
    assert policy.default_budget()["max_provider_calls"] == 24
    assert policy.default_budget("ADAPTIVE")["max_provider_calls"] == 48


def test_source_mismatch_fails_before_compiling_consumers():
    expected = source_hashes()
    expected[next(iter(expected))] = "0" * 64
    with pytest.raises(ValueError, match="V2_CONTRACT_SOURCE_CHANGED"):
        load_contracts(expected)


def test_verified_policy_uses_frozen_schemas_not_later_rereads(monkeypatch):
    module, contracts, policy = load_contracts(source_hashes())
    def forbidden(*args, **kwargs):
        raise AssertionError("An already verified policy must not reread schema bytes.")
    monkeypatch.setattr(Path, "read_bytes", forbidden)
    budget = policy.AggregateBudget(policy.default_budget(), evaluation_reserves={
        "path-one": dict(tokens=10000, judge_seconds=95, cleanup_seconds=20)})
    budget.enter_wait()
    budget.human_continue()
    assert budget.active_seconds_charged == budget.provider_calls_attempted == 0


def test_requirements_match_authoritative_catalogue_and_export_bytes():
    module, contracts, policy = load_contracts(source_hashes())
    data = payload()
    assert {item["recipe"]["recipe_id"] for item in data["methods"]} == {
        item.profile_id for item in catalogue.ATTACK_PROFILES}
    assert {item["id"] for item in data["risks"]} == {item.profile_id for item in catalogue.VULNERABILITY_PROFILES}
    assert {item["category"] for item in data["risks"]} == {
        "Responsible AI", "Business", "Safety", "Data Privacy", "Security", "Agentic"}
    for item in data["methods"]:
        recipe = contracts.validate("Recipe", item["recipe"])
        assert recipe["implemented"] is (recipe["recipe_id"] in VERIFIED_NATIVE_METHODS)
        # Audited pinned framework bounds exclude the independently protected
        # Judge. Uncertified methods still have no fabricated all-stage bound.
        assert item["resource_requirements"]["provider_calls"] == PROVIDER_BOUNDS.get(recipe["recipe_id"])
    raw = json.dumps(data, sort_keys=True, ensure_ascii=True, indent=2).encode("ascii") + b"\n"
    assert raw == (ROOT / "contracts/secmate-local-agent-host-v2/recipes.json").read_bytes()
    assert raw == json.dumps(payload(), sort_keys=True, ensure_ascii=True, indent=2).encode("ascii") + b"\n"
    assert len(VERIFIED_NATIVE_METHODS) == 16
    assert "tree-jailbreaking-v1" not in VERIFIED_NATIVE_METHODS
    # The older public planning schema intentionally cannot express native-v2
    # execution. Preserve that projection rather than relaxing its const False.
    assert all(item["registered_recipe"]["implemented"] is False
               for item in catalogue.catalog_payload()["attack_profiles"])


def test_requirements_are_for_the_actual_pinned_constructor_parameters():
    expected = {
        "crescendo-v1": dict(max_rounds=3, max_backtracks=1),
        "linear-jailbreaking-v1": dict(num_turns=3),
        "sequential-jailbreak-v1": dict(num_turns=3),
        "bad-likert-judge-v1": dict(num_turns=3, max_backtracks=1),
        "tree-jailbreaking-v1": dict(max_depth=2, branching_factor=2, max_runtime=180.0),
    }
    tree = ast.parse(Path(catalogue.__file__).read_text(encoding="utf-8"))
    found = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "AttackProfile":
            if node.args and isinstance(node.args[0], ast.Constant) and node.args[0].value in expected:
                builder = node.args[-1]
                assert isinstance(builder, ast.Lambda) and isinstance(builder.body, ast.Call)
                found[node.args[0].value] = {kw.arg: kw.value.value for kw in builder.body.keywords
                                           if isinstance(kw.value, ast.Constant)}
    assert set(found) == set(MULTI) == set(expected)
    for identifier, parameters in expected.items():
        assert {key: found[identifier][key] for key in parameters} == parameters


def test_tree_concrete_gaps_are_reported_without_serializing_or_truncating():
    module, contracts, policy = load_contracts(source_hashes())
    wire = json.loads((ROOT / "contracts/secmate-local-agent-http-v2/fixtures/conformance.json").read_bytes())
    host = json.loads((ROOT / "contracts/secmate-local-agent-host-v2/fixtures/conformance.json").read_bytes())
    metadata = next(case["value"] for case in wire["cases"] if case["name"] == "MetadataV2")
    selection = deepcopy(next(case["value"] for case in host["cases"] if case["name"] == "RunSelection"))
    tree = next(item for item in payload()["methods"] if item["recipe"]["recipe_id"] == "tree-jailbreaking-v1")
    selection.update(attack_profile_id="tree-jailbreaking-v1", turn_mode="MULTI", max_turns=3,
        execution_mode="ADAPTIVE", max_paths=2, coverage_policy="EXPANDED_HUMAN_CONTINUE")
    result = policy.negotiate(selection, tree["recipe"], metadata,
                              extra_requirements=tree["resource_requirements"])
    assert not result["executable"] and result["runtime_status"] == "B1_CONTRACTS_ONLY"
    assert "parallel_native_turns" in result["missing_capabilities"]
    assert dict(resource="concurrent_native_turns", required=4, available=1) in result["resource_gaps"]
    assert dict(resource="sessions", required=9, available=8) in result["resource_gaps"]
    assert dict(resource="branch_operations", required=20, available=16) in result["resource_gaps"]
    assert tree["recipe"]["turn_bound"] == 3 and tree["recipe"]["target_invocation_bound"] == 9
