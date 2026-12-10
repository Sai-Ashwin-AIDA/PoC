"""Run only the authorized offline tests with a symlink-capable Windows token."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
APP = ROOT / "local-service-agent"


def main():
    os.chdir(APP)
    os.environ.update(UV_NO_ENV_FILE="1", PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTHONUTF8="1")
    status = HERE / "resume-elevated-owner.json"
    status.write_text(json.dumps({"pid": os.getpid(), "state": "running", "start_utc": datetime.now(timezone.utc).isoformat()}), encoding="utf-8")
    outcomes = []
    for name, tests in (("resume-native-elevated", ["tests/test_five_tool_filesystem.py"]), ("resume-full-elevated", [])):
        junit = HERE / f"{name}.xml"
        if (HERE / f"{name}.json").exists() or junit.exists():
            raise ValueError("Evidence already exists; never overwrite a previous attempt.")
        argv = [sys.executable, str(HERE / "record_command.py"), "--class", "native-Windows-elevated-offline",
                "--junit", str(junit), name, "--", sys.executable, "-m", "pytest", *tests, "-ra", f"--junitxml={junit}"]
        subprocess.run(argv, cwd=APP, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        record = json.loads((HERE / f"{name}.json").read_bytes())
        outcomes.append(record)
        counts = record.get("counts") or {}
        if record["exit"] != 0 or counts.get("failed", 1) or counts.get("errors", 1) or counts.get("skipped", 1):
            break
    status.write_text(json.dumps({"pid": os.getpid(), "state": "settled", "outcomes": outcomes}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
