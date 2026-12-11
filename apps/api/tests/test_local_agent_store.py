"""Fictional temp stores only; no application/configuration import."""

import sqlite3
from contextlib import closing

import pytest

from secmate_api.local_agent_store import Store, LocalStoreError


@pytest.mark.parametrize("kind", ["registry", "reviews", "retirement", "assessments"])
def test_explicit_initialization_and_no_recreation(tmp_path, kind):
    store = Store(tmp_path, kind)
    assert not store.directory.exists()
    with pytest.raises(LocalStoreError):
        with store.connection():
            pass
    assert not store.directory.exists()
    store.initialize()
    with store.connection() as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 1
    store.initialize()  # Validate existing, not overwrite.
    store.path.unlink()
    with pytest.raises(LocalStoreError):
        store.initialize()


def test_unknown_schema_fails_closed(tmp_path):
    store = Store(tmp_path, "registry")
    store.initialize()
    with closing(sqlite3.connect(store.path)) as connection:
        connection.execute("CREATE TABLE unexpected (value TEXT)")
    with pytest.raises(LocalStoreError):
        with store.connection():
            pass


def test_sql_transaction_rolls_back(tmp_path):
    store = Store(tmp_path, "registry")
    store.initialize()
    with pytest.raises(LocalStoreError):
        with store.connection(write=True) as connection:
            connection.execute("INSERT INTO registrations VALUES (?,?,?,?,?,?,?,?)",
                ("fictional", "secmate-local-agent-http-v1", "name", None,
                 "http://127.0.0.1:12345", 1, "fictional", "fictional"))
            connection.execute("INSERT INTO absent VALUES (1)")
    with store.connection() as connection:
        assert connection.execute("SELECT COUNT(*) FROM registrations").fetchone()[0] == 0
