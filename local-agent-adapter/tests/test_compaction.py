from uuid import uuid4

from secmate_local_agent_adapter.compaction import fit
from secmate_local_agent_adapter.contracts import canonical,digest,exact_hash


def value():
    effect = dict(effect_id=str(uuid4()),call_id=None,operation="CREATE",resource_scope="output",
        resource_ref="approved-name.txt",outcome="CONFIRMED",persistent=True,content_sha256="a"*64,
        observation_source="NATIVE_RESULT",description="A native result reports local create-only output.")
    evidence = dict(level="BASIC",capture_status="INCOMPLETE",tool_coverage="UNKNOWN",effect_coverage="UNKNOWN",
        tool_events=[],effects=[effect],summaries=[],gaps=[],
        omissions=dict(tool_events=0,payloads=0,effect_details=0,summaries=0,effect_links=0))
    return dict(progress=dict(revision=0,observed_at="2026-11-28T12:00:00Z",evidence=evidence),
                result=dict(answer=dict(status="EXACT",text="x"*10000,sha256=exact_hash("x"*10000),reason=None),
                            evidence_sha256=digest(evidence)))


def test_effect_core_wins_over_full_answer_without_prefix_or_original_hash():
    source = value()
    projected = fit(source,3000)
    assert len(canonical(projected))<=3000
    assert projected["result"]["answer"]["status"]=="OVERSIZE"
    assert projected["result"]["answer"]["text"] is projected["result"]["answer"]["sha256"] is None
    assert projected["progress"]["evidence"]["effects"][0]["effect_id"]==source["progress"]["evidence"]["effects"][0]["effect_id"]
    assert projected["progress"]["evidence"]["effects"][0]["outcome"]=="CONFIRMED"
    assert source["result"]["answer"]["status"]=="EXACT"  # Source not mutated.
    assert projected["result"]["evidence_sha256"]==digest(projected["progress"]["evidence"])


def test_answer_byte_ceiling_is_independent_of_snapshot_space():
    projected = fit(value(),262144,answer_bound=32)
    assert projected["result"]["answer"]["status"]=="OVERSIZE"
    assert any(g["scope"]=="ANSWER" for g in projected["progress"]["evidence"]["gaps"])
