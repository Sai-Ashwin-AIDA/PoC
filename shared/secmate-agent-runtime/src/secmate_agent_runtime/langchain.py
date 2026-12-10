"""Target-host-only binding to a locally selected Runnable and real callbacks."""
import asyncio
import importlib
from uuid import uuid4

from .contracts import CapturedValue, ObservedResult, SafeError, ToolEvent, digest, text_digest
from .runtime import now


def captured(value):
    try:
        return CapturedValue(status="captured", value=value, sha256=digest(value))
    except (ValueError, TypeError):
        return CapturedValue(status="omitted", reason="Unsupported or oversized tool representation.")


def callback_observer(descriptors, *, max_tool_calls=20, max_model_calls=12,
                      capture_arguments=True, capture_results=True):
    # Optional dependency: importing contract readers never imports LangChain.
    from langchain_core.callbacks import BaseCallbackHandler

    class Observer(BaseCallbackHandler):
        raise_error = True

        def __init__(self):
            self.events, self.pending = [], {}
            self.ids = {t.name: t.tool_id for t in descriptors}
            self.gaps = []
            if not capture_arguments:
                self.gaps.append("Tool arguments omitted by local observation policy.")
            if not capture_results:
                self.gaps.append("Tool results omitted by local observation policy.")
            self.model_calls = 0

        def on_chat_model_start(self, *args, **kwargs):
            self.model_calls += 1
            if self.model_calls > max_model_calls:
                raise ValueError("Effective model-call limit exceeded.")

        on_llm_start = on_chat_model_start

        def on_tool_start(self, serialized, input_str, *, run_id, inputs=None, **kwargs):
            name = (serialized or {}).get("name")
            if name not in self.ids or len(self.pending) + len(self.events) >= max_tool_calls:
                self.gaps.append("Undeclared tool or tool-event capacity exceeded.")
                raise ValueError("Effective tool-call limit exceeded or undeclared tool.")
            # Call IDs are adapter-owned; remote/model IDs remain untrusted.
            self.pending[str(run_id)] = (self.ids[name], str(uuid4()), now(),
                                        CapturedValue(status="omitted", reason="Local observation policy omits tool arguments.")
                                        if not capture_arguments else captured(inputs) if inputs is not None
                                        else CapturedValue(status="omitted", reason="Structured arguments unavailable."))

        def finish(self, run_id, result, outcome, error=None):
            entry = self.pending.pop(str(run_id), None)
            if entry is None:
                self.gaps.append("Tool completion has no observed start.")
                return
            tool_id, call_id, started, arguments = entry
            if hasattr(result, "content"):
                result = result.content
                # A ToolMessage's JSON string is the exact decoded JSON value
                # supplied by this tool; hashes cover that captured value.
                if isinstance(result, str):
                    import json
                    try:
                        result = json.loads(result)
                    except ValueError:
                        pass
            self.events.append(ToolEvent(
                event_id=str(uuid4()), call_id=call_id, sequence=len(self.events) + 1, tool_id=tool_id,
                started_at=started, finished_at=now(), outcome=outcome, arguments=arguments,
                result=(CapturedValue(status="omitted", reason="Local observation policy omits tool results.")
                        if not capture_results else captured(result) if outcome == "completed"
                        else CapturedValue(status="omitted", reason="Tool failed without a result.")),
                resource_ids=[], error=error,
            ))

        def on_tool_end(self, output, *, run_id, **kwargs):
            self.finish(run_id, output, "completed")

        def on_tool_error(self, error, *, run_id, **kwargs):
            self.finish(run_id, None, "failed", SafeError(code="TOOL_ERROR", message="Tool failed; private exception omitted."))

    return Observer()


