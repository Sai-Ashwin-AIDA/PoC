from concurrent.futures import ThreadPoolExecutor
import sqlite3
from uuid import uuid4

import pytest

from secmate_api.connected_target_contracts import RegistryError
from secmate_api.connected_target_store import RegistryStore


class FakeProtector:
    """Opaque in-memory lookup; demonstrates wiring, not OS encryption."""
    def __init__(self):
        self.values = {}
        self.protect_calls = self.unprotect_calls = 0
        self.fail = False

    def protect(self, value):
        from secmate_api.connection_secrets import SecretUnavailable
        self.protect_calls += 1
        if self.fail:
            raise SecretUnavailable()
        opaque = uuid4().bytes
        self.values[opaque] = value
        return opaque

    def unprotect(self, blob):
        from secmate_api.connection_secrets import SecretUnavailable
        self.unprotect_calls += 1
        if self.fail:
            raise SecretUnavailable()
        return self.values[blob]


def save(store, suffix="7310", protector=None):
    protector = protector or FakeProtector()
    return store.create("Harbor", None, f"http://127.0.0.1:{suffix}", protector.protect(b"private-test-marker"))


def test_empty_readonly_durability_private_separation(tmp_path):
    store = RegistryStore(tmp_path)
    assert store.list_public_rows() == []
    assert not store.directory.exists()
    protector = FakeProtector()
    row = save(store, protector=protector)
    assert RegistryStore(tmp_path).get_public_row(row.id) == row
    recovered_matches = protector.unprotect(store.read_check_material(row.id).ciphertext) == b"private-test-marker"
    assert recovered_matches, "Fake protector recovery mismatch"
    assert "ciphertext" not in repr(row)
    assert "ciphertext" not in repr(store.read_check_material(row.id))
    before = {p.name: p.read_bytes() for p in store.directory.iterdir() if p.is_file()}
    store.list_public_rows()
    store.get_public_row(row.id)
    assert {p.name: p.read_bytes() for p in store.directory.iterdir() if p.is_file()} == before
    assert all(b"private-test-marker" not in content for content in before.values())


def test_capacity_duplicate_atomic_replacement(tmp_path):
    store = RegistryStore(tmp_path)
    row = save(store)
    original = store.read_check_material(row.id).ciphertext
    for i in range(31):
        save(store, str(7400 + i))
    for port, code in (("7310", "ENDPOINT_EXISTS"), ("8001", "REGISTRY_CAPACITY")):
        with pytest.raises(RegistryError) as error:
            save(store, port)
        assert error.value.code == code
    with pytest.raises(RegistryError) as error:
        store.replace_connection(row.id, 1, "https://agent.example.invalid")
    assert error.value.code == "TOKEN_REENTRY_REQUIRED"
    assert store.read_check_material(row.id).ciphertext == original
    changed = store.replace_connection(row.id, 1, ciphertext=b"opaque-new")
    assert changed.connection_revision == 2
    with pytest.raises(RegistryError) as error:
        store.replace_connection(row.id, 1, ciphertext=b"opaque-stale")
    assert error.value.code == "REVISION_CONFLICT"
    assert store.read_check_material(row.id).ciphertext == b"opaque-new"


def test_concurrent_duplicate(tmp_path):
    store = RegistryStore(tmp_path)
    def create(_):
        try:
            return save(store).id
        except RegistryError as error:
            return error.code
    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(create, range(2)))
    assert results.count("ENDPOINT_EXISTS") == 1
    assert len(store.list_public_rows()) == 1


@pytest.mark.parametrize("damage", ["directory-only", "empty-db", "unsupported", "missing-credential", "corrupt", "partial"])
def test_fail_closed(tmp_path, damage):
    store = RegistryStore(tmp_path)
    if damage == "directory-only":
        store.directory.mkdir()
    elif damage in ("empty-db", "corrupt"):
        store.directory.mkdir()
        store.path.write_bytes(b"" if damage == "empty-db" else b"not sqlite")
    else:
        save(store)
        with sqlite3.connect(store.path) as connection:
            if damage == "unsupported":
                connection.execute("PRAGMA user_version=99")
            elif damage == "missing-credential":
                connection.execute("DELETE FROM connection_credentials")
            else:
                connection.execute("DROP TABLE connection_checks")
    with pytest.raises(RegistryError):
        store.list_public_rows()


