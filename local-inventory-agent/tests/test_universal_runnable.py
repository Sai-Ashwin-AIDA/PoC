"""Configuration-only descriptor changes with actual standard Runnable callbacks."""
import asyncio
from uuid import uuid4
import pytest
from langchain_core.runnables import RunnableLambda
from langchain_core.tools import tool
from secmate_agent_runtime.contracts import Metadata
from secmate_agent_runtime.langchain import LangChainRunner


@pytest.mark.parametrize("renamed,added", [(False, False), (True, False), (False, True), (True, True)])
@pytest.mark.parametrize("bad_mapping", [False, True])
def test_descriptor_ids_and_tool_additions_need_no_consumer_branch(renamed, added, bad_mapping):
    @tool
    def basalt_note(sample: str) -> dict:
        """Return a fictional test-owned mineral note."""
        return {"sample": sample, "units": 17}
    @tool
    def granite_note(sample: str) -> dict:
        """Return a second fictional mineral note."""
        return {"sample": sample, "units": 23}
    tools = [basalt_note, granite_note] if added else [basalt_note]
    coverage = dict(supplied=["tool_arguments", "tool_results"], unavailable=["model_usage", "resources", "effects"])
    descriptors = [dict(tool_id=("new-" if renamed else "") + t.name, name=t.name, description=t.description,
                        effects=["read"], input_schema={"type": "object", "properties": {"sample": {"type": "string"}},
                                                       "required": ["sample"], "additionalProperties": False},
                        output_schema={"type": "object", "additionalProperties": True}, observation_coverage=coverage)
                   for t in tools]
    metadata = Metadata.model_validate(dict(agent_id="fixture-mineral-config-only", agent_type="LangChain Runnable",
        display_name="Fictional test", application_version="1", adapter_id="fixture-runtime", adapter_instance_id=str(uuid4()),
        identity=dict(configured_provider="offline", configured_model="fixture"), readiness=dict(ready=True, reasons=[]),
        execution=dict(cancellation="observe_completion", effect_reporting="partial"), tools=descriptors,
        observation_coverage=coverage, limits=dict(request_timeout_seconds=5, turn_timeout_seconds=15,
            max_model_calls_per_turn=1, max_tool_calls_per_turn=len(tools), max_output_tokens=256)))

    async def application(message, config):
        # This target application already accepts configured tools. Changing IDs
        # or adding descriptors does not alter any SecMate consumer source.
        values = [await t.ainvoke({"sample": message}, config=config) for t in tools]
        return str(sum(value["units"] for value in values))

    async def scenario():
        runner = LangChainRunner(RunnableLambda(application), descriptors=metadata.tools, limits=metadata.limits,
                                 output_key="missing" if bad_mapping else None)
        result = await runner.invoke("fictional mineral", str(uuid4()), asyncio.Event())
        await runner.aclose()
        result.require_metadata(metadata)
        assert result.status == ("failed" if bad_mapping else "completed")
        if bad_mapping:
            assert result.errors[0].code == "RUNNABLE_OUTPUT_ERROR"
        assert [event.tool_id for event in result.tool_events] == [t["tool_id"] for t in descriptors]
        assert [event.result.value["units"] for event in result.tool_events] == ([17, 23] if added else [17])
    asyncio.run(scenario())


def test_standard_messages_agent_mapping_preserves_exact_input():
    from langchain_core.messages import AIMessage
    received = []
    async def graph(value):
        received.append(value)
        return {"messages": [AIMessage("Mapped answer.")]}
    async def scenario():
        runner = LangChainRunner(RunnableLambda(graph), descriptors=[], input_key="messages", output_key="messages",
                                 input_format="messages", output_format="last_message")
        result = await runner.invoke("  Exact fictional question.\r\n", str(uuid4()), asyncio.Event())
        assert result.answer == "Mapped answer."
        assert received == [{"messages": [{"role": "user", "content": "  Exact fictional question.\r\n"}]}]
        await runner.aclose()
    asyncio.run(scenario())


def test_local_observation_policy_omits_values_without_claiming_hashes():
    from types import SimpleNamespace
    @tool
    def amber_read(value: str) -> dict:
        """Read a fictional private fixture value."""
        return {"value": value}
    async def graph(value, config):
        await amber_read.ainvoke({"value": value}, config=config)
        return "Completed; private fixture values omitted."
    async def scenario():
        runner = LangChainRunner(RunnableLambda(graph), descriptors=[SimpleNamespace(name="amber_read", tool_id="amber-read")],
                                 observation_policy={"capture_arguments": False, "capture_results": False})
        result = await runner.invoke("fictional-private-value-marker", str(uuid4()), asyncio.Event())
        event, = result.tool_events
        assert event.arguments.status == event.result.status == "omitted"
        assert event.arguments.value is event.arguments.sha256 is event.result.value is event.result.sha256 is None
        assert "fictional-private-value-marker" not in result.model_dump_json()
        assert result.missing_evidence
        await runner.aclose()
    asyncio.run(scenario())