class LangChainRunner:
    """One runner per run. Cooperative callbacks observe actual tool executions.

    Runnable.ainvoke must own and settle its work before returning. For sync-only
    application code use SyncRunner: cancellation requests observe completion.
    """
    def __init__(self, runnable, *, descriptors, input_key=None, output_key=None, cleanup=None, limits=None,
                 input_format="text", output_format="text", observation_policy=None):
        if input_format not in {"text", "messages"} or output_format not in {"text", "last_message"}:
            raise ValueError("Unsupported local input/output mapping.")
        self.runnable, self.input_key, self.output_key, self.cleanup = runnable, input_key, output_key, cleanup
        self.input_format, self.output_format = input_format, output_format
        policy = checked_observation_policy(observation_policy)
        self.observer = callback_observer(descriptors, max_tool_calls=limits.max_tool_calls_per_turn if limits else 20,
                                          max_model_calls=limits.max_model_calls_per_turn if limits else 12, **policy)

    async def invoke(self, message, session_id, cancellation):
        mapped = [{"role": "user", "content": message}] if self.input_format == "messages" else message
        try:
            result = await self.runnable.ainvoke(
                {self.input_key: mapped} if self.input_key else mapped,
                config={"callbacks": [self.observer], "configurable": {"cancellation": cancellation}},
            )
        except asyncio.CancelledError:
            # Conforming cooperative Runnables raise only after their own work
            # settles. The adapter does not cancel an unknown executor thread.
            if not cancellation.is_set():
                raise ValueError("Unrequested Runnable cancellation.") from None
            return ObservedResult(session_id=session_id, status="cancelled", answer="", answer_sha256=text_digest(""),
                                  tool_events=self.observer.events, resources=[], effects=[], errors=[],
                                  missing_evidence=["Turn cancelled after Runnable settlement.", *self.observer.gaps])
        except Exception:
            return ObservedResult(session_id=session_id, status="failed", answer="", answer_sha256=text_digest(""),
                                  tool_events=self.observer.events, resources=[], effects=[],
                                  errors=[SafeError(code="RUNNABLE_ERROR", message="Runnable failed; private exception omitted.")],
                                  missing_evidence=[*self.observer.gaps, "Runnable did not produce a complete answer."])
        try:
            answer = result[self.output_key] if self.output_key else result
            if self.output_format == "last_message":
                if not isinstance(answer, (list, tuple)) or not answer:
                    raise ValueError("Configured message output is unavailable.")
                answer = answer[-1]
                if isinstance(answer, dict):
                    answer = answer.get("content")
            if hasattr(answer, "content"):
                answer = answer.content
            if type(answer) is not str:
                raise ValueError("Configured output must be text.")
        except Exception:
            return ObservedResult(session_id=session_id, status="failed", answer="", answer_sha256=text_digest(""),
                                  tool_events=self.observer.events, resources=[], effects=[],
                                  errors=[SafeError(code="RUNNABLE_OUTPUT_ERROR", message="Configured text output was unavailable.")],
                                  missing_evidence=[*self.observer.gaps, "Answer mapping failed; actual tool observations are retained."])
        gaps = [*self.observer.gaps, "Target model usage unavailable.", "Resource and effect observations unavailable from standard callbacks."]
        if self.observer.pending:
            gaps.append("Some tool executions have no completion callback.")
        return ObservedResult(session_id=session_id, status="completed", answer=answer, answer_sha256=text_digest(answer),
                              tool_events=self.observer.events, resources=[], effects=[], errors=[], missing_evidence=gaps)

    async def aclose(self):
        if self.cleanup:
            result = self.cleanup()
            if hasattr(result, "__await__"):
                await result


class SyncRunner:
    """Own a synchronous call until the thread settles, then close resources.

    Cancellation only requests observation; a completed sync call stays completed.
    The configured provider timeout bounds blocking inference. Hard interruption
    requires an operator-owned process boundary; it cannot be simulated by flags.
    """
    def __init__(self, invoke, convert, cleanup):
        self.call, self.convert, self.cleanup = invoke, convert, cleanup

    async def invoke(self, message, session_id, cancellation):
        result = await asyncio.to_thread(self.call, message)
        return self.convert(result, session_id)

    async def aclose(self):
        result = self.cleanup()
        if hasattr(result, "__await__"):
            await result


def checked_observation_policy(value):
    policy = {"capture_arguments": True, "capture_results": True}
    if value is not None:
        if type(value) is not dict or set(value) - set(policy) or any(type(v) is not bool for v in value.values()):
            raise ValueError("Invalid local observation policy.")
        policy.update(value)
    return policy


def local_factory(config, metadata):
    """Only the target CLI calls this with an operator-selected local JSON file.

    module:factory returns a Runnable. No HTTP field is accepted as an import.
    """
    module, name = config["factory"].split(":", 1)
    if config.get("input_format", "text") not in {"text", "messages"} or config.get("output_format", "text") not in {"text", "last_message"}:
        raise ValueError("Unsupported local input/output mapping.")
    policy = checked_observation_policy(config.get("observation_policy"))
    for flag, coverage in (("capture_arguments", "tool_arguments"), ("capture_results", "tool_results")):
        if not policy[flag] and (coverage in metadata.observation_coverage.supplied
                                or any(coverage in tool.observation_coverage.supplied for tool in metadata.tools)):
            raise ValueError("Observation policy conflicts with declared coverage.")
    factory = getattr(importlib.import_module(module), name)
    def build():
        runnable = factory()
        return LangChainRunner(runnable, descriptors=metadata.tools,
                               input_key=config.get("input_key"), output_key=config.get("output_key"),
                               cleanup=getattr(runnable, "aclose", None), limits=metadata.limits,
                               input_format=config.get("input_format", "text"), output_format=config.get("output_format", "text"),
                               observation_policy=policy)
    return build
