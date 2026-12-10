"""Read-only predecessor audit and nonprivate source inventory. No runtime startup."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET
from record import HERE, ROOT, write


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def main():
    e = ROOT/'Documents/service-agent-phase2-evidence/resume-20261209-uac'
    mpath = ROOT/'Documents/LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json'
    m, seal = load(mpath), load(e/'final-seal-review.json')
    assert m['gate_decision'] == seal['gate'] == 'PASS' and m['next_slice_eligible']
    assert sha(mpath) == seal['manifest_sha256']
    items = sum((m[k] for k in ['implementation_files', 'spec_and_lock_files', 'authoring_files', 'verification_artifacts', 'handoff_hashes']), [])
    for item in items:
        assert sha(ROOT/item['path']) == item['sha256'], item['path']
    assert sha(ROOT/m['predecessor_manifest_path']) == m['predecessor_manifest_sha256']
    for name, count in [('full-elevated', 295), ('native-elevated', 11), ('retained-reports-elevated', 2)]:
        r = load(e/(name+'.json'))
        tree = ET.parse(e/(name+'.xml')).getroot()
        actual = dict(collected=len(tree.findall('.//testcase')), failed=len(tree.findall('.//failure')),
                      errors=len(tree.findall('.//error')), skipped=len(tree.findall('.//skipped')))
        actual['passed'] = actual['collected'] - sum(actual[k] for k in ['failed', 'errors', 'skipped'])
        assert r['exit'] == 0 and actual == r['counts'] and actual['passed'] == count
    for name in ['elevated-owner.json', 'retained-owner.json']:
        assert load(e/name)['state'] == 'settled'
    assert len(m['acceptance_matrix']) == 22 and all(v['status']=='PASS' for v in m['acceptance_matrix'])
    # Reuse pure validator only. Do not call its CLI, which appends to Phase 2.
    sys.path.insert(0, str(ROOT/'Documents/service-agent-phase2-evidence/build'))
    from packet_workflow import validate
    validate(e, m, (ROOT/'Documents/phase3.md').read_text(encoding='utf-8'),
             (ROOT/'Documents/PHASE3_START_PROMPT.md').read_text(encoding='utf-8'))
    for item in seal['handoff_hashes']:
        assert sha(ROOT/item['path']) == item['sha256']
    # Snapshot previously indexed safe files plus all current source/tests/specs.
    paths = {item['path'] for item in load(e/'baseline-hashes.json')}
    paths.update(item['path'] for item in items)
    paths.update(['Documents/Phase2_results.md', 'Documents/phase1_result.md', str(mpath.relative_to(ROOT)).replace('\\','/')])
    tracked = subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard'], cwd=ROOT).decode().splitlines()
    for p in tracked:
        if p.startswith(('apps/', 'services/', 'shared/', 'local-service-agent/', 'local-inventory-agent/', 'local-document-agent/', 'Documents/')) and not p.startswith('Documents/service-agent-phase3-evidence/') and p != 'Documents/Phase3_results.md':
            if Path(p).suffix.lower() in {'.py','.tsx','.ts','.toml','.lock','.md','.json','.ps1','.txt'} and not any(x in p for x in ['/data/', '/.logs/', '/node_modules/']):
                paths.add(p)
    baseline, inventory, unreadable = [], [], []
    for p in sorted(paths):
        path = ROOT/p
        if '.env' in path.name and path.name != '.env.example':
            raise AssertionError('Private path excluded')
        try:
            raw = path.read_bytes()
        except OSError as exc:
            unreadable.append(dict(path=p,error=type(exc).__name__))
            continue
        baseline.append(dict(path=p,sha256=hashlib.sha256(raw).hexdigest(),size=len(raw)))
        if path.suffix.lower() in {'.py','.ts','.tsx','.md','.json','.toml','.lock'}:
            text = raw.decode('utf-8-sig')
            inventory.append(dict(path=p,bytes=len(raw),lines=len(text.splitlines()),full_byte_read=True))
    write(HERE/'baseline-hashes.json', baseline)
    write(HERE/'reading-inventory.json', inventory)
    review = dict(gate='VERIFIED',checked_hashes=len(items),manifest_seal_verified=True,
                  p2_groups=22,retained_full=295,retained_native=11,retained_report_checks=2,
                  predecessor_helpers_settled=True,pure_packet_audit_passed=True,
                  baseline_files=len(baseline),fully_loaded_text_files=len(inventory),unreadable=unreadable,
                  semantic_review='Instruction/handoff/protocol/Inventory/profile/configuration/entrypoint sources directly inspected; full-byte inventory is not a claim of line-by-line semantic review.',
                  historical_evidence_not_mutated=True,live_calls=0)
    write(HERE/'predecessor-review.json',review)
    print(json.dumps(review))


if __name__ == '__main__':
    main()
