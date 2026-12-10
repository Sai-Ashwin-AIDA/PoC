"""Result-derived current verification; no live provider and no application writes."""
from record import *
import importlib.metadata as md
import inspect
import platform
import re


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def rel(path): return path.relative_to(ROOT).as_posix()


def checked_run(name,argv,cwd):
    path=HERE/(name+'.json')
    return json.loads(path.read_bytes()) if path.exists() else run(name,argv,cwd)


def cases(record):
    tree=ET.parse(record['junit_path']).getroot()
    counts=dict(collected=len(tree.findall('.//testcase')),failed=len(tree.findall('.//failure')),errors=len(tree.findall('.//error')),skipped=len(tree.findall('.//skipped')))
    counts['passed']=counts['collected']-sum(counts[k] for k in ['failed','errors','skipped'])
    assert record['counts']==counts
    assert record['exit']==0 and not any(counts[k] for k in ['failed','errors','skipped'])
    return {(c.get('classname'),c.get('name')) for c in tree.findall('.//testcase')}


def preservation():
    baseline=json.loads((HERE/'baseline-hashes.json').read_bytes())
    mutable={'Documents/Phase2_results.md','Documents/phase1_result.md','Documents/phase3.md',
             'Documents/PHASE3_START_PROMPT.md','Documents/LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json'}
    unchanged=[]; changed=[]
    for item in baseline:
        p=ROOT/item['path']; assert p.is_file(),item['path']
        if sha(p)==item['sha256']:unchanged.append(item['path'])
        else:
            assert item['path'] in mutable,item['path']
            changed.append(item['path'])
            if item['path'] in {'Documents/Phase2_results.md','Documents/phase1_result.md'}:
                assert hashlib.sha256(p.read_bytes()[:item['size']]).hexdigest()==item['sha256'],'History must be append-only'
    from local_service_agent.five_tool_config import load_settings
    settings=load_settings(APP)
    files=set()
    for pattern in ['src/**/*.py','src/**/*.json','tests/*.py','README.md','pyproject.toml','uv.lock','.env.example']:
        files.update(APP.glob(pattern))
    for base,dirs,names in os.walk(HERE):
        dirs[:]=[d for d in dirs if not d.endswith('-temp') and d!='__pycache__']
        files.update(Path(base)/n for n in names if Path(n).suffix in {'.py','.ps1','.json','.md','.xml','.log'})
    files.update(ROOT/name for name in mutable)
    for p in files:
        text=p.read_text(encoding='utf-8-sig'); settings.guard(text)
        if p.suffix in {'.md','.py','.ps1','.toml'}:assert all(line==line.rstrip() for line in text.splitlines()),rel(p)
    return dict(baseline_files=len(baseline),unchanged=len(unchanged),expected_changed=changed,unexpected_changed=[],
                history_exact_prefix_preserved=True,protected_sources_existing_inputs_outputs_unchanged=True,
                known_secret_scan_files=len(files),secret_findings=[],whitespace_findings=[],
                private_config='Untouched, never copied/hashed; no independent private-file fingerprint claim.',live_calls=0)


