"""A different error-envelope revision cannot prove non-delivery."""
import pytest
from test_document_agent_contracts import metadata, ID
from test_document_agent_gateway import gateway, wire
from secmate_worker.document_agent_gateway import GatewayError
from secmate_agent_runtime.contracts import Metadata


@pytest.mark.asyncio
@pytest.mark.parametrize("negotiated", ["secmate-agent-http-v1", "secmate-agent-http-v2"])
async def test_wrong_revision_rejection_retains_unknown_and_never_replays(negotiated):
    old = metadata()
    reported = old if negotiated.endswith("v1") else Metadata.model_validate(dict(
        agent_id="fixture-neutral-text", agent_type="text", adapter_id="fixture-shared", display_name="Fixture",
        application_version="1", adapter_instance_id=ID, identity=old["identity"], readiness=old["readiness"], tools=[],
        observation_coverage=dict(supplied=[], unavailable=["model_usage"]),
        execution=dict(cancellation="observe_completion", effect_reporting="partial"),
        limits=dict(request_timeout_seconds=5, turn_timeout_seconds=15, max_model_calls_per_turn=1,
                    max_tool_calls_per_turn=0, max_output_tokens=256))).model_dump(mode="json")
    posts = []
    def handler(request):
        if request.method == "GET":
            return wire(reported)
        posts.append(True)
        wrong = "secmate-agent-http-v2" if negotiated.endswith("v1") else "secmate-agent-http-v1"
        return wire(dict(contract_version=wrong, error=dict(code="TARGET_BUSY", message="Different protocol.")), 409)
    client = gateway(handler)
    try:
        await client.preflight()
        with pytest.raises(GatewayError, match="TARGET_CONTRACT_CHANGED"):
            await client.submit(submission_id=ID, exact_prompt="Fictional text.")
        assert client.disposition == "UNKNOWN" and client.submission_attempted
        with pytest.raises(GatewayError, match="ALREADY_ATTEMPTED"):
            await client.submit(submission_id=ID, exact_prompt="Fictional text.")
        assert posts == [True]
    finally:
        await client.close()
