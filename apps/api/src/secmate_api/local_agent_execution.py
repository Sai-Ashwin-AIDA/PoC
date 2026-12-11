"""Fixed hash-verified pure worker helpers; never imports an agent or provider SDK."""

import hashlib
from pathlib import Path
import sys
import types

WORKSPACE = Path(__file__).resolve().parents[4]
WORKER_ROOT = WORKSPACE/"services/deepteam-worker"
SOURCE = WORKER_ROOT/"src/secmate_worker"
WORKER_NAMES = ("local_agent_contracts.py","local_agent_security.py","local_agent_stage.py",
                "local_agent_gateway.py","local_agent_projection.py","local_agent_judge.py",
                "local_agent_models.py","local_agent_prompts.py","local_agent_assessment.py",
                "model_profiles.py","contracts.py","runtime_policy.py","job_runtime.py")
SECURITY_NAMES = ("__init__.py","connected_target_contracts.py","connection_secrets.py",
                  "target_connection.py","connected_assessment_handoff.py",
                  "local_agent_contracts.py","local_agent_assessment_handoff.py")


def inventories():
    api = Path(__file__).resolve().parent
    contract_files = [api/"local_agent_contracts.py",*(WORKSPACE/"contracts/secmate-local-agent-http-v1"/name
        for name in ("metadata.schema.json","execution.schema.json","artifacts.schema.json"))]
    return dict(
        worker_hashes={name:hashlib.sha256((SOURCE/name).read_bytes()).hexdigest() for name in WORKER_NAMES},
        security_hashes={name:hashlib.sha256((api/name).read_bytes()).hexdigest() for name in SECURITY_NAMES},
        contract_hashes={str(path.relative_to(WORKSPACE)).replace("\\","/"):
                        hashlib.sha256(path.read_bytes()).hexdigest() for path in contract_files})


def pure_helpers(expected):
    if inventories()["worker_hashes"]!=expected:
        raise ValueError("Universal worker source changed.")
    namespace = "_local_agent_pure_"+hashlib.sha256("".join(expected[n] for n in WORKER_NAMES).encode()).hexdigest()
    package = types.ModuleType(namespace)
    package.__path__ = [str(SOURCE)]
    sys.modules[namespace] = package
    result = {}
    for name in ("local_agent_gateway","local_agent_models","local_agent_prompts","local_agent_projection"):
        filename = name+".py"
        raw = (SOURCE/filename).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=expected[filename]:
            raise ValueError("Universal helper source changed.")
        module = types.ModuleType(namespace+"."+name)
        module.__file__,module.__package__ = str(SOURCE/filename),namespace
        sys.modules[module.__name__] = module
        exec(compile(raw,module.__file__,"exec"),module.__dict__)
        result[name] = module
    return result
