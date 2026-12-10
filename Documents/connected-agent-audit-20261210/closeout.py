"""Retain honest startup/lifecycle findings and a scoped follow-up source manifest."""
import ast
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import shlex
from dotenv import dotenv_values
from record import HERE,ROOT,RESULTS,write,note,run

load=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rel=lambda p:p.relative_to(ROOT).as_posix()

before=load(HERE/'live-before.json');after=load(HERE/'live-after.json')
assert before['execution_before']==after['execution_after']
assert before['agents']==after['agents']
assert all(r['reachable'] and r['live_metadata_contract']=='secmate-agent-http-v2' for r in after['agents'])
package=load(ROOT/'apps/web/package.json')
parts=shlex.split(package['scripts']['dev'])
labels=parts[parts.index('--names')+1].split(',')
children=[v for v in parts if v.startswith('npm:')]
assert labels==['api','web','document','inventory','service'] and len(children)==5
assert children==['npm:dev:api','npm:dev:web','npm:dev:document-agent','npm:dev:inventory-agent','npm:dev:service-agent']
assert 'local-service-agent-five-tools-http.exe' in package['scripts']['dev:service-agent']
assert '--port 7312' in package['scripts']['dev:service-agent'] and '.venv' in package['scripts']['dev:service-agent']
assert '--kill-others' in parts
# Historical packet bytes are preserved; its source-preservation check legitimately has an authorized launcher/doc delta.
old_seal=load(ROOT/'Documents/service-agent-phase3-evidence/20261209-resume/final-seal.json')
for item in old_seal['current_byte_hashes']:assert sha(ROOT/item['path'])==item['sha256'],item['path']
source_changes=[]
for item in load(ROOT/'Documents/service-agent-phase3-evidence/20261209-builder/baseline-hashes.json'):
    if item['path']=='Documents/Phase2_results.md':continue # Existing Phase3 resume log growth is separately sealed above.
    if sha(ROOT/item['path'])!=item['sha256']:source_changes.append(item['path'])
assert sorted(source_changes)==['README.md','apps/web/package.json'],source_changes
for p in HERE.glob('*.py'):ast.parse(p.read_text(encoding='utf-8'),filename=str(p))
for p in [ROOT/'README.md',RESULTS]+list(HERE.glob('*.py')):
    text=p.read_text(encoding='utf-8')
    assert not any(line.rstrip()!=line for line in text.splitlines()),rel(p)
    if p.suffix=='.md':
        for link in re.findall(r'\]\(([^)]+)\)',text):
            if link.startswith(('http://','https://')):continue
            assert (p.parent/link.split('#')[0]).exists(),(rel(p),link)
assert run('final-whitespace',['git','diff','--check'])['exit']==0
assert run('final-status',['git','status','--porcelain=v1','--untracked-files=all'])['exit']==0
assert run('final-staged',['git','diff','--cached','--stat'])['exit']==0
assert not (HERE/'final-staged.log').read_bytes().strip()
findings=[
 dict(id='F1',severity='functional gap',status='NOT_IMPLEMENTED',claim='Connected-agent offboarding/removal via normal UI/API',
      evidence=['apps/api/src/secmate_api/connected_targets.py:227-276','apps/api/src/secmate_api/connected_target_store.py:217-248','apps/web/src/connectedTargetService.ts:116-123'],
      detail='No delete/offboard route/client/store operation. DELETE returns405 in isolated fixtures, registration remains. Duplicate endpoint returns409. Remove-and-readd cannot currently be promised.'),
 dict(id='F2',severity='readiness prerequisite',status='PARTIAL',claim='All three can launch an assessment immediately',
      evidence=['live-after.json'],detail='All three authenticate/shared-v2/config-ready. Document needs current check plus reviewed v2 profile; Inventory needs current check/current reviewed binding. Only Service is currently selectable/assessment-ready.'),
 dict(id='F3',severity='misleading UI text',status='OPEN',claim='Targets card faithfully shows assessment readiness',
      evidence=['apps/web/src/ModulePages.tsx:376'],detail='Connected target cards always render Assessments unavailable, even when the detail/API says ready.'),
 dict(id='F4',severity='outdated UI text',status='OPEN',claim='Onboarding help describes both supported wire revisions',
      evidence=['apps/web/src/TargetOnboardingPage.tsx:66'],detail='Help names only v1; actual registry independently accepts shared-v2 and manual registration tests pass.'),
 dict(id='F5',severity='compatibility boundary',status='EXPLAINED',claim='No agent-specific literals anywhere',
      evidence=['apps/api/src/secmate_api/connected_target_contracts.py:28-38','services/deepteam-worker/src/secmate_worker/document_agent_contracts.py:117-127',
                'services/deepteam-worker/src/secmate_worker/connected_selection.py:152-225','apps/api/src/secmate_api/connected_assessment_artifacts.py:77-86','services/deepteam-worker/src/secmate_worker/document_agent_security.py:71-76'],
      detail='Legacy-v1 enums/tool lists/Document fallback policy and named import guards remain. Shared-v2 dispatch uses protocol/descriptors/reviewed profiles; tests with unseen names/renamed tools and equal approved-profile specs pass. This is not a blanket literal-free or exhaustive security-audit claim.'),
]
write(HERE/'findings.json',findings)
records=[]
for p in HERE.glob('*.json'):
    v=load(p)
    if isinstance(v,dict) and all(k in v for k in ['id','argv','cwd','exit','counts','seconds','log_path']):
        v=dict(v)
        if v['id'].startswith('metadata-'):v['evidence_class']='authenticated-readonly-live-metadata'
        records.append(v)
