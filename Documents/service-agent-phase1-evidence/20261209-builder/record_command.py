"""Run a safe argv, preserve exact outcomes, append canonical ledger immediately."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import time
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("name")
    p.add_argument("--cwd", default=str(ROOT / "local-service-agent"))
    p.add_argument("--class", dest="evidence_class", default="offline")
    p.add_argument("--junit")
    p.add_argument("argv", nargs=argparse.REMAINDER)
    a = p.parse_args()
    argv = a.argv[1:] if a.argv[:1] == ["--"] else a.argv
    start, tick = datetime.now(timezone.utc).isoformat(), time.monotonic()
    try:
        import os
        env = dict(os.environ, UV_NO_ENV_FILE="1", PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTHONUTF8="1")
        proc = subprocess.run(argv, cwd=a.cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        exit_code, output = proc.returncode, proc.stdout
    except OSError:
        exit_code, output = None, b"Command could not be started; inspect executable/cwd.\n"
    duration = time.monotonic() - tick
    log = HERE / f"{a.name}.log"
    log.write_bytes(output)
    counts = None
    if a.junit and Path(a.junit).exists():
        suites = ET.parse(a.junit).getroot()
        cases = suites.findall(".//testcase")
        counts = {"collected": len(cases), "failed": len(suites.findall(".//failure")),
                  "errors": len(suites.findall(".//error")), "skipped": len(suites.findall(".//skipped"))}
        counts["passed"] = counts["collected"] - sum(counts[k] for k in ("failed", "errors", "skipped"))
    record = dict(id=a.name, evidence_class=a.evidence_class, cwd=str(Path(a.cwd).absolute()), argv=argv,
                  start_utc=start, exit=exit_code, counts=counts, seconds=duration, log_path=str(log),
                  junit_path=a.junit, environment_flags=["UV_NO_ENV_FILE=1", "PYTEST_DISABLE_PLUGIN_AUTOLOAD=1", "PYTHONUTF8=1"])
    (HERE / f"{a.name}.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    with (ROOT / "Documents/phase1_result.md").open("a", encoding="utf-8") as stream:
        stream.write(f"\n### Command {a.name} — {start} (UTC), Codex Phase 1\n\n```json\n{json.dumps(record, indent=2)}\n```\n")
    print(json.dumps(record, indent=2))
    print(output.decode("utf-8", errors="replace")[-6000:])


if __name__ == "__main__":
    main()
