"""Seal/verify this blocked packet. Audit-only never mutates predecessor or current evidence."""
import ast
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import sys
import time
import xml.etree.ElementTree as ET
from dotenv import dotenv_values
from record import HERE, ROOT, note, run, write

load=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rel=lambda p:p.relative_to(ROOT).as_posix()
DOC=ROOT/'Documents'
MP=DOC/'LOCAL_SERVICE_AGENT_PHASE3_IMPLEMENTATION_MANIFEST.json'


def verify_sources(m):
    for item in m['implementation_files']+m['spec_and_lock_files']+m['evidence_helpers']:
        assert sha(ROOT/item['path'])==item['sha256'],item['path']
    for item in load(HERE/'baseline-hashes.json'):
        assert sha(ROOT/item['path'])==item['sha256'],item['path']
    assert sha(ROOT/m['predecessor_manifest_path'])==m['predecessor_manifest_sha256']
    for item in m['handoff_hashes']:
        assert sha(ROOT/item['path'])==item['sha256'],item['path']
    old=load(ROOT/m['predecessor_manifest_path'])
    e=ROOT/'Documents/service-agent-phase2-evidence/resume-20261209-uac'
    assert sha(ROOT/m['predecessor_manifest_path'])==load(e/'final-seal-review.json')['manifest_sha256']
    sys.path.insert(0,str(ROOT/'Documents/service-agent-phase2-evidence/build'))
    from packet_workflow import validate
    validate(e,old,(DOC/'phase3.md').read_text(encoding='utf-8'),(DOC/'PHASE3_START_PROMPT.md').read_text(encoding='utf-8'))


def check_packet(m):
    verify_sources(m)
    assert m['gate_decision']=='BLOCKED_CONFIGURATION' and not m['next_slice_eligible']
    assert not m['owned_work_still_active'] and not m['production_source_changes']
    assert all(v is None for k,v in m['actual_service_binding'].items() if k not in {'selectable','assessment_ready'})
    for name,count in [('api-onboarding-fixtures-r2',50),('service-metadata-auth',29),('web-onboarding-fixtures',53)]:
        root=ET.parse(HERE/(name+'.xml')).getroot()
        assert len(root.findall('.//testcase'))==count
        assert not any(root.findall('.//'+kind) for kind in ['failure','error','skipped'])
    for check in m['checks']:
        assert Path(check['cwd']).is_dir() and Path(check['log_path']).is_file()
        if check.get('junit_path'):
            assert Path(check['junit_path']).is_file()
    for p in HERE.glob('*.py'):
        ast.parse(p.read_text(encoding='utf-8'),filename=str(p))
    prompt=(DOC/'PHASE4_START_PROMPT.md').read_text(encoding='utf-8')
    handoff=(DOC/'phase4.md').read_text(encoding='utf-8')
    assert len([x for x in prompt.strip().split('\n\n') if x.strip()])==1
    assert all('## '+letter+'.' in handoff for letter in 'ABCDEFGHI')
    assert 'BLOCKED_CONFIGURATION' in prompt and 'Phase 3 PASS' in prompt
    authored=[DOC/n for n in ['Phase3_results.md','phase4.md','PHASE4_START_PROMPT.md','LOCAL_SERVICE_AGENT_PHASE3_IMPLEMENTATION_MANIFEST.json']]
    authored += [p for p in HERE.iterdir() if p.suffix in {'.py','.ps1'}]
    authored += [HERE/'policy-review-draft.json']
    for p in authored:
        text=p.read_text(encoding='utf-8-sig')
        assert not any(line.rstrip()!=line for line in text.splitlines()),rel(p)
        if p.suffix=='.md':
            for link in re.findall(r'\]\(([^)]+)\)',text):
                if link.startswith(('http://','https://')):
                    continue
                assert (p.parent/link.split('#')[0]).exists(),(rel(p),link)
    proposal=load(ROOT/'local-service-agent/service-policy-proposal.json')
    draft=load(HERE/'policy-review-draft.json')
    assert proposal['reviewed'] is False and draft['reviewed'] is False
    assert draft['metadata_sha256'] is None and draft['connection_revision'] is None
    # In-memory scan only; neither values nor secret fingerprints are retained.
    secrets=[]
    for app in ['local-service-agent','apps/api']:
        values=dotenv_values(ROOT/app/'.env',interpolate=False)
        secrets.extend(v for k,v in values.items() if v and any(s in k.upper() for s in ['API_KEY','ADAPTER_TOKEN','CONNECTION_TOKEN']))
    import os
    secrets.extend(v for k,v in os.environ.items() if v and any(s in k.upper() for s in ['API_KEY','ADAPTER_TOKEN','CONNECTION_TOKEN']))
    scanned=authored+[p for p in HERE.iterdir() if p.suffix in {'.json','.log','.xml','.txt'} and p.name!='final-seal.json']
    for p in set(scanned):
        raw=p.read_bytes()
        for secret in secrets:
            assert secret.encode('utf-8') not in raw, 'Known secret found; details suppressed'
            assert json.dumps(secret,ensure_ascii=True)[1:-1].encode() not in raw, 'Known escaped secret found; details suppressed'
    return dict(authored_files_checked=len(authored),known_secret_scan_files=len(set(scanned)),known_secret_findings=0,
                whitespace_findings=0,links_valid=True,source_hashes_verified=True,helpers_parse=True,
                packet_only=True,phase3_pass=False,phase4_eligible=False)


