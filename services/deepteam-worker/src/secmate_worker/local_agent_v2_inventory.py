"""Explicit source-only inventory for the dormant injected B2 execution closure."""

import hashlib
import stat
from importlib import metadata
from pathlib import Path
from .local_agent_v2_dependencies import installed_closures
from .runtime_policy import validate_installed_frameworks


def application_inventory():
    root = Path(__file__).resolve().parents[4]
    installed = {item.metadata["Name"].lower().replace("_", "-"): item
                 for item in metadata.distributions(
                     path=[str(root / "services/deepteam-worker/.venv/Lib/site-packages")])}
    resolve_distribution = lambda name: installed[name.lower().replace("_", "-")]
    validate_installed_frameworks(distribution_resolver=resolve_distribution)
    paths = set((root / "services/deepteam-worker/src/secmate_worker").rglob("*.py"))
    for relative in ("local-agent-adapter/src", "local-document-agent/src", "examples/langchain-counter-agent/src"):
        paths.update((root / relative).rglob("*.py"))
    for name in ("local_agent_v2_store", "local_agent_v2_execution", "local_agent_v2_policy",
                 "local_agent_v2_validation", "local_agent_v2_publication", "local_agent_v2_handoff",
                 "local_agent_v2_managed_recovery",
                 "local_agent_v2_failure_publication",
                 "connected_assessment_handoff", "connected_target_contracts", "connection_secrets",
                 "target_connection", "local_agent_campaigns", "jobs", "run_store"):
        paths.add(root / "apps/api/src/secmate_api" / (name + ".py"))
    # Offline managed-path tests execute this explicitly frozen provider/stdio
    # boundary, not an unfrozen dynamic module supplied by an operator request.
    paths.add(root / "services/deepteam-worker/tests/v2_managed_path_fixture.py")
    for name in ("native_v2_stdio_fixture.py", "test_two_native_bindings_v2.py",
                 "test_lifecycle_v2.py", "test_v2_gateway_runtime.py"):
        paths.add(root / "local-agent-adapter/tests" / name)
    paths.add(root / "local-agent-adapter/v2_contract_vectors.py")
    paths.add(root / "contracts/secmate-local-agent-host-v2/recipes.json")
    for relative in ("contracts/secmate-local-agent-http-v2", "contracts/secmate-local-agent-host-v2"):
        paths.update((root / relative).glob("*.schema.json"))
        paths.update((root / relative / "fixtures").glob("*.json"))
    packages = {}
    for distribution in ("deepteam", "deepeval"):
        selected_distribution = resolve_distribution(distribution)
        packages[distribution] = selected_distribution.version
        # Complete framework source/binary bytes are already in the controller's
        # read-locked dependency closure. Re-reading those same immutable SDK
        # files at every local transition adds cost, not additional provenance.
    if len(paths) > 10000:
        raise ValueError("Runtime inventory exceeds its explicit source bound.")
    # Validate each directory once per inventory, not once per descendant file.
    # Do not cache mutable metadata or hashes between authorization checks.
    closure = paths | {parent for path in paths for parent in path.parents}
    for path in closure:
        info = path.lstat()
        if (stat.S_ISLNK(info.st_mode) or
                getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise ValueError("Runtime source reparse boundary.")
    hashes = {}
    for path in sorted(paths):
        hashes[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    return dict(source_sha256s=hashes, installed_framework_versions=packages)


def source_inventory():
    root = Path(__file__).resolve().parents[4]
    return dict(**application_inventory(), installed_dependency_closures=installed_closures(root))