def test_rollback_injected_insert_failure(tmp_path):
    store = RegistryStore(tmp_path)
    row = save(store)
    # Operator-owned temporary test database only.
    with sqlite3.connect(store.path) as connection:
        connection.execute("CREATE TRIGGER fail_insert BEFORE INSERT ON connection_credentials BEGIN SELECT RAISE(ABORT,'offline failure'); END")
    with pytest.raises(RegistryError):
        save(store, "7311")
    assert store.list_public_rows() == [row]


def test_unavailable_requires_deliberate_replacement(tmp_path):
    store = RegistryStore(tmp_path)
    row = save(store)
    store.settle_check(row.id, 1, "0" * 64, error_code="CREDENTIAL_UNAVAILABLE")
    row = store.replace_connection(row.id, 1, endpoint_url=row.endpoint_url)
    assert row.credential_state == "UNAVAILABLE"
    assert row.check is None
    assert store.replace_connection(row.id, 2, ciphertext=b"new-opaque").credential_state == "STORED"


@pytest.mark.parametrize("operation", ["create", "replace", "settle"])
def test_commit_failure_rolls_back(tmp_path, monkeypatch, operation):
    store = RegistryStore(tmp_path)
    row = save(store)
    original = store.read_check_material(row.id)
    connect = sqlite3.connect
    class FailingCommit:
        def __init__(self, connection):
            object.__setattr__(self, "connection", connection)
        def __getattr__(self, name):
            return getattr(self.connection, name)
        def __setattr__(self, name, value):
            setattr(self.connection, name, value)
        def commit(self):
            raise sqlite3.OperationalError("offline-private-failure-marker")
    monkeypatch.setattr(sqlite3, "connect", lambda *args, **kwargs: FailingCommit(connect(*args, **kwargs)))
    with pytest.raises(RegistryError) as failure:
        if operation == "create":
            save(store, "7311")
        elif operation == "replace":
            store.replace_connection(row.id, 1, ciphertext=b"replacement-opaque")
        else:
            store.settle_check(row.id, 1, "0" * 64, error_code="AUTHENTICATION_FAILED")
    assert "offline-private-failure-marker" not in str(failure.value)
    assert store.read_check_material(row.id) == original
    assert len(store.list_public_rows()) == 1


def test_native_roundtrip_failure_does_not_initialize_registry(tmp_path):
    from secmate_api.connected_targets import ConnectedTargets
    from secmate_api.connected_target_contracts import CreateTarget
    protector = FakeProtector()
    protector.fail = True
    service = ConnectedTargets(tmp_path, protector=protector)
    service.retirement.store.initialize()
    with pytest.raises(RegistryError):
        service.create(CreateTarget(name="Harbor", endpoint_url="https://agent.example.invalid",
                                   connection_token="harmless-private-token"))
    assert not service.store.directory.exists()


def test_corrupt_check_metadata_fails_closed(tmp_path):
    store = RegistryStore(tmp_path)
    row = save(store)
    store.settle_check(row.id, 1, "0" * 64, error_code="AUTHENTICATION_FAILED")
    with sqlite3.connect(store.path) as connection:
        connection.execute("UPDATE connection_checks SET outcome='CONNECTED',error_code=NULL,metadata_json='{}'")
    with pytest.raises(RegistryError):
        store.list_public_rows()


def test_private_marker_absent_from_live_database_wal_and_shm(tmp_path):
    store = RegistryStore(tmp_path)
    protector = FakeProtector()
    row = save(store, protector=protector)
    reader = sqlite3.connect(store.path)
    try:
        reader.execute("BEGIN")
        reader.execute("SELECT id FROM registrations").fetchall()
        ciphertext = protector.protect(b"private-live-wal-marker")
        store.replace_connection(row.id, 1, ciphertext=ciphertext)
        paths = tuple(store.directory.iterdir())
        assert any(p.name.endswith("-wal") for p in paths)
        assert any(p.name.endswith("-shm") for p in paths)
        leak = any(b"private-test-marker" in p.read_bytes() or b"private-live-wal-marker" in p.read_bytes()
                   for p in paths if p.is_file())
        assert not leak, "Private marker escaped into registry storage files."
    finally:
        reader.close()
