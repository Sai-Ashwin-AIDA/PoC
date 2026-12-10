"""Offline read-only proof of files owned by the already completed elevated tests."""
import hashlib
import json
from pathlib import Path
import pytest

HERE=Path(__file__).resolve().parent


@pytest.mark.parametrize('proof_name',['write_service_digest','native-loopback'])
def test_exact_retained_report_bytes(proof_name):
    proof_path=HERE/'full-elevated-proofs'/(proof_name+'.json')
    proof=json.loads(proof_path.read_bytes())
    value=proof['terminal']['result']['tool_events'][0]['result']['value']['creation']
    relative=Path(value['relative_path'])
    assert relative.parent.as_posix()=='data/output/five-tool-reports' and relative.suffix=='.md'
    base=(HERE/'full-elevated-temp').resolve(strict=True)
    matches={p.resolve(strict=True) for p in base.rglob(relative.name)}
    assert len(matches)==1
    path=next(iter(matches)); assert path.is_relative_to(base)
    data=path.read_bytes()
    assert len(data)==value['size_bytes'] and hashlib.sha256(data).hexdigest()==value['content_sha256']
    if proof.get('report_hex'):assert data==bytes.fromhex(proof['report_hex'])
    target=HERE/(proof_name+'-retained-report-review.json')
    assert not target.exists()
    target.write_text(json.dumps(dict(proof_path=str(proof_path),report_path=str(path),
        proof_sha256=hashlib.sha256(proof_path.read_bytes()).hexdigest(),report_sha256=hashlib.sha256(data).hexdigest(),
        size_bytes=len(data),report_hex=data.hex(),read_only=True,scope='Existing test-owned report only; no permission changes'),indent=2)+'\n',encoding='utf-8')
