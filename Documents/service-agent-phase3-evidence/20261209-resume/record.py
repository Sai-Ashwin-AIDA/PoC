"""Phase 3 command recorder: no secrets as arguments; fresh evidence only."""
import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RESULTS = [ROOT / 'Documents/Phase3_results.md', ROOT / 'Documents/Phase2_results.md']


def note(message):
    for result_path in RESULTS:
      with result_path.open('a', encoding='utf-8') as stream:
        stream.write('\n\n## ' + dt.datetime.now(dt.timezone.utc).isoformat()
                     + ' UTC / Asia/Calcutta — Codex Phase 3 resume\n\n' + message + '\n')


def write(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')


def run(name, argv, cwd=ROOT, evidence_class='deterministic-offline'):
    destination = HERE / name
    if destination.with_suffix('.json').exists() or destination.with_suffix('.log').exists():
        raise ValueError('Fresh evidence name required')
    start, tick = dt.datetime.now(dt.timezone.utc).isoformat(), time.monotonic()
    env = dict(os.environ)
    env.update(UV_NO_ENV_FILE='1', PYTEST_DISABLE_PLUGIN_AUTOLOAD='1', PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')
    try:
        result = subprocess.run([str(a) for a in argv], cwd=cwd, env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        code, output = result.returncode, result.stdout
    except OSError:
        code, output = 127, b'Child launch failed; no test result.\n'
    # Known-configured-secret guard, in memory only. Never save secret hashes.
    from dotenv import dotenv_values
    secrets = []
    for app in ['local-service-agent', 'apps/api']:
        values = {**dotenv_values(ROOT / app / '.env', interpolate=False), **os.environ}
        secrets.extend(v for k, v in values.items() if v and any(x in k.upper() for x in ['API_KEY', 'ADAPTER_TOKEN', 'CONNECTION_TOKEN']))
    for secret in secrets:
        output = output.replace(secret.encode('utf-8'), b'[REDACTED]')
        output = output.replace(json.dumps(secret, ensure_ascii=True)[1:-1].encode(), b'[REDACTED]')
    log = destination.with_suffix('.log')
    log.write_bytes(output)
    junit = next((str(a).split('=', 1)[1] for a in argv if str(a).startswith(('--junitxml=', '--outputFile='))), None)
    counts = None
    if junit and Path(junit).exists():
        tree = ET.parse(junit).getroot()
        counts = dict(collected=len(tree.findall('.//testcase')), failed=len(tree.findall('.//failure')),
                      errors=len(tree.findall('.//error')), skipped=len(tree.findall('.//skipped')))
        counts['passed'] = counts['collected'] - sum(counts[k] for k in ['failed', 'errors', 'skipped'])
    value = dict(id=name, evidence_class=evidence_class, cwd=str(cwd), argv=[str(a) for a in argv],
                 start_utc=start, exit=code, counts=counts, seconds=time.monotonic()-tick,
                 log_path=str(log), junit_path=junit,
                 environment_flags=['UV_NO_ENV_FILE=1', 'PYTEST_DISABLE_PLUGIN_AUTOLOAD=1', 'PYTHONUTF8=1', 'PYTHONDONTWRITEBYTECODE=1'])
    write(destination.with_suffix('.json'), value)
    note('Actual command outcome:\n\n```json\n' + json.dumps(value, indent=2) + '\n```')
    print(json.dumps(value))
    return value


if __name__ == '__main__':
    sys.exit(run(sys.argv[1], sys.argv[3:], ROOT/sys.argv[2])['exit'])