def main():
    previous=json.loads((HERE/'pre-resume-LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json').read_bytes())
    full=json.loads((HERE/'full-elevated.json').read_bytes()); native=json.loads((HERE/'native-elevated.json').read_bytes())
    full_ids=cases(full); native_ids=cases(native)
    collection_review=[]
    for new_ids,old in [(full_ids,previous['final_service_check']),(native_ids,previous['final_native_check'])]:
        old_ids={(c.get('classname'),c.get('name')) for c in ET.parse(old['junit_path']).getroot().findall('.//testcase')}
        def normalized(values):
            return {(cls,re.sub(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}','<generated-uuid>',name)) for cls,name in values}
        assert len(new_ids)==len(old_ids) and normalized(new_ids)==normalized(old_ids),'Changed collection requires investigation'
        collection_review.append(dict(raw_added=sorted(new_ids-old_ids),raw_removed=sorted(old_ids-new_ids),normalization='Only generated canonical UUIDs in test parameter labels; same exact cases/counts after UUID normalization.'))
    (HERE/'collection-review.json').write_text(json.dumps(collection_review,indent=2)+'\n',encoding='utf-8')
    owner=json.loads((HERE/'elevated-owner.json').read_bytes())
    assert owner['elevated'] and owner['state']=='settled' and len(owner['outcomes'])==2
    for item in previous['implementation_files']+previous['spec_and_lock_files']:
        assert sha(ROOT/item['path'])==item['sha256'],item['path']
    uv='C:/Users/AdhithyaKV/.local/bin/uv.exe'
    for name,argv,cwd in [('lock',[uv,'lock','--check','--offline'],APP),('pip',[uv,'pip','check','--python',PYTHON],APP),
                          ('uv-version',[uv,'--version'],APP)]:assert checked_run(name,argv,cwd)['exit']==0
    for name in ['local-service-agent','local-service-agent-five-tools','local-service-agent-http','local-service-agent-five-tools-http']:
        assert checked_run('help-'+name,[APP/'.venv/Scripts'/(name+'.exe'),'--help'],APP)['exit']==0
    installed={d.metadata['Name'].lower().replace('_','-'):d.version for d in md.distributions()}
    old=json.loads((ROOT/'Documents/service-agent-phase2-evidence/build/dependencies-interfaces.json').read_bytes())
    assert installed==old['packages'],'Installed dependency drift'
    from local_service_agent.five_tool_http import create_app,build_metadata,ServiceRunner,convert_result
    from local_service_agent.five_tool_http_config import AdapterSettings,load_adapter_settings
    from secmate_agent_runtime.contracts import Metadata,RunSnapshot,canonical,text_digest,RunRequest,Acknowledgement,ObservedResult,Cancellation
    assert not any(n.startswith(('local_document_agent','local_inventory_agent','secmate_api','secmate_worker')) for n in sys.modules)
    deps=dict(python_executable=str(PYTHON),python_version=platform.python_version(),packages=installed,
              dependency_versions_unchanged=True,independent_imports=True,
              interfaces={o.__name__:str(inspect.signature(o)) for o in [create_app,build_metadata,ServiceRunner,convert_result,AdapterSettings,load_adapter_settings]})
    (HERE/'dependencies-interfaces-current.json').write_text(json.dumps(deps,indent=2)+'\n',encoding='utf-8')
    schemas={o.__name__:o.model_json_schema() for o in [Metadata,RunRequest,Acknowledgement,ObservedResult,RunSnapshot,Cancellation]}
    (HERE/'actual-wire-schemas.json').write_text(json.dumps(schemas,indent=2)+'\n',encoding='utf-8')
    source_digest=sha(APP/'data/input/service-requests-v2.json')
    descriptors=json.loads((APP/'src/local_service_agent/tool_manifest.json').read_bytes())['tools']
    proofs=[]
    for p in sorted((HERE/'full-elevated-proofs').glob('*.json')):
        value=json.loads(p.read_bytes()); meta=Metadata.model_validate(value['metadata']); snapshot=RunSnapshot.model_validate(value['terminal'])
        assert [t.model_dump(mode='json') for t in meta.tools]==descriptors
        snapshot.result.require_metadata(meta)
        assert snapshot.state=='completed' and snapshot.cleanup_status=='closed'
        assert snapshot.result.resources[0].content_sha256==source_digest
        if p.stem=='native-loopback':
            assert all(value[k] for k in ['thread_settled','port_closed','provider_closed']) and value['sdk_requests']==2
        else:
            assert len(value['requests'])==2
            event,=snapshot.result.tool_events
            assert event.result.value==json.loads(value['requests'][1]['messages'][-1]['content'])
            assert snapshot.result.answer_sha256==text_digest(snapshot.result.answer)
        created=snapshot.result.tool_events[0].result.value.get('creation')
        if created:
            # pytest intentionally protects elevated basetemp with its token ACL.
            # A separate read-only elevated pytest proves the actual disk bytes;
            # the ordinary verifier independently validates its exported bytes.
            review=json.loads((HERE/(p.stem+'-retained-report-review.json')).read_bytes())
            retained_owner=json.loads((HERE/'retained-owner.json').read_bytes())
            assert retained_owner['state']=='settled' and retained_owner['elevated']
            cases(retained_owner['outcome'])
            assert review['read_only'] and review['proof_sha256']==sha(p)
            assert Path(review['report_path']).is_relative_to(HERE/'full-elevated-temp')
            raw=bytes.fromhex(review['report_hex'])
            assert hashlib.sha256(raw).hexdigest()==review['report_sha256']==created['content_sha256']==snapshot.result.resources[-1].content_sha256
            assert len(raw)==created['size_bytes']
            if value.get('report_hex'):assert raw==bytes.fromhex(value['report_hex'])
        proofs.append(dict(path=rel(p),sha256=sha(p),metadata_bytes=len(canonical(meta.model_dump(mode='json'))),
                           result_bytes=len(canonical(snapshot.result.model_dump(mode='json'))),sdk_requests=2))
    assert len(proofs)==len(descriptors)+1
    turns=[]
    for p in (HERE/'full-elevated-proofs/turns').glob('*.json'):
        v=json.loads(p.read_bytes()); snap=RunSnapshot.model_validate(v['terminal'])
        assert snap.result.answer_sha256==text_digest(snap.result.answer)
        turns.append(dict(path=rel(p),case=v['case'],state=snap.state,cleanup_status=snap.cleanup_status,sha256=sha(p)))
    for required in ['test_no_tool_and_idempotence','test_report_effect_failures_are_truthful[partial]',
                     'test_report_survives_final_failure','test_close_failure_preserves_created_report']:
        assert any(required in t['case'] for t in turns),required
    counts=dict(adapter=sum(c[0].endswith('test_five_tool_http') for c in full_ids),legacy=sum(c[0] in {'tests.test_http','tests.test_service'} for c in full_ids))
    review=preservation()
    (HERE/'preservation-review.json').write_text(json.dumps(review,indent=2)+'\n',encoding='utf-8')
    (HERE/'conformance-audit.json').write_text(json.dumps(dict(proofs=proofs,terminal_examples=turns),indent=2)+'\n',encoding='utf-8')
    freeze=previous['implementation_files']+previous['spec_and_lock_files']
    (HERE/'source-freeze.json').write_text(json.dumps(freeze,indent=2)+'\n',encoding='utf-8')
    report=dict(gate='VERIFIED_TESTS',full=full,native=native,groups=counts,collection_ids_unchanged=True,
                source_hashes_unchanged=True,proofs=len(proofs),sdk_mock_requests=len(descriptors)*2,native_mock_requests=2,
                cleanup_owner_settled=True,provider_live_calls=0,preservation=review,packet_audit_pending=True)
    (HERE/'verification-review.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    note('Current verification passed: full '+str(full['counts'])+'; native '+str(native['counts'])+'; adapter/legacy '+str(counts)+'. Same collected test IDs/source bytes as retained predecessor. Six new actual SDK/mock/native proofs, exact report files/bytes, terminal examples, dependency pins/imports and preservation verified. No live calls; elevated owner settled. Packet generation/final current-byte audit pending; no PASS declared yet. Evidence verification-review.json / conformance-audit.json / preservation-review.json / source-freeze.json.')
    print(json.dumps(dict(full=full['counts'],native=native['counts'],groups=counts,preservation=review),indent=2))


if __name__=='__main__':main()
