"""Verify predecessor preservation and expected onboarding writes separately from execution."""
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
from record import ROOT,HERE,write

load=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
previous=ROOT/'Documents/service-agent-phase3-evidence/20261209-builder'
for item in load(HERE/'archive-index.json'):
    assert sha(ROOT/item['archive'])==item['sha256']
    if item['source'] in ['Documents/Phase3_results.md','Documents/Phase2_results.md']:
        assert (ROOT/item['source']).read_bytes().startswith((ROOT/item['archive']).read_bytes())
    else:
        assert sha(ROOT/item['source'])==item['sha256'],item['source']
preserved=0
for item in load(previous/'baseline-hashes.json'):
    if item['path']=='Documents/Phase2_results.md':
        continue
    assert sha(ROOT/item['path'])==item['sha256'],item['path']
    preserved+=1
phase2=load(ROOT/'Documents/LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json')
e=ROOT/'Documents/service-agent-phase2-evidence/resume-20261209-uac'
assert phase2['gate_decision']=='PASS'
assert sha(ROOT/'Documents/LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json')==load(e/'final-seal-review.json')['manifest_sha256']
sys.path.insert(0,str(ROOT/'Documents/service-agent-phase2-evidence/build'))
from packet_workflow import validate
validate(e,phase2,(ROOT/'Documents/phase3.md').read_text(encoding='utf-8'),(ROOT/'Documents/PHASE3_START_PROMPT.md').read_text(encoding='utf-8'))
before=load(HERE/'runtime-before.json');after=load(HERE/'runtime-observed-idle.json')
assert before['read_only_database_snapshots']==after['read_only_database_snapshots']
assert before['capabilities']==after['capabilities']
old={v['id']:v for v in before['registrations']};new={v['id']:v for v in after['registrations']}
assert all(new[k]==v for k,v in old.items())
created=set(new)-set(old)
assert created=={'connected-34e941cd-f879-4aa1-ab51-5afc925fd61d'}
assert len(after['service_registration_ids'])==1
assert all(not d.get('active_jobs') for d in after['read_only_database_snapshots'])
counts={}
for name in ['api','service','web']:
    tree=ET.parse(HERE/(name+'-fixtures.xml')).getroot()
    row=dict(collected=len(tree.findall('.//testcase')),failed=len(tree.findall('.//failure')),errors=len(tree.findall('.//error')),skipped=len(tree.findall('.//skipped')))
    row['passed']=row['collected']-sum(row[k] for k in ['failed','errors','skipped'])
    assert not any(row[k] for k in ['failed','errors','skipped'])
    counts[name]=row
result=dict(state='VERIFIED_PREPARATION',phase2_gate='PASS',original_packet_archived_and_unchanged=True,
            protected_nonprivate_baseline_files_unchanged=preserved,canonical_logs_exact_old_prefix=True,
            expected_new_registration=sorted(created),other_registrations_unchanged=True,
            expected_new_profile=None,provider_requests=0,target_runs=0,assessment_jobs=0,generation_attempts=0,judge_calls=0,
            actual_fixture_counts=counts,private_file_hashes_retained=False,
            limitation='Service is saved but API destination policy has not loaded; no current checked metadata/profile binding exists.')
write(HERE/'preparation-review.json',result)
print(json.dumps(result))
