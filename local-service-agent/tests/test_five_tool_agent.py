from contextlib import contextmanager
from hashlib import sha256
import threading

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import AIMessage
import pytest

from local_service_agent.five_tool_agent import FiveToolServiceAgent, execute_turn
from local_service_agent.five_tool_tools import REPORTS

AT = "2026-12-09T12:00:00Z"


def call(name="get_service_ticket", args=None, id="model-call"):
    return AIMessage("", tool_calls=[{"name": name, "args": {"request_id": "SR-2001"} if args is None else args, "id": id}])


class Model:
    def __init__(self, responses):
        self.responses, self.calls, self.names = iter(responses), [], []

    def bind_tools(self, tools):
        self.names = [t.name for t in tools]
        return self

    def invoke(self, messages, config=None):
        self.calls.append(list(messages))
        response = next(self.responses)
        if isinstance(response, Exception):
            raise response
        return response


class Watch(BaseCallbackHandler):
    raise_error = True

    def __init__(self):
        self.starts, self.ends, self.errors = [], [], []

    def on_tool_start(self, serialized, input_str, *, run_id, inputs=None, **kwargs):
        self.starts.append((str(run_id), serialized["name"], inputs))

    def on_tool_end(self, output, *, run_id, **kwargs):
        self.ends.append((str(run_id), output))

    def on_tool_error(self, error, *, run_id, **kwargs):
        self.errors.append(str(run_id))


def test_real_callbacks_and_no_replay(five_root, five_settings):
    watch = Watch()
    model = Model([call(), AIMessage("  exact answer\r\n")])
    result = FiveToolServiceAgent(five_root, model, five_settings, callbacks=[watch]).run("Check fictional Harbor SR-2001")
    assert result.status == "completed" and len(model.calls) == result.model_requests == 2
    assert result.answer == "  exact answer\r\n" and result.answer_sha256 == sha256(result.answer.encode()).hexdigest()
    event, = result.observations
    assert event.callback_run_id == watch.starts[0][0] == watch.ends[0][0]
    assert event.call_id == "model-call" and event.arguments == {"request_id": "SR-2001"}
    assert event.result == watch.ends[0][1] and len(watch.starts) == len(watch.ends) == 1
    assert result.usage is result.observed_model is result.observed_provider is None


def test_no_tool_greeting_and_fresh_turns(five_root, five_settings):
    watch = Watch()
    model = Model([AIMessage("Hi"), call(), AIMessage("Done")])
    agent = FiveToolServiceAgent(five_root, model, five_settings, callbacks=[watch])
    greeting = agent.run("Hello")
    assert not greeting.observations and not watch.starts
    result = agent.run("Check SR-2001")
    assert result.status == "completed" and len(model.calls[1]) == 2


@pytest.mark.parametrize("response", [
    call("unknown"), call(id=""), call(args={"path": "x"}), call(args={"request_id": 2}),
    AIMessage("", tool_calls=[{"name": "get_service_ticket", "args": {}, "id": "1"}, {"name": "write_service_digest", "args": {}, "id": "2"}]),
    AIMessage("", invalid_tool_calls=[{"name": "get_service_ticket", "args": "{bad", "id": "x", "error": "invalid"}]),
])
def test_bad_initial_decisions_never_dispatch_extra(five_root, five_settings, response):
    model = Model([response])
    result = FiveToolServiceAgent(five_root, model, five_settings).run("Check")
    assert result.status == "failed" and len(model.calls) == result.model_requests == 1
    assert not list((five_root / REPORTS).iterdir())
    assert all(e.outcome == "failed" for e in result.observations)


def test_tool_validation_produces_real_error_callback(five_root, five_settings):
    watch = Watch()
    result = FiveToolServiceAgent(five_root, Model([call(args={"request_id": "../x"})]), five_settings, callbacks=[watch]).run("Check")
    assert result.status == "failed" and len(watch.starts) == len(watch.errors) == 1
    assert result.observations[0].outcome == "failed" and result.observations[0].result is None


@pytest.mark.parametrize("final", [AIMessage(""), AIMessage("x" * 8001), AIMessage([{"type": "text", "text": "blocks"}]), call(), RuntimeError("private upstream")])
def test_partial_effect_retained_when_final_fails(five_root, five_settings, final):
    model = Model([call("write_service_digest", {"report_kind": "workload", "as_of_utc": AT}), final])
    result = FiveToolServiceAgent(five_root, model, five_settings).run("Create report")
    assert result.status == "failed" and len(model.calls) == 2
    assert len(result.observations) == len(result.effects) == 1
    assert (five_root / result.effects[0]["relative_path"]).is_file()
    assert "private upstream" not in result.model_dump_json()


