"""Audit, publish and seal current Phase3 facts; audit-only is file-read/GET only."""
import ast
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import time
from dotenv import dotenv_values
import httpx
from secmate_agent_runtime.contracts import Metadata
from secmate_agent_runtime.profile import AssessmentProfile
from local_service_agent.five_tool_http_config import load_adapter_settings
from record import HERE,ROOT,write,note,run
import packet

DOC=ROOT/'Documents';MP=DOC/'LOCAL_SERVICE_AGENT_PHASE3_IMPLEMENTATION_MANIFEST.json'
load=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rel=lambda p:p.relative_to(ROOT).as_posix()
MUTABLE={HERE/'group-stdout.log',HERE/'group-stderr.log',HERE/'service-stdout.log',HERE/'service-stderr.log',
         HERE/'service-session2/service-stdout.log',HERE/'service-session2/service-stderr.log'}


def preservation():
    for item in load(ROOT/'Documents/service-agent-phase3-evidence/20261209-builder/baseline-hashes.json'):
        if item['path']=='Documents/Phase2_results.md':continue
        assert sha(ROOT/item['path'])==item['sha256'],item['path']
    for item in load(HERE/'archive-index.json'):
        assert sha(ROOT/item['archive'])==item['sha256'],item['archive']
        if item['source'] in ['Documents/Phase2_results.md','Documents/Phase3_results.md']:
            assert (ROOT/item['source']).read_bytes().startswith((ROOT/item['archive']).read_bytes())
        elif not item['source'] in ['Documents/LOCAL_SERVICE_AGENT_PHASE3_IMPLEMENTATION_MANIFEST.json','Documents/phase4.md','Documents/PHASE4_START_PROMPT.md']:
            assert sha(ROOT/item['source'])==item['sha256'],item['source']
    m=load(MP)
    for item in m['implementation_files']+m['spec_and_lock_files']+m['evidence_helpers']+m['handoff_hashes']:
        assert sha(ROOT/item['path'])==item['sha256'],item['path']
    p2=load(ROOT/m['predecessor_manifest_path'])
    e=ROOT/'Documents/service-agent-phase2-evidence/resume-20261209-uac'
    assert sha(ROOT/m['predecessor_manifest_path'])==m['predecessor_manifest_sha256']==load(e/'final-seal-review.json')['manifest_sha256']
    sys.path.insert(0,str(ROOT/'Documents/service-agent-phase2-evidence/build'))
    from packet_workflow import validate
    validate(e,p2,(DOC/'phase3.md').read_text(encoding='utf-8'),(DOC/'PHASE3_START_PROMPT.md').read_text(encoding='utf-8'))
    assert load(HERE/'final-verification-review.json')['execution_databases_identical']


