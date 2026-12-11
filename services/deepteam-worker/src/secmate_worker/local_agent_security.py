"""Fixed pure API security closure, compiled from verified bytes into its own namespace."""

import hashlib
from pathlib import Path
import sys
import types
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[4]/"apps/api/src/secmate_api"
NAMES = ("__init__.py","connected_target_contracts.py","connection_secrets.py",
         "target_connection.py","connected_assessment_handoff.py",
         "local_agent_contracts.py","local_agent_assessment_handoff.py")


def source_hashes():
    return {name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in NAMES}


def load(expected):
    if type(expected) is not dict or set(expected)!=set(NAMES) or source_hashes()!=expected:
        raise ValueError("LOCAL_AGENT_SECURITY_SOURCE_CHANGED")
    raw = {name:(ROOT/name).read_bytes() for name in NAMES}
    if any(hashlib.sha256(raw[name]).hexdigest()!=expected[name] for name in NAMES):
        raise ValueError("LOCAL_AGENT_SECURITY_SOURCE_CHANGED")
    namespace = "_secmate_local_security_"+hashlib.sha256(
        "".join(expected[name] for name in NAMES).encode("ascii")).hexdigest()
    package = types.ModuleType(namespace)
    package.__file__, package.__path__ = str(ROOT/"__init__.py"), [str(ROOT)]
    sys.modules[namespace] = package
    exec(compile(raw["__init__.py"],package.__file__,"exec"),package.__dict__)
    loaded = {}
    for filename in NAMES[1:]:
        stem = filename[:-3]
        name = namespace+"."+stem
        module = types.ModuleType(name)
        module.__file__, module.__package__ = str(ROOT/filename), namespace
        sys.modules[name] = module
        exec(compile(raw[filename],module.__file__,"exec"),module.__dict__)
        setattr(package,stem,module)
        loaded[stem] = module
    if source_hashes()!=expected:
        raise ValueError("LOCAL_AGENT_SECURITY_SOURCE_CHANGED")
    return SimpleNamespace(contracts=loaded["connected_target_contracts"],
        secrets=loaded["connection_secrets"],connection=loaded["target_connection"],
        handoff=loaded["local_agent_assessment_handoff"])
