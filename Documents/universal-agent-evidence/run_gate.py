"""Reproducible offline gate recorder. Does not read application dotenv files."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from datetime import datetime, timezone
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
COMPONENTS = {
    "inventory": ("local-inventory-agent", [[".venv/Scripts/python.exe", "-m", "pytest", "-ra"],
        ["uv", "lock", "--check", "--offline"], ["uv", "pip", "check", "--python", ".venv/Scripts/python.exe"]]),
    "document": ("local-document-agent", [[".tools/bin/uv.exe", "run", "--frozen", "--no-sync", "pytest", "-ra"],
        [".tools/bin/uv.exe", "lock", "--check", "--offline"], [".tools/bin/uv.exe", "pip", "check", "--python", ".venv/Scripts/python.exe"]]),
    "api": ("apps/api", [[".venv/Scripts/python.exe", "tests/phase2_driver.py", "-ra"]]),
    "worker": ("services/deepteam-worker", [[".venv/Scripts/python.exe", "tests/phase3_driver.py", "-ra"]]),
    "web": ("apps/web", [["npm.cmd", "test", "--", "--run", "--maxWorkers=4"], ["npm.cmd", "run", "build"]]),
    "diff": (".", [["git", "diff", "--check"]]),
}


def main():
    label = sys.argv[1]
    suffix = "-" + sys.argv[2] if len(sys.argv) > 2 else ""
    relative, commands = COMPONENTS[label]
    cwd = ROOT / relative
    environment = dict(os.environ, UV_NO_ENV_FILE="1", PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTHONUTF8="1")
    if label in {"api", "worker"}:
        # Their existing driver owns plugin loading and isolation.
        environment.pop("PYTEST_DISABLE_PLUGIN_AUTOLOAD", None)
    if label == "api":
        environment["SECMATE_UNIVERSAL_EVIDENCE_ROOT"] = str(OUT / ("native-public-" + uuid4().hex))
    if label == "worker":
        import xml.etree.ElementTree as ET
        junit = cwd / "artifacts/phase4-blocker-verification/p4b-dd8d4e21/memory-acceptance.xml"
        tree = ET.parse(junit)
        cases = list(tree.iter("testcase"))
        if len(cases) != 160 or any(c.find(n) is not None for c in cases for n in ("failure", "error", "skipped")):
            raise ValueError("Synthetic-memory acceptance JUnit does not satisfy the retained prerequisite.")
        evidence = cwd / "artifacts" / ("universal-agent-" + uuid4().hex) / "full-memory"
        environment["SYNCHAT_PHASE4_EVIDENCE_ROOT"] = str(evidence)
        environment["SYNCHAT_PHASE4_JUNIT"] = str(junit)
    records = []
    for index, command in enumerate(commands, 1):
        started = datetime.now(timezone.utc).isoformat()
        stamp = time.perf_counter()
        path = OUT / f"{label}{suffix}-{index}.log"
        with path.open("wb") as log:
            # npm's Windows launcher requires cmd.exe. Arguments are a fixed
            # test/build command, with no user content or environment values.
            actual = ["cmd.exe", "/d", "/c", *command] if command[0] == "npm.cmd" else command
            if "/" in actual[0]:
                actual = [str((cwd / actual[0]).resolve()), *actual[1:]]
            result = subprocess.run(actual, cwd=cwd, env=environment, stdout=log, stderr=subprocess.STDOUT)
        record = dict(cwd=str(cwd), command=command, started_at=started, exit=result.returncode,
                      seconds=round(time.perf_counter()-stamp, 3), log=str(path.relative_to(ROOT)))
        if label == "worker":
            record["synthetic_memory_evidence"] = environment["SYNCHAT_PHASE4_EVIDENCE_ROOT"]
            record["synthetic_memory_junit"] = environment["SYNCHAT_PHASE4_JUNIT"]
        if label == "api":
            record["native_public_evidence"] = environment["SECMATE_UNIVERSAL_EVIDENCE_ROOT"]
        records.append(record)
        (OUT / f"{label}{suffix}.json").write_text(json.dumps(records, indent=2), encoding="utf-8")
        print(json.dumps(record), flush=True)
    return int(any(r["exit"] for r in records))


if __name__ == "__main__":
    raise SystemExit(main())