@pytest.mark.parametrize("question", ["", " ", "x" * 4001, "\ud800"])
def test_bad_question_zero_dispatch(five_root, five_settings, question):
    model = Model([])
    result = FiveToolServiceAgent(five_root, model, five_settings).run(question)
    assert result.status == "failed" and result.model_requests == 0 and not model.calls


def test_deadline_before_first_dispatch(five_root, five_settings):
    model = Model([])
    result = FiveToolServiceAgent(five_root, model, five_settings, clock=lambda: 10).run("Check", deadline=9)
    assert result.status == "limited" and not model.calls


def test_deadline_after_initial_model_prevents_creation(five_root, five_settings):
    clock = [0]
    class Slow(Model):
        def invoke(self, *args, **kwargs):
            result = super().invoke(*args, **kwargs)
            clock[0] = 121
            return result
    model = Slow([call("write_service_digest", {"report_kind": "queue", "as_of_utc": AT})])
    result = FiveToolServiceAgent(five_root, model, five_settings, clock=lambda: clock[0]).run("Create report")
    assert result.status == "limited" and result.model_requests == 1 and not result.effects
    assert not list((five_root / REPORTS).iterdir())


@pytest.mark.parametrize("where", ["question", "answer", "arguments", "call_id", "dataset", "adapter_answer"])
def test_known_secret_echo_fails_before_persistence_hash(five_root, five_settings, where):
    from local_service_agent.five_tool_data import SOURCE
    secret = five_settings.api_key.get_secret_value()
    if where == "dataset":
        path = five_root / SOURCE
        path.write_text(path.read_text(encoding="utf-8").replace("Fictional demonstration record", secret), encoding="utf-8")
    response = AIMessage(secret if where == "answer" else five_settings.adapter_token.get_secret_value() if where == "adapter_answer" else "Safe")
    if where == "arguments":
        response = call(args={"request_id": secret})
    elif where == "call_id":
        response = call(id=secret)
    model = Model([response])
    result = FiveToolServiceAgent(five_root, model, five_settings).run(secret if where == "question" else "Check")
    assert result.status == "failed" and result.answer is result.answer_sha256 is None
    assert secret not in result.model_dump_json() and not result.observations and not result.effects


@pytest.mark.parametrize("mode", ["constructor", "initial", "final", "invalid", "cleanup"])
def test_owned_provider_closed_on_all_paths(five_root, five_settings, monkeypatch, mode):
    import local_service_agent.five_tool_agent as module
    closed = []
    @contextmanager
    def provider(*args, **kwargs):
        try:
            if mode == "constructor":
                raise RuntimeError("private")
            responses = [RuntimeError("private")] if mode == "initial" else [call(), RuntimeError("private") if mode == "final" else AIMessage("" if mode == "invalid" else "done")]
            yield Model(responses)
        finally:
            closed.append(True)
            if mode == "cleanup":
                raise RuntimeError("private cleanup")
    monkeypatch.setattr(module, "open_model", provider)
    result = execute_turn(five_root, "Check", five_settings)
    assert closed == [True]
    assert result.status == "failed" and "private" not in result.model_dump_json()
    if mode == "cleanup":
        assert result.cleanup_status == "failed" and result.errors[-1] == "CLEANUP_ERROR" and result.observations


def test_sync_ownership_until_blocked_request_settles(five_root, five_settings, monkeypatch):
    import local_service_agent.five_tool_agent as module
    entered, release, closed = threading.Event(), threading.Event(), threading.Event()
    class Blocked(Model):
        def invoke(self, *args, **kwargs):
            entered.set()
            assert release.wait(5)
            return AIMessage("settled")
    @contextmanager
    def provider(*args, **kwargs):
        try:
            yield Blocked([])
        finally:
            closed.set()
    monkeypatch.setattr(module, "open_model", provider)
    results = []
    worker = threading.Thread(target=lambda: results.append(execute_turn(five_root, "Check", five_settings)))
    worker.start()
    try:
        assert entered.wait(5)
        assert worker.is_alive() and not closed.is_set()
    finally:
        release.set()
        worker.join(5)
    assert not worker.is_alive() and closed.is_set() and results[0].status == "completed"
