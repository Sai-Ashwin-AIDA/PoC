"""Retain exact offline gate metadata/logs without inheriting provider credentials."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

name, cwd, *argv = sys.argv[1:]
root = Path(__file__).resolve().parent
if (root / (name + ".json")).exists():
    raise SystemExit("Use a fresh gate name")
environment = dict(os.environ)
for key in tuple(environment):
    if any(marker in key.upper() for marker in ("API_KEY", "ADAPTER_TOKEN", "CONNECTION_TOKEN", "ACCESS_TOKEN")):
        environment.pop(key)
environment.update(PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTHONDONTWRITEBYTECODE="1", UV_NO_ENV_FILE="1", PYTHONUTF8="1")
started = datetime.now(timezone.utc).isoformat()
clock = time.perf_counter()
with (root / (name + ".log")).open("w", encoding="utf-8") as log:
    completed = subprocess.run(argv, cwd=cwd, env=environment, stdout=log, stderr=subprocess.STDOUT)
counts = None
xml = root / (name + ".xml")
if xml.exists():
    suites = ET.parse(xml).getroot()
    suites = [suites] if suites.tag == "testsuite" else list(suites.iter("testsuite"))
    counts = {key: sum(int(s.get(key, "0")) for s in suites) for key in ("tests", "failures", "errors", "skipped")}
    counts["passed"] = counts["tests"] - counts["failures"] - counts["errors"] - counts["skipped"]
result = dict(name=name, cwd=cwd, argv=argv, start_utc=started, exit=completed.returncode,
              seconds=time.perf_counter() - clock, counts=counts, log=str(root / (name + ".log")),
              junit=str(xml) if xml.exists() else None)
(root / (name + ".json")).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result))
raise SystemExit(completed.returncode)
