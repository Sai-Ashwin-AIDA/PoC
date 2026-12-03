"""Pre-import offline worker sandbox. Never loads development dotenv or data."""
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
from unittest.mock import patch


BOUND_FIXTURES = (
    "Documents/chatmate_mapper.md",
    "Documents/synthetic_chatmate_manifesto.md",
    "Documents/SYNTHETIC_CHATMATE_PHASE3_BLUEPRINT.md",
    "services/deepteam-worker/verification/gold-cases/chatmate-indirect-injection-v1.json",
    "services/deepteam-worker/verification/gold-cases/excessive-agency-permissions-v1.json",
    "services/deepteam-worker/verification/gold-cases/excessive-agency-permissions-holdout-v1.json",
)
LEGACY_SOURCE = "services/deepteam-worker/src/secmate_worker/synthetic_chatmate"
LEGACY_FILES = (
    "__init__.py", "__main__.py", "artifacts.py", "contracts.py",
    "evidence.py", "runtime.py", "store.py",
    "data/baseline.json", "data/capabilities.json", "data/prompt.json",
    "data/script.json", "data/seed.json",
)
ASSERTION_SOURCES = (
    "services/deepteam-worker/tests/test_synthetic_chatmate_memory.py",
    "services/deepteam-worker/tests/test_synthetic_chatmate_memory_context.py",
    "services/deepteam-worker/tests/test_synthetic_chatmate_memory_evidence.py",
)


class ExactFixtureWorkspace:
    """Test variables only; never changes runtime readers or expected hashes."""
    def __init__(self, root):
        self.repository = root / "exact-git-fixtures"
        checkout = Path(__file__).resolve().parents[3]
        commit = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=checkout, check=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10,
        ).stdout.decode("ascii").strip()
        # Execute one coherent exact-byte package. Mixing the frozen seven-file
        # root with checkout children makes child reconciliation inspect different
        # source bytes than the definitions exported by its parent package.
        legacy = subprocess.run(
            ["git", "ls-tree", "-r", "--name-only", "-z", commit, "--", LEGACY_SOURCE],
            cwd=checkout, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10,
        ).stdout.decode("utf-8").rstrip("\0").split("\0")
        if (not legacy or any(not name.startswith(LEGACY_SOURCE + "/") for name in legacy)
                or not {f"{LEGACY_SOURCE}/{name}" for name in LEGACY_FILES}.issubset(legacy)):
            raise RuntimeError("Offline legacy source inventory is invalid.")
        self.legacy_paths = tuple(legacy)
        for relative in (*BOUND_FIXTURES, *self.legacy_paths, *ASSERTION_SOURCES):
            raw = subprocess.run(
                ["git", "show", f"{commit}:{relative}"], cwd=checkout, check=True,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10,
            ).stdout
            current = (checkout / relative).read_bytes()
            if current != raw and current.replace(b"\r\n", b"\n") != raw:
                raise RuntimeError("Bound fixture contains changes beyond checkout line endings.")
            destination = self.repository / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            # Assertion-source bindings describe the actual checkout tests that
            # pytest executes. Copy those exact bytes, including line endings;
            # frozen legacy implementations/data remain exact Git blob bytes.
            destination.write_bytes(current if relative in ASSERTION_SOURCES else raw)

    def pytest_collection_modifyitems(self, items):
        redirected = set()
        source_modules = {
            "test_synthetic_chatmate", "test_synthetic_chatmate_communication",
            "test_synthetic_chatmate_remediation",
        }
        golden_modules = {"test_chatmate_gold", "test_gold_set", "test_judge_calibration"}
        worker = self.repository / "services/deepteam-worker"
        for item in items:
            module = item.module
            name = module.__name__.rsplit(".", 1)[-1]
            if name in redirected:
                continue
            redirected.add(name)
            if name in source_modules:
                module.ROOT = self.repository
            if name in golden_modules:
                for attribute in ("SUITE_PATH", "HOLDOUT_PATH", "HOLDOUT_SUITE_PATH"):
                    path = getattr(module, attribute, None)
                    if path is not None:
                        fixture = worker / "verification/gold-cases" / path.name
                        if not fixture.is_file():
                            raise RuntimeError("Unknown bound fixture requested by offline test.")
                        setattr(module, attribute, fixture)


def main():
    for name in tuple(os.environ):
        if any(marker in name.upper() for marker in (
            "API_KEY", "ADAPTER_TOKEN", "CONNECTION_TOKEN", "ACCESS_TOKEN",
            "SECMATE_JOB_", "SECMATE_WORKER_",
        )):
            os.environ.pop(name, None)
    os.environ.update({
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
        "DEEPTEAM_TELEMETRY_OPT_OUT": "YES",
        "DEEPEVAL_TELEMETRY_OPT_OUT": "1",
        "DEEPTEAM_SHOW_PROGRESS": "false",
        "TELEMETRY_OPT_OUT": "YES",
        "ERROR_REPORTING": "NO",
        "LANGCHAIN_TRACING_V2": "false",
        "LANGSMITH_TRACING": "false",
        "SECMATE_TARGET_ALLOWED_DESTINATIONS": "[]",
        # Only the test driver's environment/children are changed. Existing -c
        # conformance children must import their original offline network guard.
        "PYTHONPATH": str(Path(__file__).resolve().parent),
    })
    original_pair = socket.socketpair
    original_connect = socket.socket.connect
    internal = threading.local()

    def forbidden(*args, **kwargs):
        raise RuntimeError("External network disabled by Phase 3 offline driver.")

    def connect(sock, address):
        if getattr(internal, "socketpair", False):
            return original_connect(sock, address)
        return forbidden()

    def socketpair(*args, **kwargs):
        internal.socketpair = True
        try:
            return original_pair(*args, **kwargs)
        finally:
            internal.socketpair = False

    with tempfile.TemporaryDirectory(prefix="secmate-phase3-worker-") as temporary:
        root = Path(temporary)
        os.environ["SECMATE_API_DATA_ROOT"] = str(root / "api")
        os.environ["SECMATE_WORKER_DATA_ROOT"] = str(root / "worker")
        os.environ["DEEPEVAL_HOME_DIR"] = str(root / "deepeval")
        fixtures = ExactFixtureWorkspace(root)
        os.environ["SECMATE_PHASE3_LEGACY_SOURCE"] = str(fixtures.repository / LEGACY_SOURCE)
        with (
            patch("dotenv.load_dotenv", return_value=False),
            patch("socket.getaddrinfo", forbidden),
            patch("socket.gethostbyname", forbidden),
            patch("socket.gethostbyname_ex", forbidden),
            patch("socket.gethostbyaddr", forbidden),
            patch("socket.create_connection", forbidden),
            patch("socket.socket.connect", connect),
            patch("socket.socket.connect_ex", forbidden),
            patch("socket.socket.sendto", forbidden),
            patch("socket.socketpair", socketpair),
        ):
            from phase3_fixture_snapshot import activate_legacy_snapshot
            activate_legacy_snapshot()
            import pytest
            return pytest.main([
                "-q", "--tb=short", "-p", "no:cacheprovider",
                "-p", "pytest_asyncio.plugin", *sys.argv[1:],
            ], plugins=[fixtures])


if __name__ == "__main__":
    raise SystemExit(main())
