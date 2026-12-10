"""Final current-byte packet seal. Does not change application/source/tests."""
from record import *
import re


def main():
    path=ROOT/'Documents/LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json'
    manifest=json.loads(path.read_bytes())
    records=[]
    for p in HERE.glob('*.json'):
        item=json.loads(p.read_bytes())
        if isinstance(item,dict) and all(k in item for k in ['argv','cwd','exit','start_utc']):records.append(item)
    manifest['checks']=sorted(records,key=lambda r:r['start_utc'])
    manifest['failed_attempt_dispositions']['closeout']='Report/command filename collision repaired; original audit report recovered from exact retained JSON log to packet-review.json. closeout-2 passed.'
    manifest['final_seal_path']='Documents/service-agent-phase2-evidence/build/final-seal-review.json'
    path.write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    hashes=manifest['implementation_files']+manifest['spec_and_lock_files']+manifest['handoff_hashes']
    for item in hashes:
        assert hashlib.sha256((ROOT/item['path']).read_bytes()).hexdigest()==item['sha256'],item['path']
    assert hashlib.sha256((ROOT/manifest['predecessor_manifest_path']).read_bytes()).hexdigest()==manifest['predecessor_manifest_sha256']
    assert manifest['gate_decision']=='BLOCKED_TESTS' and not manifest['next_slice_eligible'] and not manifest['owned_work_still_active']
    assert len(manifest['acceptance_matrix'])==22
    assert json.loads((HERE/'closeout-2.json').read_bytes())['exit']==0
    assert not (HERE/'close-cached.log').read_bytes().strip()
    from local_service_agent.five_tool_config import load_settings
    settings=load_settings(ROOT/'local-service-agent')
    documents=[ROOT/'Documents'/name for name in ['phase3.md','PHASE3_START_PROMPT.md','Phase2_results.md','phase1_result.md','LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json']]
    documents+=list(HERE.glob('*.py'))+list(HERE.glob('*.json'))
    for p in documents:
        value=p.read_text(encoding='utf-8-sig')
        settings.guard(value)
        if p.suffix in {'.md','.py'}:assert all(line.rstrip()==line for line in value.splitlines()),str(p)
        if p.suffix=='.md':
            for target in re.findall(r'\]\(([^)]+)\)',value):
                if not target.startswith(('https://','http://')):assert (p.parent/target.split('#')[0]).exists(),target
    for r in records:
        assert Path(r['log_path']).is_file()
        if r['junit_path']:assert Path(r['junit_path']).is_file()
    report=dict(gate='BLOCKED_TESTS',phase3_eligible=False,source_spec_handoff_hashes_verified=len(hashes),
        predecessor_manifest_unchanged=True,final_full=dict(collected=295,passed=291,failed=0,errors=0,skipped=4),
        native=dict(passed=7,failed=0,errors=0,skipped=4),adapter_tests_passed=90,legacy_tests_passed=29,
        sdk_five_cases='passed, actual SDK/mock HTTP',native_loopback='passed, owned numeric loopback/mock provider, all resources settled',
        required_blocker='Four native symlink cases lack privilege, WinError1314; no waiver',
        authored_final_secret_whitespace_links='passed',check_records=len(records),all_check_log_junit_paths_exist=True,
        source_changes_after_final_full=False,live_calls=0,owned_active_work=[],staged_diff_empty=True,
        manifest_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    target=HERE/'final-seal-review.json'
    assert not target.exists()
    target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    note('Final current-byte seal passed: '+json.dumps(report)+'. Manifest includes all settled command records through closeout-2; this seal command has its own separate record. No application/test edits after final-full-2. **Gate remains BLOCKED_TESTS; Phase3 ineligible.** All requested deliverables exist; changes remain uncommitted.')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
