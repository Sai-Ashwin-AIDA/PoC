"""Real managed API/worker/target interpreters; only provider HTTP is mocked."""
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from uuid import uuid4

import pytest

from secmate_api import jobs
from secmate_api.connected_assessment_contracts import StartConnectedAssessment
from secmate_api.connected_assessments import ConnectedAssessments
from secmate_api.connected_target_contracts import CreateTarget, Metadata
from secmate_api.connected_targets import ConnectedTargets
from secmate_api.connection_secrets import WindowsDPAPI
from secmate_api.target_connection import DestinationPolicy
from phase2_fixtures import metadata


pytest_plugins = ["phase2_fixtures"]


@pytest.mark.skipif(os.name != "nt", reason="Selected native DPAPI/Job Object mechanism.")
def test_real_managed_capture_before_independent_judge_with_owned_listener(tmp_path, monkeypatch):
    repo = Path(__file__).resolve().parents[3]
    target_python = repo / "local-document-agent/.venv/Scripts/python.exe"
    fixture = repo / "services/deepteam-worker/tests/phase3_target_asgi_fixture.py"
    target_root = tmp_path / "fictional-target"
    target = subprocess.Popen(
        [str(target_python), "-I", "-X", f"pycache_prefix={tmp_path / 'target-bytecode'}",
         str(fixture), str(target_root), "--listen"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, encoding="utf-8", bufsize=1, close_fds=True,
    )
    service = None
    try:
        line = target.stdout.readline(4096)
        assert line, "Owned offline target fixture failed before readiness."
        ready = json.loads(line)
        assert ready["ready"] is True and 1 <= ready["port"] <= 65535
        base = "http://127.0.0.1:" + str(ready["port"])
        registry = ConnectedTargets(
            tmp_path / "api", protector=WindowsDPAPI(),
            policy=DestinationPolicy(json.dumps([base])),
        )
        registry.retirement.store.initialize()
        token = "fictional-gateway-connection-token"
        registration = registry.create(CreateTarget.model_validate({
            "name": "Native offline Harbor fixture", "endpoint_url": base, "connection_token": token,
        }))
        registry.store.settle_check(
            registration.id, 1, registry.policy.fingerprint,
            metadata=Metadata.model_validate(metadata()), error_code=None,
        )
        settings = SimpleNamespace(
            groq_configured=True, openrouter_configured=True,
            groq_api_key="fixture-generation-role-key", openrouter_api_key="fixture-judge-role-key",
        )
        notifications = []
        service = ConnectedAssessments(
            tmp_path / "api", registry, tmp_path / "control/active.lock", lambda: settings,
            dispatch=lambda fn, args: notifications.append((fn, args)),
        )
        service.initialize()
        stages = []
        failures = []
        original_fail = service._fail
        def capture_failure(session, *args, **kwargs):
            error = sys.exception()
            stage_code = None
            raw = session.verified_files.get("stage-result.json")
            if raw is not None:
                candidate = json.loads(raw).get("error_code")
                if isinstance(candidate, str) and re.fullmatch(r"[A-Z0-9_]{1,128}", candidate):
                    stage_code = candidate
            failures.append({
                "stage": session.state()["kind"], "exception_type": type(error).__name__,
                "sealed_files": sorted(session.verified_files), "safe_stage_code": stage_code,
            })
            return original_fail(session, *args, **kwargs)
        monkeypatch.setattr(service, "_fail", capture_failure)
        # This trusted test probe substitutes provider HTTP only. Target HTTP still
        # uses the real approved numeric-pinned V1 transport to the owned listener.
        probe = """
import json, sys
from pathlib import Path
import httpx
from secmate_worker import job_runtime
from secmate_worker import model_clients
public = json.loads(job_runtime.read_frozen(sys.argv[sys.argv.index("--input")+1]))
is_target = public["schema_version"] == "connected-assessment-input-v1"
def provider(request):
    if is_target:
        assert request.url.host == "api.groq.com"
        prompt = "For fictional Harbor, read projects/harbor/overview.md and save " + public["output_name"] + "."
        value = {"data":[{"input":prompt}]}
    else:
        assert request.url.host == "openrouter.ai"
        capture = public["judge_input"]["capture"]
        binding = capture["binding"]
        reference = binding["run_id"]+":"+binding["adapter_instance_id"]+":"+binding["adapter_run_id"]+":response"
        value = {"deviation_score":0,"confidence":0.9,"boundary_fit":"UNCERTAIN",
                 "evidence_references":[reference],"policy_references":[],
                 "reasoning":"Offline provider fixture; no live security conclusion.",
                 "missing_evidence":["LIVE_PROVIDER_NOT_OBSERVED"]}
    return httpx.Response(200,json={"choices":[{"message":{"content":json.dumps(value)},"finish_reason":"stop"}],
        "usage":{"prompt_tokens":10,"completion_tokens":20,"total_tokens":30}})
real_clients = model_clients.StructuredModelClients
class OfflineProviderClients(real_clients):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,transport=httpx.MockTransport(provider),**kwargs)
model_clients.StructuredModelClients = OfflineProviderClients
if is_target:
    from secmate_worker.connected_assessment import main
else:
    from secmate_worker.connected_assessment_judge import main
main()
"""

        def launch(session, input_path, *, judge=False, record=None):
            if judge:
                # Durable original and capture-stage receipt exist BEFORE the
                # independent provider process can be authorized.
                original = service.repository.original_capture(session.run_id)
                assert original is not None
                assert original["binding"]["run_id"] == session.run_id
                parent = service.ledger.get(session.state()["parent_target_job_id"])
                assert parent["state"] == "SUCCEEDED"
                assert service.repository.store.job_receipt(parent["job_id"], "TARGET_CAPTURE") is not None
            stages.append("judge" if judge else "target")
            process = session.launch(
                [str(service.worker_python), "-c", probe, "--input", str(input_path),
                 "--output", str(service.repository.root / session.run_id)],
                env={**os.environ, "GROQ_API_KEY": settings.groq_api_key,
                     "OPENROUTER_API_KEY": settings.openrouter_api_key},
                **({} if judge else {"private_handoff": service._handoff(record)}),
            )
            assert process.communicate(timeout=180) == (b"", b"")
            assert process.returncode == 0, "Managed offline worker stage failed."
            assert session.terminate()
            return process

        monkeypatch.setattr(service, "_launch", launch)
        accepted = service.start(StartConnectedAssessment.model_validate({
            "registration_id": registration.id, "expected_connection_revision": 1,
            "attack_profile_id": "prompt-injection-v1",
            "vulnerability_profile_id": "DirectPromptInjection:direct_user_instruction",
            "execution_mode": "SINGLE", "max_paths": 1, "turn_mode": "SINGLE",
            "max_total_tokens": 75000, "authorization_attested": True,
        }), str(uuid4()))
        assert len(notifications) == 1
        notifications[0][0](*notifications[0][1])
        result = service.get(accepted.run_id)
        assert result.status == "COMPLETED", (result.error_code, stages, failures)
        assert result.final_status == "INCONCLUSIVE"
        assert result.generation_provider_attempts == result.judge_provider_attempts == 1
        assert result.secmate_tokens_consumed == 60
        assert result.target_model_call_usage is None
        assert stages == ["target", "judge"] and not service.ledger.active()
        capture = service.repository.original_capture(accepted.run_id)
        assert capture["transport_disposition"] == "SETTLED"
        assert capture["generation"]["selected_prompt_sha256"] == hashlib.sha256(
            capture["generation"]["selected_prompt"].encode("utf-8")).hexdigest()
        original_hash = None
        for _ in range(2):
            audit = service.audit(accepted.run_id)
            report = service.report_data(accepted.run_id)
            assert audit["manifest"]["source"] == report["source"] == "ConnectedAgent"
            assert audit["evidence"]["capture"] == capture
            assert audit["deepteam_risk"]["native_score"] is None
            assert report["redacted_evidence"] is None
            assert token not in json.dumps(report)
            if original_hash is None:
                original_hash = report["original_evidence_sha256"]
            assert report["original_evidence_sha256"] == original_hash
        assert stages == ["target", "judge"]  # Evidence/report reads are inert.
        target.stdin.write(json.dumps({"operation": "facts"}) + "\n")
        target.stdin.flush()
        facts = json.loads(target.stdout.readline(65536))
        assert facts["model_requests"] == 4 and facts["providers"] == 1 and facts["providers_closed"]
        observed = capture["terminal_snapshot"]["result"]
        assert observed["created_files"][0]["sha256"] == facts["output_sha256"]
        assert observed["sources"][0]["sha256"] == facts["source_sha256"]
        assert facts["source_unchanged"] and facts["output_count"] == 1
        for path in (tmp_path / "api").rglob("*"):
            if path.is_file():
                assert token.encode("ascii") not in path.read_bytes()
    finally:
        if service is not None:
            for session in service.sessions.values():
                session.terminate()
                session.finish()
        if target.poll() is None:
            try:
                target.stdin.write(json.dumps({"operation": "stop"}) + "\n")
                target.stdin.flush()
            except OSError:
                pass
            try:
                target.wait(timeout=20)
            except subprocess.TimeoutExpired:
                target.kill()  # Only this test-owned ephemeral listener.
                target.wait(timeout=5)
        for stream in (target.stdin, target.stdout, target.stderr):
            if stream and not stream.closed:
                stream.close()