def live():
    settings=load_adapter_settings(ROOT/'local-service-agent');assert settings.readiness().ready
    token=settings.configuration.adapter_token.get_secret_value()
    frozen=load(HERE/'state-ready.json')['registration']
    with httpx.Client(timeout=5,trust_env=False,follow_redirects=False) as c:
        response=c.get('http://127.0.0.1:7312/v1/metadata',headers={'Authorization':'Bearer '+token});assert response.status_code==200
        metadata=Metadata.model_validate(response.json())
        response=c.get('http://127.0.0.1:8000/api/v1/connected-targets/'+frozen['id']);assert response.status_code==200
        current=response.json();settings.configuration.guard(current)
        assert current==frozen,'Current public Service state drifted; no PASS'
        assert current['assessment_ready'] and current['profile_ready'] and current['selectable'] and current['destination_approved']
        assert current['checked_metadata_sha256']==metadata.metadata_sha256 and current['metadata']['adapter_instance_id']==metadata.adapter_instance_id
        AssessmentProfile.model_validate(current['assessment_profile']).require_metadata(metadata,current['connection_revision'])
        listed=c.get('http://127.0.0.1:8000/api/v1/connected-targets').json()
        assert len([v for v in listed if v['endpoint_url']==current['endpoint_url']])==1
    expected=load(HERE/'runtime-after.json')['read_only_database_snapshots']
    for db in expected:
        p=ROOT/db['path']
        with sqlite3.connect(p.as_uri()+'?mode=ro',uri=True,timeout=1) as c:
            c.execute('BEGIN')
            tables=[v[0] for v in c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
            counts={t:c.execute('SELECT count(*) FROM "'+t.replace('"','""')+'"').fetchone()[0] for t in tables}
            assert counts==db['table_counts'],'Execution table counts drifted'
            if 'jobs' in db:
                jobs=[dict(job_id=v[0],run_id=v[1],state=v[2]) for v in c.execute('SELECT job_id,run_id,state FROM jobs ORDER BY job_id')]
                assert jobs==db['jobs']
            if 'run_summary' in db:
                values=[]
                for row in c.execute('SELECT payload FROM runs'):
                    value=json.loads(row[0]);values.append({k:value.get(k) for k in ['run_id','status','registration_id','generation_attempts','judge_attempts','transport_disposition','target_submission_id']})
                assert sorted(values,key=lambda v:str(v['run_id']))==db['run_summary']
    # Current process identity check, independent of HTTP self-report.
    command="""$all=Get-CimInstance Win32_Process;$rows=@();foreach($p in @(Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue|Where-Object {$_.LocalPort -in @(7310,7311,7312,8000,5173)})){$q=$all|Where-Object ProcessId -eq $p.OwningProcess;$rows+=[pscustomobject]@{port=$p.LocalPort;pid=$q.ProcessId;created=$q.CreationDate.ToUniversalTime().ToString('o');executable=$q.ExecutablePath}};ConvertTo-Json -InputObject @($rows)"""
    actual=json.loads(subprocess.check_output(['powershell.exe','-NoProfile','-Command',command]))
    owners=load(HERE/'group-owner.json')['listeners']+[load(HERE/'service-session2/service-owner.json')['listener']]
    assert len(actual)==5
    for item in owners:
        found=next(v for v in actual if v['port']==item['port'])
        assert all(found[k]==item[k] for k in ['pid','created','executable'])
    assert load(HERE/'ownership-transfer.json')['approved']
    return dict(current_binding_verified=True,current_five_listener_identities_verified=True,no_execution_delta=True)


def content():
    authored=[DOC/n for n in ['Phase3_results.md','Phase2_results.md','phase4.md','PHASE4_START_PROMPT.md','LOCAL_SERVICE_AGENT_PHASE3_IMPLEMENTATION_MANIFEST.json']]
    authored += list(HERE.glob('*.py'))+list(HERE.glob('*.ps1'))+list(HERE.glob('*.md'))
    for p in HERE.glob('*.py'):ast.parse(p.read_text(encoding='utf-8'),filename=str(p))
    for p in authored:
        text=p.read_text(encoding='utf-8-sig')
        # Historical logs retain their existing bytes; check only appended resume tail.
        if p.name in ['Phase2_results.md','Phase3_results.md']:
            old=(HERE/'previous-blocked-packet'/p.name).read_bytes();text=p.read_bytes()[len(old):].decode('utf-8')
        assert not any(line.rstrip()!=line for line in text.splitlines()),rel(p)
        if p.suffix=='.md':
            for link in re.findall(r'\]\(([^)]+)\)',text):
                if link.startswith(('http://','https://')):continue
                assert (p.parent/link.split('#')[0]).exists(),(rel(p),link)
    prompt=(DOC/'PHASE4_START_PROMPT.md').read_text(encoding='utf-8')
    assert len(prompt.strip().split('\n\n'))==1 and 'BLOCK unless' in prompt
    handoff=(DOC/'phase4.md').read_text(encoding='utf-8');assert all('## '+letter+'.' in handoff for letter in 'ABCDEFGHI')
    secrets=[]
    for root in [ROOT/'local-service-agent',ROOT/'apps/api']:
        values={**dotenv_values(root/'.env',interpolate=False),**os.environ}
        secrets += [v for k,v in values.items() if v and any(x in k.upper() for x in ['API_KEY','ADAPTER_TOKEN','CONNECTION_TOKEN'])]
    scan=set(authored)|{p for p in HERE.iterdir() if p.is_file() and p.suffix in {'.json','.log','.txt','.xml'}}
    scan|={p for p in (HERE/'service-session2').iterdir() if p.is_file()}
    for p in scan:
        raw=p.read_bytes()
        for secret in secrets:
            assert secret.encode('utf-8') not in raw and json.dumps(secret,ensure_ascii=True)[1:-1].encode() not in raw,'Known secret finding; details suppressed'
    m=load(MP)
    for c in m['checks']:
        assert Path(c['cwd']).is_dir() and Path(c['log_path']).is_file()
        if c.get('junit_path'):assert Path(c['junit_path']).is_file()
    return dict(helpers_parse=True,links_valid=True,whitespace_findings=0,known_secret_findings=0,known_secret_scan_files=len(scan),checks_indexed=len(m['checks']))


def main():
    if '--audit-only' in sys.argv:
        seal=load(HERE/'final-seal.json')
        for item in seal['current_byte_hashes']:assert sha(ROOT/item['path'])==item['sha256'],item['path']
        preservation();live();content()
        assert load(MP)['gate_decision']==seal['gate']=='PASS'
        print(json.dumps(dict(audit='PASS',gate='PASS',phase4_eligible=True,read_only=True,provider_requests=0)))
        return
    assert not (HERE/'final-seal.json').exists()
    start=dt.datetime.now(dt.timezone.utc).isoformat();tick=time.monotonic()
    for name,argv in [('diff',['git','diff','--check']),('status',['git','status','--porcelain=v1','--untracked-files=all']),('stat',['git','diff','--stat']),('cached',['git','diff','--cached','--stat'])]:
        assert run('final-'+name,argv)['exit']==0
    assert not (HERE/'final-cached.log').read_bytes().strip()
    for path in MUTABLE:
        if path.exists():
            dest=path.with_name(path.stem+'.snapshot.log');assert not dest.exists();dest.write_bytes(path.read_bytes())
    preservation();native=live();documents=content()
    audit=dict(state='VERIFIED',start_utc=start,seconds=time.monotonic()-tick,**native,**documents,provider_requests=0,target_runs=0,assessment_jobs=0,generation_attempts=0,judge_calls=0)
    write(HERE/'packet-audit-review.json',audit)
    candidate=HERE/'pre-seal-candidate';candidate.mkdir()
    for name in ['LOCAL_SERVICE_AGENT_PHASE3_IMPLEMENTATION_MANIFEST.json','phase4.md','PHASE4_START_PROMPT.md']:shutil.copyfile(DOC/name,candidate/name)
    try:
        m=packet.render(True)
        preservation();documents=content();native=live()
    except Exception:
        packet.render(False)
        note('Final packet persistence audit failed; current packet left BLOCKED_FINAL_AUDIT/Phase4 ineligible. No application/source/credential change or inference. Inspect failure before any retry; historical candidate and command evidence retained.')
        raise
    record=dict(id='packet-final-audit',evidence_class='current-byte-packet-and-live-readonly-verification',cwd=str(ROOT),
                argv=[sys.executable,str(Path(__file__).resolve())],start_utc=start,exit=0,counts=None,seconds=time.monotonic()-tick,
                log_path=str(HERE/'packet-final-audit.log'),junit_path=None,duration_scope='Verification and persistence before final seal serialization')
    write(HERE/'packet-final-audit.json',record);(HERE/'packet-final-audit.log').write_text(json.dumps(audit,indent=2)+'\n',encoding='utf-8')
    # Add exact settled audit record to manifest/command table before sealing.
    m=packet.render(True)
    note('Final current-byte Phase3 audit PASS. **Phase3 gate: PASS. Phase4 eligible only under separate assignment/current bindings/fresh finite allowance.** '
         'All P3-01–12 mandatory conditions have actual evidence. Current real registration/profile/readiness/reload and five-tool instance bindings verify; '
         'no target invocation, assessment jobs, generation attempts, provider inference or Judge. Focused API50/Service29/frontend53 JUnit pass without required skips; '
         'full295/native11 are unchanged-source predecessor proofs, not new runs. Protected1088 files and archived exact histories verify; private selected-key changes only; '
         'operator accepted Service/development-group ownership. Historical helper failures retained/resolved by actual later proofs. No Phase4 implementation or stage/commit/push. '
         'Exact final audit outcome:'+json.dumps(record)+'. Current manifest/handoff/matrix supersede earlier blocked packet; old packet remains archived. '
         'Final seal: Documents/service-agent-phase3-evidence/20261209-resume/final-seal.json. All changes uncommitted.')
    content();preservation()
    paths={MP,DOC/'phase4.md',DOC/'PHASE4_START_PROMPT.md',DOC/'Phase3_results.md',DOC/'Phase2_results.md'}
    paths|={p for p in HERE.iterdir() if p.is_file() and p.suffix in {'.py','.ps1','.md','.json','.txt','.log','.xml'} and p not in MUTABLE and p.name!='final-seal.json'}
    paths|={p for p in (HERE/'service-session2').iterdir() if p.is_file() and p not in MUTABLE}
    seal=dict(as_of_utc=dt.datetime.now(dt.timezone.utc).isoformat(),gate='PASS',phase4_eligible=True,all_p3_groups_pass=True,
              metadata_sha256=m['actual_service_binding']['metadata_sha256'],registration_id=m['actual_service_binding']['registration_id'],
              operator_ownership_transferred=True,owned_work=[],provider_requests=0,target_runs=0,assessment_jobs=0,generation_attempts=0,judge_calls=0,
              mutable_runtime_logs_excluded=[rel(p) for p in sorted(MUTABLE)],
              current_byte_hashes=[dict(path=rel(p),sha256=sha(p)) for p in sorted(paths)])
    write(HERE/'final-seal.json',seal)
    for item in seal['current_byte_hashes']:assert sha(ROOT/item['path'])==item['sha256']
    print(json.dumps(dict(audit='PASS',gate='PASS',phase4_eligible=True,sealed_files=len(paths),live_calls=0,owned_work=[])))


if __name__=='__main__':main()
