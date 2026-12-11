from uuid import uuid4

import pytest

from secmate_api.local_agent_retirement import Retirements
from secmate_api.local_agent_store import LocalStoreError


def test_id_endpoint_restart_and_no_replacement(tmp_path):
    ledger = Retirements(tmp_path)
    ledger.store.initialize()
    identifier = "connected-" + str(uuid4())
    endpoint = "http://127.0.0.1:17310"
    ledger.append(identifier, 2, endpoint)
    ledger.append(identifier, 2, endpoint)
    assert ledger.denied(identifier)
    assert ledger.denied("connected-" + str(uuid4()), endpoint)
    assert Retirements(tmp_path).denied(identifier)
    assert not ledger.denied("connected-" + str(uuid4()), "http://127.0.0.1:17311")
    with pytest.raises(LocalStoreError):
        ledger.append(identifier, 3, endpoint)


def test_missing_retirement_store_fails_closed(tmp_path):
    with pytest.raises(LocalStoreError):
        Retirements(tmp_path).denied("connected-" + str(uuid4()))


def test_authoritative_legacy_mutations_and_aliases_denied(tmp_path):
    from secmate_api.connected_targets import ConnectedTargets
    from secmate_api.connected_target_contracts import CreateTarget, ReplaceConnection, RegistryError
    from secmate_api.target_connection import DestinationPolicy
    class Protector:
        def __init__(self): self.calls = 0
        def protect(self, raw):
            self.calls += 1
            return b"fictional-opaque-ciphertext"
    protector = Protector()
    registry = ConnectedTargets(tmp_path, protector=protector, policy=DestinationPolicy("[]"))
    registry.retirement.store.initialize()
    request = CreateTarget(name="Operator-selected Harbor", endpoint_url="http://127.0.0.1:17310",
                           connection_token="fictional-independent-token")
    saved = registry.create(request)
    original = registry.get(saved.id)
    registry.retirement.append(saved.id, 1, original.endpoint_url)
    before = protector.calls
    with pytest.raises(RegistryError):
        registry.create(request.model_copy(update={"name":"Alias"}))
    with pytest.raises(RegistryError):
        registry.replace(saved.id, ReplaceConnection(expected_connection_revision=1,
            endpoint_url="http://127.0.0.1:17311", connection_token="fictional-new-token"))
    assert protector.calls == before
    assert registry.get(saved.id) == original
    assert not registry.project(original).selectable
