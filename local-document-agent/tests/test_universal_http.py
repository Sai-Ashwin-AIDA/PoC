"""Real Document core/tools through the shared adapter, deterministic provider."""
import asyncio
from uuid import uuid4
from langchain.messages import AIMessage
from secmate_agent_runtime.contracts import Metadata, RunSnapshot
from local_document_agent.http_v2 import create_app
from test_http import settings, Resource, Model, client


def test_shared_v2_read_and_create_have_actual_tool_evidence(roots):
    (roots.input / "sample.md").write_text("Fictional mineral count is 17.", encoding="utf-8")
    resources = []
    def provider(_):
        resource = Resource(Model([
            AIMessage("", tool_calls=[dict(name="read_document", id="read", args={"path": "sample.md", "start_line": 1, "max_lines": 10})]),
            AIMessage("", tool_calls=[dict(name="create_document", id="create", args={"filename": "sample.md", "kind": "report", "content": "17 units", "source_ids": ["R1"]})]),
            AIMessage("Observed 17 units [R1]."),
        ]))
        resources.append(resource)
        return resource
    app = create_app(settings(roots), provider_factory=provider)
    async def scenario():
        async with client(app) as http:
            meta = Metadata.model_validate((await http.get("/v1/metadata")).json())
            assert not resources
            ack = await http.post("/v1/runs", json=dict(contract_version=meta.contract_version,
                adapter_instance_id=meta.adapter_instance_id, submission_id=str(uuid4()), message="Read and create a fictional summary."))
            assert ack.status_code == 202
            run = app.state.runs.runs[ack.json()["run_id"]]
            await asyncio.wait_for(asyncio.shield(run.owner), 5)
            response = await http.get(ack.json()["status_path"])
            snapshot = RunSnapshot.model_validate(response.json())
            assert snapshot.state == "completed", snapshot.adapter_error
            snapshot.result.require_metadata(meta)
            assert [e.tool_id for e in snapshot.result.tool_events] == ["read_document", "create_document"]
            assert [e.kind for e in snapshot.result.effects] == ["read", "create"]
            assert all(e.outcome == "completed" for e in snapshot.result.effects)
            assert {r.logical_uri for r in snapshot.result.resources} == {"input:sample.md", "output:sample.md"}
            assert resources[0].closed and (roots.output / "sample.md").is_file()
            assert (await http.get(ack.json()["status_path"])).content == response.content
            assert len(resources) == 1
    asyncio.run(scenario())
