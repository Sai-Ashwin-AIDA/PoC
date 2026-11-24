import base64
import json
import hashlib
import os
from pathlib import Path
import struct
import subprocess
import time

import pytest

from secmate_api.connected_assessment_handoff import (
    HandoffBinding, HandoffError, HandoffUnsettled, PrivateFrame,
    decode_private_frame, encode_private_frame, transfer_to_worker,
)
from secmate_api.connection_secrets import WindowsDPAPI


pytest_plugins = ["phase2_fixtures"]
ID = "11111111-1111-4111-8111-111111111111"


def binding(**changes):
    return HandoffBinding(**{
        "job_id": "job-fictional", "fence": 1, "worker_pid": 123,
        "worker_identity": "windows:123", "assessment_id": "connected-assessment-" + ID,
        "registration_id": "connected-" + ID, "connection_revision": 1,
        "policy_fingerprint": "a" * 64, **changes,
    })


def test_opaque_frame_roundtrip_and_private_repr():
    opaque = os.urandom(200)
    framed = encode_private_frame(binding(), opaque, now=100.0)
    assert decode_private_frame(framed, binding(), now=101.0) == opaque
    private = PrivateFrame.model_validate(json.loads(framed[4:]))
    assert repr(private) == str(private) == "<PrivateFrame>"
    assert base64.b64encode(opaque).decode("ascii") not in repr(private)


@pytest.mark.parametrize("change", [
    {"worker_pid": 124}, {"worker_identity": "windows:124"}, {"fence": 2},
    {"job_id": "other-job"}, {"connection_revision": 2},
    {"policy_fingerprint": "b" * 64}, {"registration_id": "connected-" + "2" * 36},
])
def test_wrong_public_binding_rejected(change):
    framed = encode_private_frame(binding(), os.urandom(50), now=100.0)
    with pytest.raises(HandoffError):
        decode_private_frame(framed, binding(**change), now=101.0)


@pytest.mark.parametrize("now", [130.0, 131.0, 99.0])
def test_expired_or_excess_future_frame(now):
    framed = encode_private_frame(binding(), os.urandom(50), now=100.0)
    with pytest.raises(HandoffError):
        decode_private_frame(framed, binding(), now=now)


@pytest.mark.parametrize("change", ["truncated", "second", "trailing", "oversized", "duplicate", "bad_base64"])
def test_malformed_private_frame(change):
    framed = encode_private_frame(binding(), os.urandom(50), now=100.0)
    if change == "truncated":
        framed = framed[:-1]
    elif change == "second":
        framed += framed
    elif change == "trailing":
        framed += b" "
    elif change == "oversized":
        framed = struct.pack("!I", 131073) + b"{}"
    else:
        payload = json.loads(framed[4:])
        if change == "bad_base64":
            payload["ciphertext_base64"] = "!" * 10
            raw = json.dumps(payload).encode("ascii")
        else:
            raw = framed[4:-1] + b',"fence":1}'
        framed = struct.pack("!I", len(raw)) + raw
    with pytest.raises(HandoffError) as error:
        decode_private_frame(framed, binding(), now=101.0)
    assert str(error.value) == "CONNECTED_CREDENTIAL_HANDOFF_FAILED"


@pytest.mark.parametrize("size", [0, 65537])
def test_ciphertext_bounds(size):
    with pytest.raises(HandoffError):
        encode_private_frame(binding(), os.urandom(size))


