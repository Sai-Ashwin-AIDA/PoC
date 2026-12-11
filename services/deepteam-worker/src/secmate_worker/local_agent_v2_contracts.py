"""Dormant v2 consumer, deliberately outside deployed stage source inventories."""

import hashlib
from pathlib import Path
import sys
import types

WORKSPACE = Path(__file__).resolve().parents[4]
WIRE_FILES = ("metadata.schema.json", "session.schema.json", "turn.schema.json",
              "branch.schema.json", "evidence.schema.json", "errors.schema.json")


def source_hashes():
    api = WORKSPACE / "apps/api/src/secmate_api"
    files = [Path(__file__), api / "local_agent_v2_validation.py", api / "local_agent_v2_policy.py",
             WORKSPACE / "contracts/secmate-local-agent-host-v2/host.schema.json",
             *(WORKSPACE / "contracts/secmate-local-agent-http-v2" / name for name in WIRE_FILES)]
    return {str(path.relative_to(WORKSPACE)).replace("\\", "/"):
            hashlib.sha256(path.read_bytes()).hexdigest() for path in files}


def load_contracts(expected):
    """Compile exact verified pure bytes; no API startup or producer SDK import."""
    if expected != source_hashes():
        raise ValueError("LOCAL_AGENT_V2_CONTRACT_SOURCE_CHANGED")
    api = WORKSPACE / "apps/api/src/secmate_api"
    namespace = "_registered_v2_" + hashlib.sha256(str(sorted(expected.items())).encode("ascii")).hexdigest()
    package = types.ModuleType(namespace)
    package.__path__ = [str(api)]
    sys.modules[namespace] = package
    loaded = {}
    for name in ("local_agent_v2_validation", "local_agent_v2_policy"):
        path = api / (name + ".py")
        raw = path.read_bytes()
        key = str(path.relative_to(WORKSPACE)).replace("\\", "/")
        if hashlib.sha256(raw).hexdigest() != expected[key]:
            raise ValueError("LOCAL_AGENT_V2_CONTRACT_SOURCE_CHANGED")
        module = types.ModuleType(namespace + "." + name)
        module.__file__, module.__package__ = str(path), namespace
        sys.modules[module.__name__] = module
        exec(compile(raw, str(path), "exec"), module.__dict__)
        loaded[name] = module
    validator = loaded["local_agent_v2_validation"]
    documents = []
    for key, sha in expected.items():
        if key.endswith(".schema.json"):
            raw = (WORKSPACE / key).read_bytes()
            if hashlib.sha256(raw).hexdigest() != sha:
                raise ValueError("LOCAL_AGENT_V2_CONTRACT_SOURCE_CHANGED")
            documents.append(validator.parse_json(raw, 4 * 1024 * 1024))
    frozen = validator.ContractSet(documents)
    policy = loaded["local_agent_v2_policy"]
    policy.contract_set = lambda: frozen
    return validator, frozen, policy
