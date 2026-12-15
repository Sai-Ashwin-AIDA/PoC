import importlib
import inspect

import pytest
from pydantic import BaseModel

from secmate_worker.connected_deepteam import structured_mode_for_schema
from secmate_worker.connected_selection import (
    DETERMINISTIC_METHODS, MODEL_ENHANCEMENT_METHODS, SUPPORTED_METHODS,
    constructor_parameters,
)
from secmate_worker.deepteam_catalog import resolve_attack_profile


def native_schemas(method_id: str) -> list[type[BaseModel]]:
    attack = resolve_attack_profile(method_id).builder(None)
    package = attack.__class__.__module__.rsplit(".", 1)[0]
    try:
        module = importlib.import_module(package + ".schema")
    except ModuleNotFoundError:
        return []
    return sorted({
        value for value in vars(module).values()
        if inspect.isclass(value) and issubclass(value, BaseModel) and value is not BaseModel
    }, key=lambda value: value.__name__)


def test_all_22_supported_methods_have_an_explicit_bounded_generation_contract():
    assert len(SUPPORTED_METHODS) == 22
    assert set(SUPPORTED_METHODS) == set(DETERMINISTIC_METHODS) | set(MODEL_ENHANCEMENT_METHODS)
    for method in SUPPORTED_METHODS:
        parameters = constructor_parameters(method)
        if method in DETERMINISTIC_METHODS or method == "adversarial-poetry-v1":
            assert "max_retries" not in parameters
        else:
            assert parameters["max_retries"] == 1


@pytest.mark.parametrize("method", sorted(MODEL_ENHANCEMENT_METHODS))
def test_every_native_model_schema_has_a_deterministic_response_mode(method):
    schemas = native_schemas(method)
    assert schemas, f"{method} has no auditable native schema module"
    for schema in schemas:
        mode = structured_mode_for_schema(schema)
        assert mode in {"JSON_OBJECT", "JSON_SCHEMA"}
        if mode == "JSON_SCHEMA":
            fields = tuple(schema.model_fields)
            assert len(fields) == 1 and fields[0].startswith("is_")
            document = schema.model_json_schema()
            assert document.get("type") == "object"
            assert set(document.get("required", [])) == set(document.get("properties", {}))


def test_critic_complex_recommendation_contract_cannot_enter_boolean_schema_mode():
    from secmate_worker.connected_attack_critic import ConnectedCriticRecommendation

    assert structured_mode_for_schema(ConnectedCriticRecommendation) == "JSON_OBJECT"