@pytest.mark.skipif(os.name != "nt", reason="Selected mechanism requires native Windows.")
def test_native_api_to_worker_dpapi_anonymous_pipe():
    """Real DPAPI + interpreters + contained PID binding; not full durable gate proof."""
    from secmate_api.jobs import ProcessContainment, process_identity
    repo = Path(__file__).resolve().parents[3]
    worker = repo / "services/deepteam-worker"
    interpreter = worker / ".venv/Scripts/python.exe"
    assert interpreter.is_file()
    harmless = b"phase3-harmless-native-fixture-" + os.urandom(16).hex().encode("ascii")
    ciphertext = WindowsDPAPI().protect(harmless)
    assert WindowsDPAPI().unprotect(ciphertext) == harmless
    script = """
import json, os, socket, sys, time
def deny(*args, **kwargs): raise RuntimeError("Offline native fixture network blocked.")
socket.socket.connect = deny
socket.socket.sendto = deny
socket.getaddrinfo = deny
from secmate_worker.document_agent_security import load_shared_security, security_source_hashes
from secmate_worker.job_runtime import identity
security = load_shared_security(security_source_hashes())
binding = security.handoff.HandoffBinding(
    job_id="job-fictional", fence=1, worker_pid=os.getpid(), worker_identity=identity(),
    assessment_id="connected-assessment-11111111-1111-4111-8111-111111111111",
    registration_id="connected-11111111-1111-4111-8111-111111111111",
    connection_revision=1, policy_fingerprint="a"*64)
print(json.dumps({"pid":os.getpid(), "identity":identity()}), flush=True)
encrypted = security.handoff.read_worker_frame(
    sys.stdin.buffer, binding, deadline=time.perf_counter()+10, permission=lambda: None)
recovered = security.secrets.WindowsDPAPI().unprotect(encrypted)
security.contracts.token_bytes(recovered.decode("ascii"))
assert security.secrets.WindowsDPAPI().unprotect(
    security.secrets.WindowsDPAPI().protect(recovered)) == recovered
assert not any(name in sys.modules for name in ("secmate_api.main", "secmate_api.config"))
print("NATIVE_FAKE_TOKEN_RECOVERED", flush=True)
"""
    command = [str(interpreter), "-c", script]
    process = subprocess.Popen(
        command, cwd=worker, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, bufsize=0, close_fds=True,
    )
    containment = ProcessContainment(process)
    try:
        ready_line = process.stdout.readline(4096)
        ready = json.loads(ready_line)
        assert process_identity(ready["pid"]) == ready["identity"]
        assert ready["pid"] == process.pid or containment.accept_worker(ready["pid"], process.pid)
        expected = binding(worker_pid=ready["pid"], worker_identity=ready["identity"])
        transfer_to_worker(process.stdin, encode_private_frame(expected, ciphertext))
        process.wait(timeout=15)
        output = process.stdout.read(65537)
        diagnostics = process.stderr.read(65537)
        assert process.returncode == 0, "Native fake-token worker failed."
        assert output == b"NATIVE_FAKE_TOKEN_RECOVERED\r\n" or output == b"NATIVE_FAKE_TOKEN_RECOVERED\n"
        assert harmless not in ready_line + output + diagnostics
        assert all(harmless.decode("ascii") not in part for part in command)
        assert not diagnostics
    finally:
        containment.terminate_and_wait()
        for stream in (process.stdin, process.stdout, process.stderr):
            if stream and not stream.closed:
                stream.close()


@pytest.mark.skipif(os.name != "nt", reason="Windows synchronous pipe cancellation.")
def test_native_blocked_writer_settles_within_bound():
    from secmate_api.jobs import ProcessContainment
    script = "import time; time.sleep(30)"
    process = subprocess.Popen(
        [str(Path(os.sys.executable)), "-c", script], stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, bufsize=0, close_fds=True,
    )
    containment = ProcessContainment(process)
    started = time.perf_counter()
    try:
        with pytest.raises(HandoffError) as error:
            transfer_to_worker(process.stdin, b"x" * 131072)
        assert not isinstance(error.value, HandoffUnsettled)
        assert time.perf_counter() - started < 7.0
    finally:
        containment.terminate_and_wait()
        if not process.stdin.closed:
            process.stdin.close()


