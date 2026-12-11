import json
from pathlib import Path

import pytest

from secmate_api.local_agent_contracts import V, ContractError, Schemas
from secmate_api.local_agent_registrations import Registrations


class FictionalProtector:
    def __init__(self): self.decryptions = 0
    def protect(self, value): return b"fictional-protected-ciphertext"
    def unprotect(self, value):
        self.decryptions += 1
        raise AssertionError("Read/list must not decrypt.")


def request(endpoint="http://127.0.0.1:17310"):
    return dict(protocol=V, name="Fictional target", endpoint_url=endpoint,
                connection_token="fictional-token", description=None)


def metadata():
    root = Path(__file__).resolve().parents[3]
    return json.loads((root / "contracts/secmate-local-agent-http-v1/fixtures/fictional-1.json").read_text())["metadata"]


def test_fresh_save_check_revision_and_no_decryption(tmp_path):
    protector = FictionalProtector()
    registry = Registrations(tmp_path, protector=protector)
    assert registry.page()["items"] == []
    assert not registry.store.directory.exists()
    value = registry.create(request())
    assert value["connection_status"] == "NOT_CHECKED"
    assert value["metadata"] is None and not value["assessment_ready"]
    assert "connection_token" not in value and "ciphertext" not in value
    checked = registry.settle_check(value["id"], 1, "a"*64, metadata=metadata())
    assert checked["connection_status"] == "CONNECTED"
    assert checked["owner_approval"]["status"] == "NOT_REVIEWED"
    replaced = registry.replace(value["id"], dict(protocol=V, expected_connection_revision=1,
        endpoint_url=value["endpoint_url"], connection_token=None))
    assert replaced["connection_revision"] == 2 and replaced["metadata"] is None
    with pytest.raises(ContractError):
        registry.settle_check(value["id"], 1, "a"*64, metadata=metadata())
    with pytest.raises(ContractError):
        registry.replace(value["id"], dict(protocol=V, expected_connection_revision=2,
            endpoint_url="http://127.0.0.1:17311", connection_token=None))
    assert protector.decryptions == 0


def test_pagination_not_registration_capacity(tmp_path):
    registry = Registrations(tmp_path, protector=FictionalProtector())
    for index in range(33):
        registry.create(request(f"http://127.0.0.1:{18000+index}"))
    first = registry.page()
    assert len(first["items"]) == 32 and first["next_cursor"]
    second = registry.page(cursor=first["next_cursor"])
    assert len(second["items"]) == 1 and second["next_cursor"] is None
    assert not set(x["id"] for x in first["items"]) & {x["id"] for x in second["items"]}


def test_independent_shape_and_readiness_validation():
    schemas = Schemas()
    value = metadata()
    schemas.validate("Metadata", value)
    with pytest.raises(ContractError):
        schemas.validate("Metadata", value | {"unexpected":True})
    bad = value | {"admission": value["admission"] | {"execution_ready":True}}
    with pytest.raises(ContractError):
        schemas.validate("Metadata", bad)
    with pytest.raises(ContractError):
        schemas.validate("Metadata", value | {"execution":value["execution"] | {"turns":True}})
