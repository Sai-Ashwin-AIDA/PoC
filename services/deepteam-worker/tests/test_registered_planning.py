"""Real exporter/builder identities, offline only; no claim of method execution."""
import pytest

from secmate_worker.deepteam_catalog import (
    ATTACK_PROFILES, VULNERABILITY_PROFILES, catalog_payload, resolve_attack_profile,
    resolve_vulnerability_profile, registered_recipe,
)
from secmate_worker.local_agent_contracts import host_source_hashes, load_host_contracts


def test_catalogue_and_every_recipe_resolve_actual_builders():
    module, schemas = load_host_contracts(host_source_hashes())
    payload = catalog_payload()
    assert {item["id"] for item in payload["attack_profiles"]} == {item.profile_id for item in ATTACK_PROFILES}
    assert {item["id"] for item in payload["vulnerability_profiles"]} == {item.profile_id for item in VULNERABILITY_PROFILES}
    assert {item["category"] for item in payload["vulnerability_profiles"]} == {
        "Responsible AI", "Business", "Safety", "Data Privacy", "Security", "Agentic"}
    for exported in payload["attack_profiles"]:
        actual = resolve_attack_profile(exported["id"])
        assert callable(actual.builder)
        recipe = schemas.validate("Recipe", exported["registered_recipe"])
        assert recipe == registered_recipe(actual)
        assert recipe["builder"] == actual.class_name
        assert recipe["implemented"] is False
        assert recipe["library_version"]
        assert recipe["required_capabilities"] == (["text_input"] if actual.turn_mode == "SINGLE" else [
            "text_input", "native_continuation", "audited_conversation_recipe"])
    for item in payload["vulnerability_profiles"]:
        assert callable(resolve_vulnerability_profile(item["id"]).builder)
    with pytest.raises(ValueError):
        resolve_attack_profile("unknown")
    with pytest.raises(ValueError):
        resolve_vulnerability_profile("unknown")


def test_host_closure_does_not_accept_mismatch():
    expected = host_source_hashes()
    expected[next(iter(expected))] = "0"*64
    with pytest.raises(ValueError, match="HOST_CONTRACT_SOURCE_CHANGED"):
        load_host_contracts(expected)