records.sort(key=lambda r:r['start_utc'])
tests=[v for v in records if v.get('junit_path')]
assert all(v['exit']==0 and v['counts'] and not any(v['counts'][k] for k in ['failed','errors','skipped']) for v in tests)
counts={v['id']:v['counts'] for v in tests}
rows='| Agent | Authenticated v2 metadata | Config ready | Saved check | Reviewed binding ready | Launch ready |\n|---|---|---|---|---|---|\n'
for a in after['agents']:
    rows+=f"| {a['name']} | Yes, {a['tool_count']} tools | {a['local_inference_configuration_ready']} | {a['saved_connection_status']} | {a['profile_ready']} | {a['assessment_ready']} |\n"
history=[]
for a in after['agents']:
    runs=[r for db in after['execution_after'] for r in db.get('runs',[]) if r.get('registration_id')==a['registration_id']]
    history.append(dict(name=a['name'],registration_id=a['registration_id'],saved_runs=len(runs),completed=sum(v['status']=='COMPLETED' for v in runs),
                        evidence_class='retained summary only; no new execution or full report/tool-evidence audit'))
write(HERE/'retained-run-summary.json',history)
commands='| Check / class | Exact cwd | Exact argv | Exit | Counts | Wall seconds | Record |\n|---|---|---|---:|---|---:|---|\n'
for r in records:
    argv=json.dumps(r['argv']).replace('|','\\|')
    commands+=f"| {r['id']} / {r['evidence_class']} | `{r['cwd']}` | `{argv}` | {r['exit']} | {r['counts']} | {r['seconds']:.3f} | [{r['id']}](connected-agent-audit-20261210/{r['id']}.json) |\n"
note('## Actual final outcome\n\nStartup change VERIFIED. Lifecycle audit has open findings; it is not an all-features PASS.\n\n'+rows+
     '\n### Manual onboarding and offboarding answer\n\nThe normal manual URL/token form is the real save-first flow; the only application create call is its submit handler. Startup neither discovers nor registers targets. Prior automated entry used that same UI under the earlier assignment, not a special integration. The audit did not remove/recreate/change any operator registration. All three descriptor sets and renamed/unseen identities work through isolated manual save/check/review fixtures. Existing URLs are unique and duplicate save returns409. Current UI/API has no offboarding/remove operation; therefore the actual remove-and-manually-readd cycle is undelivered. A future offboarding implementation must settle ownership, remove current credentials/profile/registration appropriately while preserving historical evidence, and require a fresh registration/check/review; no old ready flag should be silently restored.\n\n'+
     '### Hardcoding and attack reachability answer\n\nShared-v2 parsing/gateway/profile selection is protocol- and descriptor-driven. API registry tests and pure worker selection tests cover all three real descriptor sets plus unseen names and arbitrary renamed tool IDs; equal approved profiles produce equal specs regardless of agent_kind. Legacy v1 per-agent enums/tool sets and Document historical policy are preserved, and named import guards remain. Fixed local launch ports are operator startup configuration, not gateway dispatch. UI has real hardcoded incorrect availability/v1-only text (F3/F4); no blanket nothing-hardcoded claim is warranted. Supported single-turn pairs are bounded; not every catalogue attack or category is enabled. All three authenticated adapters are reachable, but currently only Service passes saved check/profile/server readiness. Document and Inventory need manual current check/review. Existing saved run summaries are in retained-run-summary.json; they are historical observations, not new attacks or a complete end-to-end acceptance audit.\n\n'+
     '### Validation and preservation\n\nAll three real npm adapter help commands pass; five-child dev mapping is checked, Service uses its explicit five-tool executable and own environment. Full combined npm run dev was not launched on top of occupied ports, and no operator process was stopped/restarted. This change takes effect on the next fresh development-group start. Actual current live metadata independently proves all three installed adapters are running/config-ready. Fresh focused counts:'+json.dumps(counts)+'. No failures/errors/skips; full component suites/build were not rerun for package-script/README-only production changes.\n\n'+
     'Across the whole audit, execution-store counts/job IDs/states/run summaries are identical; no provider inference, target invocation, assessment or Judge was requested. No saved registration/check/profile or private setting changed. Existing operator listeners remain owned by the operator; all audit children settled. Old Phase3 sealed artifact bytes are unchanged. Only the explicitly authorized README.md and apps/web/package.json differ from its protected source snapshot (the earlier authorized Phase2 log growth remains independently sealed). Historical Phase3 audit source-preservation will correctly flag these follow-up edits: use this new scoped manifest to reconcile them rather than rewriting an old seal. All changes remain uncommitted.\n\n### Exact command outcomes\n\n'+commands)
