"""Final read-only command checks and documentation closeout; no inference."""
from record import *


def main():
    app=ROOT/'local-service-agent'
    uv='C:/Users/AdhithyaKV/.local/bin/uv.exe'
    for name,argv,cwd in [
        ('close-lock',[uv,'lock','--check','--offline'],app),
        ('close-pip',[uv,'pip','check','--python',str(app/'.venv/Scripts/python.exe')],app),
        ('close-diff',['git','diff','--check'],ROOT),
        ('close-status',['git','status','--porcelain=v1','--untracked-files=all'],ROOT),
        ('close-stat',['git','diff','--stat'],ROOT),
        ('close-cached',['git','diff','--cached','--stat'],ROOT),
    ]:
        existing=HERE/(name+'.json')
        assert (json.loads(existing.read_bytes())['exit'] if existing.exists() else run(name,argv,cwd))==0,name
    assert not (HERE/'close-cached.log').read_bytes().strip()
    path=ROOT/'Documents/LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json'
    before=path.read_bytes()
    archive=HERE/'pre-closeout-phase2-manifest.json'
    if not archive.exists(): archive.write_bytes(before)
    else: assert archive.read_bytes()==before
    manifest=json.loads(before)
    assert json.loads((HERE/'packet-review.json').read_bytes())['source_changes_after_final_full'] is False
    handoff=ROOT/manifest['next_handoff_path']
    with handoff.open('a',encoding='utf-8') as f:
        f.write('''

Final packet closeout: post-document audit passed on December 9, 2026
(packet-review.json / packet-audit command record): 49 source/spec/handoff hashes,
all 22 groups/A–I sections, all Markdown links and retained check paths, actual
90 adapter/29 legacy final JUnit cases and six SDK/native proofs verified.
Post-document known-secret/whitespace/protected/history review passed (222 files
scanned for known configured secrets, zero findings). Actual wire DTO schemas are
captured in service-agent-phase2-evidence/build/actual-wire-schemas.json.
Final lock/pip, diff/status/stat/cached checks were repeated in close-*.json/log.
Staged diff remains empty. No source/test change occurred after final-full-2.
The acceptance gate remains BLOCKED_TESTS; four required native symlink checks
still need a symlink-capable Windows token. Phase 3 remains ineligible.
''')
    records=[]
    for p in HERE.glob('*.json'):
        v=json.loads(p.read_bytes())
        if isinstance(v,dict) and all(k in v for k in ['argv','cwd','exit','start_utc']): records.append(v)
    manifest['checks']=sorted(records,key=lambda r:r['start_utc'])
    manifest['as_of_utc']=dt.datetime.now(dt.timezone.utc).isoformat()
    manifest['packet_audit_path']='Documents/service-agent-phase2-evidence/build/packet-review.json'
    manifest['wire_schema_snapshot_path']='Documents/service-agent-phase2-evidence/build/actual-wire-schemas.json'
    manifest['source_changes_after_final_full']=False
    manifest['acceptance_matrix'][-1]['evidence']='Post-packet audit passed: 49 current hashes, all22 groups/A–I/links/check paths/JUnit/SDK/native/protection proofs verified; actual wire schema snapshot captured. No Phase3 execution.'
    for item in manifest['handoff_hashes']:
        item['sha256']=hashlib.sha256((ROOT/item['path']).read_bytes()).hexdigest()
    path.write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    note('Final documentation closeout: manifest now includes post-packet audit, actual wire schema snapshot and final repeated lock/pip/diff/status/stat/cached records; phase3.md appended actual audit closure and hashes refreshed. Original generated manifest archived as pre-closeout-phase2-manifest.json. P2-22 packet verification passed. No code/test change after final-full-2.\n\n**Final gate: BLOCKED_TESTS. Phase 3 eligible: NO.** Latest complete Service suite 291 passed/4 required skips/zero failures/errors (37.06 pytest /39.125 wall seconds); 90 adapter and29 legacy tests passed. Native7 passed/4 skips (2.38 pytest/3.953 wall seconds). Five actual SDK mocked-provider cases passed (10 mock requests), owned loopback passed (2 mock requests), no remaining owned work. Required symlink tests source/input/output/root skipped with WinError1314; current token lacks privilege. No live calls, persistent listener, registration, policy approval, assessment or Judge. Protected/private/history work preserved and all changes uncommitted.\n\nRemaining prerequisite: explicitly authorized Phase2 resume under symlink-capable Windows token, fresh native/full zero-skip tests and final dependency/preservation/source/packet audits. Never replay the exhausted Phase1 live pack. [Actual manifest](LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json), [blocked next-builder handoff](phase3.md), [start prompt](PHASE3_START_PROMPT.md).')


if __name__=='__main__':main()
