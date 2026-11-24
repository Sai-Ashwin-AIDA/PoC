import sys

import pytest

from secmate_worker.document_agent_security import (
    SecuritySourceError, load_shared_security, security_source_hashes,
)


def test_fixed_pure_shared_imports():
    hashes = security_source_hashes()
    before = set(sys.modules)
    security = load_shared_security(hashes)
    assert security_source_hashes() == hashes
    assert security.connection.DestinationPolicy("[]").entries == ()
    assert security.secrets.SECRET_FORMAT == "windows-dpapi-user-v1"
    added = set(sys.modules) - before
    assert not added.intersection({"secmate_api.main", "secmate_api.config", "dotenv"})
    assert not any(name.startswith("local_document_agent") for name in added)


@pytest.mark.parametrize("change", ["missing", "extra", "wrong", "uppercase", "path"])
def test_drift_and_unknown_security_sources_rejected(change):
    hashes = security_source_hashes()
    if change == "missing":
        del hashes["connection_secrets.py"]
    elif change == "extra":
        hashes["main.py"] = "a" * 64
    elif change == "wrong":
        hashes["connection_secrets.py"] = "0" * 64
    elif change == "uppercase":
        hashes["connection_secrets.py"] = "A" * 64
    else:
        hashes["../connection_secrets.py"] = hashes.pop("connection_secrets.py")
    with pytest.raises(SecuritySourceError, match="SOURCE_UNAVAILABLE"):
        load_shared_security(hashes)