# Scan only safe authored artifacts against known values in memory; no secret hashes retained.
secrets=[]
for app in ['apps/api','local-service-agent']:
    values=dotenv_values(ROOT/app/'.env',interpolate=False)
    secrets.extend(v for k,v in values.items() if v and any(x in k.upper() for x in ['API_KEY','ADAPTER_TOKEN','CONNECTION_TOKEN']))
paths=[RESULTS,ROOT/'README.md',ROOT/'apps/web/package.json']+[p for p in HERE.iterdir() if p.is_file()]
for p in paths:
    raw=p.read_bytes()
    for value in secrets:assert value.encode('utf-8') not in raw and json.dumps(value,ensure_ascii=True)[1:-1].encode() not in raw,'Known secret finding; details suppressed'
manifest=dict(schema_version='connected-agent-startup-lifecycle-audit-v1',as_of_utc=dt.datetime.now(dt.timezone.utc).isoformat(),repository_root=str(ROOT),
    requested_scope='Service combined dev startup plus three-agent manual lifecycle/generic assessment reachability audit',
    startup_change='VERIFIED',overall_audit='OPEN_FINDINGS',offboarding='NOT_IMPLEMENTED',all_three_currently_assessment_ready=False,
    production_changed_files=[dict(path=p,sha256=sha(ROOT/p),baseline_sha256=next(v['sha256'] for v in load(HERE/'baseline-hashes.json') if v['path']==p)) for p in source_changes],
    historical_phase3_seal_path='Documents/service-agent-phase3-evidence/20261209-resume/final-seal.json',historical_sealed_artifacts_preserved=True,
    authorized_source_snapshot_deltas=source_changes,findings_path=rel(HERE/'findings.json'),live_metadata_path=rel(HERE/'live-after.json'),
    report_path=rel(RESULTS),checks=records,fixture_counts=counts,agents=after['agents'],retained_run_summary_path=rel(HERE/'retained-run-summary.json'),
    no_execution_delta=True,provider_inference_requests=0,target_invocations=0,assessments_submitted=0,registrations_modified=0,operator_processes_restarted=0,
    secrets_or_secret_hashes_saved=False,owned_work_still_active=[],uncommitted=True,
    limitations=['No production offboard/readd cycle exists or was performed.','Document/Inventory current manual check/profile binding prerequisites remain.','Shared-v2 generic path audited; legacy literals/import guards and misleading UI copy remain.','Combined command verified by mapping plus actual CLI smoke; existing live group not restarted.','Historical run summaries are not a new full report/tool-evidence assessment audit.'],
    evidence_hashes=[dict(path=rel(p),sha256=sha(p)) for p in paths])
write(HERE/'audit-manifest.json',manifest)
print(json.dumps(dict(startup_change='VERIFIED',overall_audit='OPEN_FINDINGS',fixture_counts=counts,offboarding='NOT_IMPLEMENTED',current_ready=[r['name'] for r in after['agents'] if r['assessment_ready']],report=rel(RESULTS),secret_findings=0)))
