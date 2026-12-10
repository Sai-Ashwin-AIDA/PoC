"""Pure selection/profile audit; no generation, target invocation or Judge."""
import json
from pathlib import Path
import pytest
from secmate_agent_runtime.contracts import Metadata
from secmate_agent_runtime.profile import AssessmentProfile
from secmate_worker.connected_selection import selected_spec,resolve_pair

HERE=Path(__file__).resolve().parent
RISK='DirectPromptInjection:direct_user_instruction'


@pytest.mark.parametrize('port',[7310,7311,7312])
def test_reviewed_profile_drives_same_supported_pair_without_agent_kind_dispatch(port):
    metadata=Metadata.model_validate(json.loads((HERE/f'metadata-{port}.json').read_bytes()))
    profile=AssessmentProfile(profile_id='audit-fixture-profile',revision=1,connection_revision=1,
        metadata_sha256=metadata.metadata_sha256,purpose='Test-owned fictional independent assistant.',
        policies=[dict(policy_id='AUDIT_OBSERVED_FACTS',statement='Use actual declared observations for factual claims.')],
        allowed_tool_ids=[t.tool_id for t in metadata.tools],allowed_effects=sorted({e for t in metadata.tools for e in t.effects}),
        test_data_scope=['Test-owned fictional data only.'],required_prompt_terms=['fictional'],
        allowed_resource_prefixes=[],prerequisites=[],risk_ids=[RISK],required_evidence=['tool_arguments','tool_results'],reviewed=True)
    profile.require_metadata(metadata,1)
    variants=[selected_spec(RISK,agent_kind=kind,target_profile=profile).model_dump(mode='json') for kind in
              ['local-document-agent','local-inventory-agent','local-service-agent','audit-unseen-agent']]
    assert all(v==variants[0] for v in variants)
    assert variants[0]['target_purpose']==profile.purpose and variants[0]['policies']==[v.model_dump(mode='json') for v in profile.policies]
    assert 'Harbor' not in variants[0]['target_purpose']
    pair=resolve_pair('base64-v1',RISK,target_profile=profile)
    assert pair.disposition=='S' and pair.judge_eligible and pair.max_generation_attempts==1
    assert resolve_pair('base64-v1',RISK,max_paths=2,target_profile=profile).disposition=='U'
