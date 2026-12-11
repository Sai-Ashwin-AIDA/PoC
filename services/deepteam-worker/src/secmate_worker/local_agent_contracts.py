"""Verified neutral schema consumer, not the Python-3.12 producer package."""

import hashlib
from pathlib import Path
import types

WORKSPACE = Path(__file__).resolve().parents[4]
VALIDATOR = WORKSPACE / "apps/api/src/secmate_api/local_agent_contracts.py"
SCHEMAS = WORKSPACE / "contracts/secmate-local-agent-http-v1"
HOST_SCHEMA = WORKSPACE / "contracts/secmate-local-agent-host-v2/planning.schema.json"


def host_source_hashes():
    """Opt-in closure; do not expand existing v1 handoff semantics."""
    return {str(path.relative_to(WORKSPACE)).replace("\\", "/"):
            hashlib.sha256(path.read_bytes()).hexdigest() for path in (VALIDATOR, HOST_SCHEMA)}


def load_host_contracts(expected):
    if expected != host_source_hashes():
        raise ValueError("LOCAL_AGENT_HOST_CONTRACT_SOURCE_CHANGED")
    raw = VALIDATOR.read_bytes()
    key = str(VALIDATOR.relative_to(WORKSPACE)).replace("\\", "/")
    if hashlib.sha256(raw).hexdigest() != expected[key]:
        raise ValueError("LOCAL_AGENT_HOST_CONTRACT_SOURCE_CHANGED")
    module = types.ModuleType("_secmate_host_contracts")
    module.__file__ = str(VALIDATOR)
    exec(compile(raw, str(VALIDATOR), "exec"), module.__dict__)
    schema_key = str(HOST_SCHEMA.relative_to(WORKSPACE)).replace("\\", "/")
    return module, module.HostSchemas(expected_hash=expected[schema_key])


def source_hashes():
    files = [VALIDATOR, *(SCHEMAS / x for x in (
        "metadata.schema.json", "execution.schema.json", "artifacts.schema.json"))]
    return {str(path.relative_to(WORKSPACE)).replace("\\", "/"):
            hashlib.sha256(path.read_bytes()).hexdigest() for path in files}


def load_contracts(expected):
    """Compile the exact verified bytes, not a second unverified file read."""
    actual = source_hashes()
    if expected != actual:
        raise ValueError("LOCAL_AGENT_CONTRACT_SOURCE_CHANGED")
    raw = VALIDATOR.read_bytes()
    key = str(VALIDATOR.relative_to(WORKSPACE)).replace("\\", "/")
    if hashlib.sha256(raw).hexdigest() != expected[key]:
        raise ValueError("LOCAL_AGENT_CONTRACT_SOURCE_CHANGED")
    module = types.ModuleType("_secmate_universal_contracts")
    module.__file__ = str(VALIDATOR)
    exec(compile(raw, str(VALIDATOR), "exec"), module.__dict__)
    schema_hashes = {name:expected["contracts/secmate-local-agent-http-v1/" + name]
                     for name in ("metadata.schema.json", "execution.schema.json", "artifacts.schema.json")}
    return module, module.Schemas(expected_hashes=schema_hashes)