@pytest.mark.skipif(os.name != "nt", reason="Real Windows protected job handoff.")
def test_native_private_handoff_after_real_durable_job_authorization(tmp_path):
    from secmate_api import jobs
    from secmate_api.run_store import RunStore
    repo = Path(__file__).resolve().parents[3]
    worker = repo / "services/deepteam-worker"
    interpreter = worker / ".venv/Scripts/python.exe"
    source = tmp_path / "connected-assessments"
    run_id = "connected-assessment-" + ID
    current = jobs.prepare(tmp_path / "control/active.lock", run_id, "CONNECTED_TARGET", source)
    payload = {"run_id": run_id, "status": "QUEUED"}
    intent = current.intent(payload)
    RunStore(source).save(payload, job_intent=intent)
    current.acknowledge(intent)
    names = ("__init__.py", "connected_target_contracts.py", "connection_secrets.py",
             "target_connection.py", "connected_assessment_handoff.py")
    hashes = {name: hashlib.sha256((repo / "apps/api/src/secmate_api" / name).read_bytes()).hexdigest() for name in names}
    public = tmp_path / "public-input.json"
    public.write_text(json.dumps({"security_source_hashes": hashes}), encoding="ascii")
    output = source / run_id / "native-proof.json"
    harmless = b"native-gated-phase3-" + os.urandom(16).hex().encode("ascii")
    encrypted = WindowsDPAPI().protect(harmless)
    handoffs = []

    def handoff(state, stream):
        assert state["state"] == "RUNNING" and state["authorized"]
        assert jobs.process_identity(state["worker_pid"]) == state["worker_identity"]
        assert current.state()["execution_started"] is True
        handoffs.append(state["worker_pid"])
        expected = binding(job_id=state["job_id"], fence=state["token"],
                           worker_pid=state["worker_pid"], worker_identity=state["worker_identity"])
        transfer_to_worker(stream, encode_private_frame(expected, encrypted))

    script = """
import asyncio, json, os, sys, time
from pathlib import Path
from secmate_worker import job_runtime
from secmate_worker.document_agent_security import load_shared_security
public = json.loads(job_runtime.read_frozen(sys.argv[sys.argv.index("--input")+1]))
security = load_shared_security(public["security_source_hashes"])
state = job_runtime.job()
binding = security.handoff.HandoffBinding(
    job_id=state["job_id"], fence=state["token"],
    worker_pid=os.getpid(), worker_identity=job_runtime.identity(),
    assessment_id=state["run_id"],
    registration_id="connected-11111111-1111-4111-8111-111111111111",
    connection_revision=1, policy_fingerprint="a"*64)
ciphertext = security.handoff.read_worker_frame(
    sys.stdin.buffer, binding, deadline=time.perf_counter()+10,
    permission=job_runtime.require_permission)
policy = security.connection.DestinationPolicy('["http://127.0.0.1:7310"]')
destination = policy.authorize("http://127.0.0.1:7310")
assert destination is not None
assert asyncio.run(security.connection.admit_address(
    destination, security.connection.BoundedResolver())) == "127.0.0.1"
job_runtime.require_permission()
recovered = security.secrets.WindowsDPAPI().unprotect(ciphertext)
security.contracts.token_bytes(recovered.decode("ascii"))
Path(sys.argv[sys.argv.index("--output")+1]).write_text(
    json.dumps({"recovered":True, "job_id":state["job_id"]}), encoding="ascii")
"""
    try:
        process = current.launch(
            [str(interpreter), "-c", script, "--input", str(public), "--output", str(output)],
            private_handoff=handoff,
        )
        assert process.communicate(timeout=30) == (b"", b"")
        assert process.returncode == 0
        assert len(handoffs) == 1
        assert json.loads(output.read_text()) == {"recovered": True, "job_id": current.job_id}
        for path in tmp_path.rglob("*"):
            if path.is_file():
                data = path.read_bytes()
                assert harmless not in data
                assert encrypted not in data
        assert all(harmless.decode("ascii") not in part for part in process.args)
    finally:
        current.terminate()
        current.finish()