def main():
    if '--check-only' in sys.argv:
        print(json.dumps(check_packet(load(MP))))
        return
    if '--audit-only' in sys.argv:
        seal=load(HERE/'final-seal.json')
        for item in seal['current_byte_hashes']:
            assert sha(ROOT/item['path'])==item['sha256'],item['path']
        check_packet(load(MP))
        print(json.dumps(dict(audit='PASS',gate='BLOCKED_CONFIGURATION',phase4_eligible=False,read_only=True)))
        return
    assert not (HERE/'final-seal.json').exists()
    start,tick=dt.datetime.now(dt.timezone.utc).isoformat(),time.monotonic()
    m=load(MP)
    existing_ids={v['id'] for v in m['checks']}
    for p in HERE.glob('*.json'):
        value=load(p)
        if isinstance(value,dict) and all(k in value for k in ['id','cwd','argv','exit','seconds','log_path']) and value['id'] not in existing_ids:
            m['checks'].append(value)
            existing_ids.add(value['id'])
    for name,argv in [('diff',['git','diff','--check']),('status',['git','status','--porcelain=v1','--untracked-files=all']),
                      ('stat',['git','diff','--stat']),('cached',['git','diff','--cached','--stat'])]:
        result=run('final-'+name,argv)
        assert result['exit']==0
        m['checks'].append(result)
    assert not (HERE/'final-cached.log').read_bytes().strip()
    baseline=load(HERE/'listener-ownership.json')
    final=run('final-listener-ownership',baseline['argv'],evidence_class='read-only-native-process-inventory')
    assert final['exit']==0
    before=load(HERE/'listener-ownership.log')
    after=load(HERE/'final-listener-ownership.log')
    assert not after['service7312occupied']
    assert before['listeners']==after['listeners'],'Listener identity changed; investigate, do not stop it.'
    m['checks'].append(final)
    initial=check_packet(m)
    for row in m['acceptance_matrix']:
        if row['id']=='P3-12':
            row.update(status='PASS',evidence='Final packet/source/helper/link/whitespace/known-secret/JUnit/no-submission/listener checks passed; Phase3 remains BLOCKED_CONFIGURATION.')
    log=HERE/'final-audit.log'
    log.write_text(json.dumps(initial,indent=2)+'\n',encoding='utf-8')
    record=dict(id='final-audit',evidence_class='packet-preservation-current-byte-audit',cwd=str(ROOT),
                argv=[sys.executable,str(Path(__file__).resolve())],start_utc=start,exit=0,counts=None,
                seconds=time.monotonic()-tick,log_path=str(log),junit_path=None,
                duration_scope='Verification interval before final packet persistence and seal')
    write(HERE/'final-audit.json',record)
    m['checks'].append(record)
    command_md='\nFinal closeout commands (same actual cwd/argv/exit details are in the manifest):\n\n| Check | Cwd | Exact argv | Exit | Wall seconds |\n|---|---|---|---:|---:|\n'
    for item in m['checks'][-6:]:
        argv_md=json.dumps(item['argv']).replace('|','\\|')
        command_md+=f"| {item['id']} | `{item['cwd']}` | `{argv_md}` | {item['exit']} | {item['seconds']:.3f} |\n"
    h=DOC/'phase4.md'
    text=h.read_text(encoding='utf-8').replace('## F. Live-call and execution ownership ledger',command_md+'\n## F. Live-call and execution ownership ledger')
    text=text.replace('| P3-12 | PENDING_FINAL_AUDIT | Required packet produced; final current-byte audit must verify links, hashes, secrets, ownership and whitespace. |',
                      '| P3-12 | PASS | Final packet/source/helper/link/whitespace/known-secret/JUnit/no-submission/listener checks passed; Phase3 remains blocked. |')
    h.write_bytes(text.encode('utf-8'))
    m['handoff_hashes']=[dict(path='Documents/'+name,sha256=sha(DOC/name)) for name in ['phase4.md','PHASE4_START_PROMPT.md']]
    m['as_of_utc']=dt.datetime.now(dt.timezone.utc).isoformat()
    write(MP,m)
    note('Final packet audit completed. **Phase3 gate: BLOCKED_CONFIGURATION; Phase4 eligible: NO.** '
         'P3-12 packet completion PASS does not advance operational readiness. Protected1089 files/source/spec/lock/predecessor/proofs unchanged; '
         'API50/Service29/frontend53 focused cases pass with zero failures/errors/skips on final invocations; first API failure retained. '
         'HTTP --check exit2/missing token remains blocked. All four original listeners retain identical PID/start/address/executable; no Service listener or owned child remains. '
         'No real registrations/profiles/jobs/runs/generation/Judge/target execution added; before/after runtime summaries identical. '
         'Exact origin/API-only restart approved but safely applying it is blocked by kill-others topology. No private write or production source edit. '
         'Final audit command: '+json.dumps(record)+'. Final byte seal is under service-agent-phase3-evidence/20261209-builder/final-seal.json. '
         'All changes remain uncommitted. No Phase4 implementation. Final matrix supersedes initial IN_PROGRESS/PENDING labels; current matrix is in the manifest and phase4.md.')
    final_review=check_packet(m)
    paths=[MP,DOC/'Phase3_results.md',DOC/'phase4.md',DOC/'PHASE4_START_PROMPT.md']
    paths += [p for p in HERE.iterdir() if p.is_file() and p.suffix in {'.json','.py','.ps1','.log','.xml','.txt'} and p.name!='final-seal.json']
    seal=dict(as_of_utc=dt.datetime.now(dt.timezone.utc).isoformat(),packet_audit='PASS',gate='BLOCKED_CONFIGURATION',
              phase4_eligible=False,review=final_review,owned_work=[],operator_processes_preserved=True,
              live_provider_requests=0,target_runs=0,assessment_jobs=0,generation_attempts=0,judge_calls=0,
              current_byte_hashes=[dict(path=rel(p),sha256=sha(p)) for p in sorted(set(paths))])
    write(HERE/'final-seal.json',seal)
    print(json.dumps(dict(packet_audit='PASS',gate='BLOCKED_CONFIGURATION',phase4_eligible=False,sealed_files=len(paths),review=final_review)))


if __name__=='__main__':
    main()
