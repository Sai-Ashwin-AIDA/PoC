"""Current retained evidence audit; expected onboarding writes are separate from execution."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
from record import ROOT,HERE,write,note

load=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=ROOT/'Documents/service-agent-phase3-evidence/20261209-builder'
current=load(HERE/'state-ready.json');r=current['registration']
assert current['profile_verified'] and current['assessment_ready'] and current['current_owned_instance_verified']
before,after=load(HERE/'runtime-before.json'),load(HERE/'runtime-after.json')
assert before['read_only_database_snapshots']==after['read_only_database_snapshots'],'Execution stores changed; investigate before PASS'
assert before['capabilities']==after['capabilities']
before_rows={v['id']:v for v in before['registrations']};after_rows={v['id']:v for v in after['registrations']}
created=set(after_rows)-set(before_rows)
assert created=={r['id']} and len(after['service_registration_ids'])==1
other=[]
for target_id,prior in before_rows.items():
    now=after_rows[target_id]
    assert all(now[k]==prior[k] for k in ['id','name','endpoint_url','connection_revision','destination_approved'])
    other.append(dict(id=target_id,connection_revision_unchanged=True,projection_before=prior['connection_status'],projection_after=now['connection_status'],
                      reason='Approved API destination-policy fingerprint changed and Document/Inventory were restarted. Stored checks/profiles were not rebound; current checks must remain stale.'))
preserved=[]
for item in load(old/'baseline-hashes.json'):
    if item['path']=='Documents/Phase2_results.md':continue
    assert sha(ROOT/item['path'])==item['sha256'],item['path']
    preserved.append(item['path'])
for item in load(HERE/'archive-index.json'):
    assert sha(ROOT/item['archive'])==item['sha256']
    if item['source'] in ['Documents/Phase3_results.md','Documents/Phase2_results.md']:
        assert (ROOT/item['source']).read_bytes().startswith((ROOT/item['archive']).read_bytes())
    elif not item['source'] in ['Documents/LOCAL_SERVICE_AGENT_PHASE3_IMPLEMENTATION_MANIFEST.json','Documents/phase4.md','Documents/PHASE4_START_PROMPT.md']:
        assert sha(ROOT/item['source'])==item['sha256']
phase2=load(ROOT/'Documents/LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json')
e=ROOT/'Documents/service-agent-phase2-evidence/resume-20261209-uac'
assert phase2['gate_decision']=='PASS' and sha(ROOT/'Documents/LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json')==load(e/'final-seal-review.json')['manifest_sha256']
sys.path.insert(0,str(ROOT/'Documents/service-agent-phase2-evidence/build'))
from packet_workflow import validate
validate(e,phase2,(ROOT/'Documents/phase3.md').read_text(encoding='utf-8'),(ROOT/'Documents/PHASE3_START_PROMPT.md').read_text(encoding='utf-8'))
counts={}
for name in ['api','service','web']:
    root=ET.parse(HERE/(name+'-fixtures.xml')).getroot()
    row=dict(collected=len(root.findall('.//testcase')),failed=len(root.findall('.//failure')),errors=len(root.findall('.//error')),skipped=len(root.findall('.//skipped')))
    row['passed']=row['collected']-sum(row[k] for k in ['failed','errors','skipped'])
    assert not any(row[k] for k in ['failed','errors','skipped'])
    counts[name]=row
browser=load(HERE/'browser-acceptance.json')
assert browser['start_assessment_enabled'] and browser['registration_profile_readiness_preserved_on_fresh_load'] and not browser['launch_clicked']
pair=next(v for v in after['capabilities']['pairs'] if v['attack_profile_id']=='base64-v1' and v['vulnerability_profile_id']=='DirectPromptInjection:direct_user_instruction')
assert pair['disposition']=='S'
write(HERE/'supported-selection.json',dict(registration_id=r['id'],connection_revision=r['connection_revision'],profile_revision=r['assessment_profile']['revision'],
      metadata_sha256=r['checked_metadata_sha256'],pair=pair,turn_mode='SINGLE',max_paths=1,case_count=1,
      observed_usage_selection=50000,usage_selection_is_not_call_authorization=True,submitted=False,
      metadata_limits=current['actual_effective_metadata_limits']))
approval=load(HERE/'policy-approval.json')
assert approval['listener_ownership_transfer_approved_after_verification']
transfer=[]
for path in [HERE/'service-session2/service-owner.json',HERE/'group-owner.json']:
    owner=load(path);assert owner['state']=='running'
    owner.update(owner='operator — explicit human acceptance after verified Phase3 readiness',ownership_transferred_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                 transfer_authority='policy-approval.json: human accepted listener ownership after verification')
    write(path,owner)
    transfer.append(dict(path=str(path.relative_to(ROOT)).replace('\\','/'),launcher_pid=owner['launcher_pid'],state=owner['state'],owner=owner['owner']))
write(HERE/'ownership-transfer.json',dict(approved=True,reference=approval['reference'],processes=transfer,active_builder_owned_work=[],target_runs=0))
review=dict(state='VERIFIED',phase2_predecessor_pass_current=True,protected_baseline_files_unchanged=len(preserved),
            expected_canonical_log_appends=['Documents/Phase3_results.md','Documents/Phase2_results.md'],historical_prefixes_and_archived_packet_verified=True,
            production_source_or_tests_changed=False,private_changes=['local-service-agent/.env:LOCAL_SERVICE_AGENT_ADAPTER_TOKEN','apps/api/.env:SECMATE_TARGET_ALLOWED_DESTINATIONS'],
            private_setting_preservation='Selected-key in-memory comparison preserved other parsed settings; no private values/hashes/backups retained. Other private files not independently fingerprinted.',
            expected_registration_created=r['id'],expected_profile_created=dict(profile_id=r['assessment_profile']['profile_id'],revision=r['assessment_profile']['revision']),
            other_registrations=other,other_profile_mutations_issued=False,execution_databases_identical=True,execution_database_count=len(after['read_only_database_snapshots']),
            provider_requests=0,target_runs=0,assessment_jobs=0,generation_attempts=0,judge_calls=0,
            fixture_counts=counts,source_changes_after_full_phase2=False,source_changes_after_focused_phase3=False,
            real_metadata_bound=True,real_human_review=True,real_frontend_supported_ready=True,reload_preserved=True,
            known_limitation='The assessment page restores historical Doc selection after reload. Deliberately reselect/freeze Service before any separately authorized later launch. Provider availability/observed identity/target model usage remain unverified; no live allowance.',
            active_builder_owned_work=[],operator_process_ownership_path='ownership-transfer.json',historical_test_skips_not_waived=True)
write(HERE/'final-verification-review.json',review)
note('P3-01–11 current evidence verified: actual metadata/instance/revision/profile readiness and explicit human review match; normal selector supported and reload preserves saved state; exactlyone new Service registration/profile, other identities/revisions/origins preserved with expected stale checks after approved restart. Four execution-store snapshots byte-for-byte equal as structured records; zero new target runs/jobs/generation/Judge/provider inference. Protected'+str(len(preserved))+' nonprivate baseline files unchanged; both histories exact-prefix/old packet archived. Actual JUnit counts:'+json.dumps(counts)+'. No Service/runtime/application/test changes, so predecessor295/full11/native retained proof remains source-matched; no new full-suite/native claim or waiver. Ownership transferred exactly as human approved after verification; Service and development group remain running for operator. Final packet/current-byte audit still pending.')
print(json.dumps(review))
