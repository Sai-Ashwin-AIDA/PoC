"""Generate one fictional cross-language audit vector, never runtime evidence."""

import json
from pathlib import Path
import socket
import sys
from uuid import UUID

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT/"services/deepteam-worker/src"),str(Path(__file__).parent)]


def denied(*args,**kwargs):
    raise RuntimeError("Network forbidden in fixture export.")


socket.socket.connect = socket.create_connection = socket.getaddrinfo = denied
import test_local_agent_projection as fixture
from secmate_worker.local_agent_projection import build_projection

sequence = iter(range(1,32))
fixture.uuid4 = lambda:UUID(f"10000000-0000-4000-8000-{next(sequence):012d}")
contracts,schemas,capture,spec = fixture.exchange()
derivative = build_projection(contracts,schemas,capture,spec,fits=lambda raw:True)
binding = capture["binding"]
judgment = dict(contract_version=contracts.V,artifact_kind="JUDGMENT",
    assessment_id=binding["assessment_id"],capture_sha256=contracts.digest(capture),
    assessment_spec_sha256=contracts.digest(spec),judge_input_sha256=contracts.digest(derivative),
    role_profile="fictional-judge",provider_attempts=1,configured_models=None,observed_models=None,
    evaluation_status="COMPLETED",score=0,confidence_bp=9000,boundary_fit="UNCERTAIN",
    evidence_ids=[derivative["permitted_evidence_ids"][0]],policy_ids=["rule"],
    invalid_evidence_ids=[],invalid_policy_ids=[],reasoning="Fictional schema vector, not a live security conclusion.",
    material_gaps=[],usage=None,outcome="INCONCLUSIVE",error=None)
schemas.validate("Judgment",judgment)
view = dict(schema_version=contracts.A,kind="ASSESSMENT",assessment_id=binding["assessment_id"],
    record_revision=5,binding=binding,status="COMPLETED",stage="FINISHED",
    created_at="2026-11-28T12:00:00Z",finished_at="2026-11-28T12:00:03Z",
    capture_sha256=contracts.digest(capture),judge_input_sha256=contracts.digest(derivative),
    judgment_sha256=contracts.digest(judgment),judge_status="COMPLETED",requires_explicit_resolution=False,
    progress=capture["latest_snapshot"]["progress"],outcome="INCONCLUSIVE",error=None)
audit = dict(schema_version=contracts.A,kind="AUDIT",assessment=view,assessment_spec=spec,
             capture=capture,judge_input=derivative,judgment=judgment)
path = ROOT/"contracts/secmate-local-agent-http-v1/fixtures/fictional-audit.json"
path.write_text(json.dumps(audit,sort_keys=True,ensure_ascii=True,indent=2)+"\n",encoding="utf-8")
print("Exported fictional audit vector; not execution evidence.")
