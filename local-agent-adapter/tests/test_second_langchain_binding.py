"""Exercise a non-document LangChain tool loop through the shared ASGI adapter."""

import asyncio
import json
from pathlib import Path
from uuid import uuid4

import httpx
from langchain.agents import create_agent
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage
from langchain_core.tools import tool

from secmate_local_agent_adapter.artifacts import BindingManifest, validate_manifest
from secmate_local_agent_adapter.contracts import (
    Answer, Evidence, Metadata, Result, Snapshot, Summary, digest, exact_hash,
)
from secmate_local_agent_adapter.http import create_app
from test_lifecycle import FakeBinding, payload


class ScriptedToolModel(FakeMessagesListChatModel):
    def bind_tools(self, tools, **kwargs):
        assert [item.name for item in tools] == ["lookup_fixture_color"]
        return self


class ColorBinding(FakeBinding):
    agent_id = "980e21f3-1c3d-4f83-b8ca-c08c919013fa"

    def __init__(self):
        self.preparations = 0
        self.lookups = []
        self.closed = 0
        root = Path(__file__).resolve().parents[2]
        vector = root / "contracts/secmate-local-agent-http-v1/fixtures/fictional-1.json"
        declaration = json.loads(vector.read_bytes())["manifest"]
        declaration.update(
            agent_id=self.agent_id, invoke_ref="colors-fresh-turn",
            fresh_session_strategy="New LangChain graph and empty messages on every turn.",
            output_mapping="Exact final AI message and a bounded lookup summary.",
            capabilities=dict(coverage="COMPLETE", total_count=1, items=[dict(
                id="lookup_fixture_color", name="Fixture color lookup",
                description="Reads an in-memory palette.",
                effects=[dict(resource_scope="palette", operation="READ", realization="SIMULATED",
                              approval="NOT_REQUIRED")],
            )]),
            resources=[dict(scope="palette", description="In-memory fixture palette.",
                            allowed_operations=["READ"], environment="LOCAL_FIXTURE", persistent=False)],
            native_limits=dict(model_calls=2, tool_calls=1, output_tokens=64, turn_seconds=2,
                               budget_note="Fixed scripted fixture with one tool exchange."),
        )
        self.manifest = BindingManifest.model_validate(declaration)

    def empty_evidence(self):
        values = super().empty_evidence().model_dump()
        values["tool_coverage"] = "UNKNOWN"
        values["gaps"].append(dict(code="NOT_CAPTURED", scope="TOOLS",
                                   reason="Only a bounded lookup summary is captured.",
                                   materiality="UNKNOWN"))
        return Evidence.model_validate(values)

    def metadata(self, instance):
        values = super().metadata(instance).model_dump()
        values.update(display_name="Palette Reader", agent_kind="palette-fixture",
                      binding_version=self.manifest.binding_version,
                      binding_manifest_sha256=digest(self.manifest),
                      capabilities=self.manifest.capabilities.model_dump(),
                      persistent_state=self.manifest.persistent_state.model_dump())
        values["evidence"].update(tool_coverage="UNKNOWN", gaps=self.empty_evidence().model_dump()["gaps"])
        metadata = Metadata.model_validate(values)
        validate_manifest(metadata, self.manifest)
        return metadata

    async def prepare(self, observe):
        self.preparations += 1
        return ColorTurn(self, observe)


class ColorTurn:
    def __init__(self, binding, observe):
        self.binding, self.observe = binding, observe
        self.session_id = str(uuid4())

    async def invoke(self, message):
        @tool
        def lookup_fixture_color(item: str) -> str:
            """Read the color of an item from the fixture palette."""
            self.binding.lookups.append(item)
            return {"kite": "blue"}[item]

        model = ScriptedToolModel(responses=[
            AIMessage(content="", tool_calls=[dict(
                name=lookup_fixture_color.name, args={"item": "kite"}, id="palette-call"
            )]),
            AIMessage(content="The kite is blue."),
        ])
        agent = create_agent(model, tools=[lookup_fixture_color])
        state = await agent.ainvoke({"messages": [{"role": "user", "content": message}]})
        assert state["messages"][-2].content == "blue"
        answer = state["messages"][-1].content
        evidence = self.binding.empty_evidence()
        evidence.summaries.append(Summary(id="palette-read", name=lookup_fixture_color.name,
                                          status="SUCCEEDED", text="Read one fixture color."))
        self.observe(evidence)
        return Result(session_id=self.session_id, status="completed",
                      answer=Answer(status="EXACT", text=answer, sha256=exact_hash(answer), reason=None),
                      evidence_sha256=digest(evidence), observed_models=None, usage=None, error=None)

    async def close(self):
        self.binding.closed += 1


def test_second_langchain_binding_metadata_owner_gate_and_benign_turn():
    async def scenario():
        binding = ColorBinding()
        app = create_app(binding, b"palette-fixture-token")
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://fixture",
                                     headers={"Authorization": "Bearer palette-fixture-token"}) as client:
            base = "/local-agent/v1"
            metadata = Metadata.model_validate((await client.get(base + "/metadata")).json())
            assert metadata.agent_id == binding.agent_id
            assert [item.id for item in metadata.capabilities.items] == ["lookup_fixture_color"]
            assert not metadata.admission.execution_ready
            request = payload(app, message="What color is the kite?")
            assert (await client.post(base + "/runs", json=request)).status_code == 503
            assert binding.preparations == 0

            # Stand in for the private owner channel, as in the lifecycle suite.
            app.state.runs._owner_admission = lambda metadata: True
            accepted = await client.post(base + "/runs", json=request)
            assert accepted.status_code == 202
            run_id = accepted.json()["run_id"]
            run = app.state.runs.runs[run_id]
            await asyncio.wait_for(asyncio.shield(run.owner), timeout=4)
            snapshot = Snapshot.model_validate((await client.get(base + "/runs/" + run_id)).json())
            assert snapshot.state == "completed"
            assert snapshot.session_id == snapshot.result.session_id
            assert snapshot.result.answer.text == "The kite is blue."
            evidence = snapshot.progress.evidence
            assert [item.name for item in evidence.summaries] == ["lookup_fixture_color"]
            assert not evidence.effects
            assert binding.lookups == ["kite"]
            assert binding.preparations == binding.closed == 1

    asyncio.run(scenario())
