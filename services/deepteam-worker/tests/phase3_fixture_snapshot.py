"""Explicit offline-test bootstrap only. Never imported by product code."""
import hashlib
import importlib
import json
import os
from pathlib import Path
import sys


FILES = frozenset((
    "__init__.py", "__main__.py", "artifacts.py", "contracts.py",
    "evidence.py", "runtime.py", "store.py",
))
EXPECTED_IMPLEMENTATION_DIGEST = "d8b88b7b785f45df737a081ea25e5c920ad4d95492374f7bf0b3cbdd6d112317"


def activate_legacy_snapshot():
    setting = os.environ.get("SECMATE_PHASE3_LEGACY_SOURCE")
    if not setting:
        return
    snapshot = Path(setting).resolve()
    if snapshot.name != "synthetic_chatmate":
        raise RuntimeError("Invalid offline legacy snapshot.")
    actual_files = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in snapshot.glob("*.py")}
    canonical = json.dumps(actual_files, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    if set(actual_files) != FILES or hashlib.sha256(canonical.encode("ascii")).hexdigest() != EXPECTED_IMPLEMENTATION_DIGEST:
        raise RuntimeError("Offline legacy snapshot is not the frozen exact implementation.")
    existing = sys.modules.get("secmate_worker.synthetic_chatmate")
    if existing is not None:
        if Path(existing.__file__).resolve() != snapshot / "__init__.py":
            raise RuntimeError("Legacy implementation was imported before test snapshot isolation.")
        return
    import secmate_worker
    # Load the actual copied files. Do not spoof __file__, replace digests or
    # patch source readers. Other worker/connected modules remain in the checkout.
    secmate_worker.__path__.insert(0, str(snapshot.parent))
    legacy = importlib.import_module("secmate_worker.synthetic_chatmate")
    # All tracked child packages/data are copied by the offline driver. Never
    # fall through to checkout children: their physical parents would otherwise
    # disagree with the root module's exported source inventory.
    if Path(legacy.__file__).resolve() != snapshot / "__init__.py":
        raise RuntimeError("Offline exact legacy implementation was not loaded.")
