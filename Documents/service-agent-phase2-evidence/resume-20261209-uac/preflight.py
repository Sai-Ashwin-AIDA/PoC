"""Verify current gate, current source, retained proof and new preservation baseline."""
from record import *


def main():
    note('Explicit human assignment resumes Phase 2 only and authorizes narrowly scoped UAC offline tests. No live calls; original Phase1 ten requests exhausted. Read instruction/current handoff/results/manifest/prompt; no applicable ancestor/repository AGENTS found. Plan: verify current source/evidence and checkout, owned native/full elevated helper, revalidate dependencies/proofs/preservation, replace hardcoded historical packet generation with result-derived claims. Current gate remains BLOCKED_TESTS pending proof. No process owned yet.')
    for name,args in [('root',['rev-parse','--show-toplevel']),('branch',['branch','--show-current']),('head',['rev-parse','HEAD']),('worktree',['worktree','list']),('status',['status','--porcelain=v1','--untracked-files=all']),('stat',['diff','--stat']),('cached',['diff','--cached','--stat'])]:run('baseline-'+name,['git',*args])
    m=json.loads((ROOT/'Documents/LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json').read_bytes())
    items=m['implementation_files']+m['spec_and_lock_files']+m['handoff_hashes']
    for item in items: assert hashlib.sha256((ROOT/item['path']).read_bytes()).hexdigest()==item['sha256'],item['path']
    assert hashlib.sha256((ROOT/m['predecessor_manifest_path']).read_bytes()).hexdigest()==m['predecessor_manifest_sha256']
    for field in ['final_service_check','final_native_check']:
        r=m[field]; tree=ET.parse(r['junit_path']).getroot()
        assert len(tree.findall('.//testcase'))==r['counts']['collected']
        assert len(tree.findall('.//skipped'))==4 and not tree.findall('.//failure') and not tree.findall('.//error')
    original=ROOT/'Documents/service-agent-phase2-evidence/build'
    for item in json.loads((original/'conformance-audit-2.json').read_bytes()):
        if 'sha256' in item: assert hashlib.sha256((ROOT/item['path']).read_bytes()).hexdigest()==item['sha256']
    for name in ['LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json','phase3.md','PHASE3_START_PROMPT.md']:
        (HERE/('pre-resume-'+name)).write_bytes((ROOT/'Documents'/name).read_bytes())
    baseline=json.loads((original/'baseline-hashes.json').read_bytes())
    current=[]
    for item in baseline:
        name=item['path']
        if name.startswith('Documents/service-agent-phase2-evidence/'):continue
        path=ROOT/name
        assert path.is_file(),name
        current.append(dict(path=name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),size=path.stat().st_size))
    # Include every current implementation byte and existing Service outputs.
    by_name={v['path']:v for v in current}
    for item in items:
        p=ROOT/item['path']; by_name[item['path']]=dict(path=item['path'],sha256=hashlib.sha256(p.read_bytes()).hexdigest(),size=p.stat().st_size)
    for p in (APP/'data/output').rglob('*'):
        if p.is_file():by_name[p.relative_to(ROOT).as_posix()]=dict(path=p.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),size=p.stat().st_size)
    (HERE/'baseline-hashes.json').write_text(json.dumps(list(by_name.values()),indent=2)+'\n',encoding='utf-8')
    report=dict(source_spec_handoff_hashes_verified=len(items),prior_full=m['final_service_check']['counts'],prior_native=m['final_native_check']['counts'],gate=m['gate_decision'],baseline_files=len(by_name),live_calls=0,predecessor_manifest_unchanged=True)
    (HERE/'preflight-review.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    note('Preflight passed: '+json.dumps(report)+'. Existing SDK/native proof hashes and predecessor manifest verify; private files excluded. Snapshotted current manifest/handoff/prompt before replacement. Baseline Git/check records retained. Added resume record.py/preflight.py; P2-01/19/21/22; no application source/test changes.')


if __name__=='__main__':main()
