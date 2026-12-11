"""Independent native graph/tools, composed through the generic session seam."""

from uuid import uuid4

from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from secmate_local_agent_adapter.contracts import digest, exact_hash
from secmate_local_agent_adapter.session_contracts import MetadataV2, NativeResult


class CounterBinding:
    def __init__(self, reviewed_metadata, model_factory):
        self.reviewed_metadata = MetadataV2.model_validate(reviewed_metadata)
        self.model_factory = model_factory

    def metadata(self, instance_id):
        if instance_id != self.reviewed_metadata.adapter_instance_id:
            raise ValueError("Reviewed adapter instance changed.")
        return self.reviewed_metadata

    async def prepare_session(self, observe):
        return CounterSession(self.model_factory(), observe)


class CounterSession:
    def __init__(self, model, observe):
        self.native_session_id = str(uuid4())
        self.config = {"configurable": {"thread_id": self.native_session_id}, "recursion_limit": 12}
        self.closed = False
        self.value = 0
        self.events = []

        @tool
        def increment_counter(amount: int) -> int:
            """Increment the ephemeral counter by a bounded integer."""
            if type(amount) is not int or not -10 <= amount <= 10:
                raise ValueError("Counter increment must be within -10..10.")
            self.value += amount
            event = dict(kind="NATIVE_TOOL", name="increment_counter", amount=amount, result=self.value)
            self.events.append(event)
            observe(event)
            return self.value

        @tool
        def read_counter() -> int:
            """Read the ephemeral counter value."""
            event = dict(kind="NATIVE_TOOL", name="read_counter", result=self.value)
            self.events.append(event)
            observe(event)
            return self.value

        tools = [increment_counter, read_counter]
        bound = model.bind_tools(tools)
        async def agent(state):
            return {"messages": [await bound.ainvoke(state["messages"])]}
        graph = StateGraph(MessagesState)
        graph.add_node("agent", agent)
        graph.add_node("tools", ToolNode(tools))
        graph.add_edge(START, "agent")
        graph.add_conditional_edges("agent", tools_condition, {"tools": "tools", END: END})
        graph.add_edge("tools", "agent")
        self.checkpointer = InMemorySaver()
        self.graph = graph.compile(checkpointer=self.checkpointer)

    async def invoke_turn(self, value):
        if self.closed or value.text is None:
            raise ValueError("An open native text session is required.")
        self.events = []
        result = await self.graph.ainvoke({"messages": [HumanMessage(content=value.text)]}, self.config)
        answer = result["messages"][-1].content
        if not isinstance(answer, str):
            raise ValueError("Counter model did not return exact text.")
        return NativeResult(
            native_session_id=self.native_session_id, status="COMPLETED",
            answer=dict(status="ORIGINAL", media_type="text/plain", representation="TEXT",
                        text=answer, original_sha256=exact_hash(answer), captured_sha256=exact_hash(answer),
                        transformations=[], reason=None),
            observed_models=None, evidence_sha256=digest(self.events),
            usage=dict(model_calls=None, input_tokens=None, output_tokens=None, source="UNAVAILABLE",
                       note="Injected model usage is unavailable."), error=None)

    async def close(self):
        self.closed = True
