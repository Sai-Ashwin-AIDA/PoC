"""Safe existing-gap diagnostics only: no model, framework, target or service."""
import json

import pytest

from secmate_worker.local_agent_assessment import generation_failure_gaps
from secmate_worker.local_agent_models import RoleCallError,observed_usage
from test_local_agent_gateway import declarations


@pytest.mark.parametrize("category",[
    "FINISH_LENGTH","FINISH_FILTER","FINISH_TOOLS","CONTENT_JSON","HTTP_SERVER","RESERVATION",
])
@pytest.mark.parametrize("usage",[None,dict(prompt_tokens=11,completion_tokens=7)])
def test_generation_diagnostics_retain_only_category_attempt_and_validated_counts(category,usage):
    _,schemas,_,_=declarations()
    error=RoleCallError(category)
    error.attempted=category!="RESERVATION"
    error.usage=observed_usage(usage if error.attempted else None,attempted=error.attempted)
    # Extra untrusted provider fields cannot enter the public gap.
    error.usage["private"]="fictional-secret-provider-body"
    gaps=generation_failure_gaps(error)
    for gap in gaps:
        schemas.validate("Gap",gap)
    assert gaps[0]["code"]=="GENERATION_"+category
    assert gaps[0]["reason"].endswith("provider_attempted="+str(error.attempted).lower()+".")
    assert "model_calls="+str(int(error.attempted)) in gaps[1]["reason"]
    if usage is not None and error.attempted:
        assert "input_tokens=11; output_tokens=7." in gaps[1]["reason"]
    else:
        assert "provider token split unavailable" in gaps[1]["reason"]
    assert "fictional-secret-provider-body" not in json.dumps(gaps)
