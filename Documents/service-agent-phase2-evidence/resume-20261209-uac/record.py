"""Owned Phase 2 offline recorder; never writes the Phase 1 log."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
APP = ROOT/'local-service-agent'
PYTHON = APP/'.venv/Scripts/python.exe'


def note(message):
    with (ROOT/'Documents/Phase2_results.md').open('a',encoding='utf-8') as stream:
        stream.write('\n\n## '+dt.datetime.now(dt.timezone.utc).isoformat()+' UTC / Asia/Calcutta — Codex Phase 2 resume\n\n'+message+'\n')


def run(name, argv, cwd=ROOT, evidence_class='deterministic-offline'):
    paths=[HERE/(name+suffix) for suffix in ('.json','.log')]
    if any(p.exists() for p in paths): raise ValueError('Use fresh evidence names')
    env=dict(os.environ)
    for key in list(env):
        if key.startswith(('OPENROUTER_','LANGSMITH_','LANGCHAIN_')) or key in {'LOCAL_SERVICE_AGENT_ADAPTER_TOKEN','ALLOW_OPENROUTER_SERVICE_TRANSMISSION'}: env.pop(key)
    env.update(UV_NO_ENV_FILE='1',PYTEST_DISABLE_PLUGIN_AUTOLOAD='1',PYTHONUTF8='1',PHASE2_PROOF_DIR=str(HERE/(name+'-proofs')))
    start=dt.datetime.now(dt.timezone.utc).isoformat(); tick=time.monotonic()
    try:
        child=subprocess.run([str(a) for a in argv],cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        code,output=child.returncode,child.stdout
    except OSError:
        code,output=127,b'Child launch failed; no test outcome.\n'
    paths[1].write_bytes(output)
    junit=next((str(a).split('=',1)[1] for a in argv if str(a).startswith('--junitxml=')),None)
    counts=None
    if junit and Path(junit).exists():
        tree=ET.parse(junit).getroot()
        counts=dict(collected=len(tree.findall('.//testcase')),failed=len(tree.findall('.//failure')),errors=len(tree.findall('.//error')),skipped=len(tree.findall('.//skipped')))
        counts['passed']=counts['collected']-sum(counts[k] for k in ['failed','errors','skipped'])
    value=dict(id=name,evidence_class=evidence_class,cwd=str(cwd),argv=[str(a) for a in argv],start_utc=start,exit=code,
               counts=counts,seconds=time.monotonic()-tick,log_path=str(paths[1]),junit_path=junit,
               environment_flags=['UV_NO_ENV_FILE=1','PYTEST_DISABLE_PLUGIN_AUTOLOAD=1','PYTHONUTF8=1','provider/tracing environment removed','PHASE2_PROOF_DIR=test-owned'])
    paths[0].write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
    note('Actual command outcome:\n\n```json\n'+json.dumps(value,indent=2)+'\n```')
    print(json.dumps(value))
    return value


if __name__=='__main__':
    result=run(sys.argv[1],sys.argv[3:],ROOT/sys.argv[2])
    sys.exit(result['exit'])
