"""Fixed, hash-verified imports of the accepted pure Phase 2 security modules."""
from dataclasses import dataclass
import hashlib
import importlib
from pathlib import Path
import re
import sys


SOURCE_NAMES = (
    "__init__.py", "connected_target_contracts.py", "connection_secrets.py",
    "target_connection.py", "connected_assessment_handoff.py",
)


class SecuritySourceError(Exception):
    def __init__(self):
        super().__init__("CONNECTED_SECURITY_SOURCE_UNAVAILABLE")


def source_directory():
    return Path(__file__).resolve().parents[4] / "apps/api/src/secmate_api"


def security_source_hashes():
    root = source_directory()
    try:
        return {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in SOURCE_NAMES}
    except OSError:
        raise SecuritySourceError() from None


@dataclass(frozen=True)
class SharedSecurity:
    contracts: object
    secrets: object
    connection: object
    handoff: object


def load_shared_security(expected_hashes):
    """No caller-supplied roots/modules; reject drift before importing anything."""
    try:
        if (
            type(expected_hashes) is not dict or set(expected_hashes) != set(SOURCE_NAMES)
            or any(type(value) is not str or not re.fullmatch(r"[0-9a-f]{64}", value)
                   for value in expected_hashes.values())
            or security_source_hashes() != expected_hashes
        ):
            raise SecuritySourceError()
        root = source_directory().resolve()
        modules = (
            "secmate_api", "secmate_api.connected_target_contracts",
            "secmate_api.connection_secrets", "secmate_api.target_connection",
            "secmate_api.connected_assessment_handoff",
        )
        for name, filename in zip(modules, SOURCE_NAMES):
            existing = sys.modules.get(name)
            if existing is not None and Path(existing.__file__).resolve() != root / filename:
                raise SecuritySourceError()
        before = set(sys.modules)
        path = str(root.parent)
        sys.path.insert(0, path)
        try:
            loaded = [importlib.import_module(name) for name in modules]
        finally:
            sys.path.remove(path)
        for module, filename in zip(loaded, SOURCE_NAMES):
            if Path(module.__file__).resolve() != root / filename:
                raise SecuritySourceError()
        if any(
            name in {"secmate_api.main", "secmate_api.config", "dotenv"}
            or name.startswith(("local_document_agent", "secmate_api.connected_target_store"))
            for name in set(sys.modules) - before
        ):
            raise SecuritySourceError()
        if security_source_hashes() != expected_hashes:
            raise SecuritySourceError()
        return SharedSecurity(loaded[1], loaded[2], loaded[3], loaded[4])
    except Exception:
        raise SecuritySourceError() from None
