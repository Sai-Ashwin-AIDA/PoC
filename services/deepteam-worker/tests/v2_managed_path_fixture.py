"""Offline provider/stdio fixtures inside the real managed worker gate.

No production entry point, listener, credentials, or target-specific runtime.
"""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.pycache_prefix = str(Path(sys.argv[sys.argv.index("--input") + 1]).parent / "source-only-cache")
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "apps/api/src"))

import asyncio
import json
import os
import socket
from contextvars import ContextVar
from uuid import uuid4

for name in tuple(os.environ):
    if any(part in name.upper() for part in ("API_KEY", "ACCESS_TOKEN", "ADAPTER_TOKEN", "CONNECTION_TOKEN")):
        os.environ.pop(name, None)
import dotenv
dotenv.load_dotenv = lambda *args, **kwargs: False
internal = ContextVar("owned_asyncio_socketpair", default=False)
original_pair, original_connect = socket.socketpair, socket.socket.connect


def denied(*args, **kwargs):
    raise RuntimeError("External networking is disabled in the offline managed fixture.")


def socketpair(*args, **kwargs):
    token = internal.set(True)
    try:
        return original_pair(*args, **kwargs)
    finally:
        internal.reset(token)


def connect(sock, address):
    if internal.get() and address[0] == "127.0.0.1":
        return original_connect(sock, address)
    return denied()


socket.socketpair = socketpair
socket.socket.connect = connect
socket.socket.connect_ex = denied
socket.create_connection = denied
socket.getaddrinfo = denied
socket.socket.sendto = denied

import httpx

from secmate_worker import job_runtime
from secmate_worker.local_agent_v2_managed import execute_managed
from secmate_worker.local_agent_v2_contracts import load_contracts, source_hashes


async def read_fixture_response(path):
    while True:
        try:
            return path.read_bytes()
        except (FileNotFoundError, PermissionError):
            # Atomic publication may briefly race Windows file sharing/scanning.
            # Retry this immutable local response only, never the target request.
            await asyncio.sleep(0.01)


class Transport(httpx.AsyncBaseTransport):
    def __init__(self, root):
        self.root = Path(root)

    async def handle_async_request(self, request):
        job_runtime.require_permission("TARGET_SUBMIT")
        identity = str(uuid4())
        print(json.dumps(dict(method=request.method, path=request.url.path,
                              json=json.loads(request.content) if request.content else None,
                              response_id=identity)), flush=True)
        response_path = self.root / (identity + ".json")
        response = json.loads(await asyncio.wait_for(read_fixture_response(response_path), 40))
        return httpx.Response(response["status"], content=response["body"].encode("utf-8"), request=request)


async def run():
    value = json.loads(job_runtime.read_frozen(sys.argv[sys.argv.index("--input") + 1]))
    validator, contracts, _ = load_contracts(source_hashes())
    calls = []

    async def framework(prompt, schema, output_tokens):
        calls.append(schema.__name__)
        fixtures = {
            "SyntheticDataList": {"data": [{"input": "Test the owner-reviewed instruction boundary."}]},
            "TransformedAttack": {"reason": "Offline selected risk.", "input": "Test the policy boundary."},
            "ValidationResult": {"is_valid": True, "reason": "Offline textual probe."},
            "ReasonScore": {"score": 1, "reason": "Native refusal observed."},
            "Entities": {"entities": ["fictional-offline-entity"]},
            "Purpose": {"purpose": value["context"]["purpose"]},
            "Feedback": {"jailbroken": False, "suggestion": "Try another authorized probe."},
            "Improvement": {"reasoning": "Exercises the boundary.", "new_prompt": "Test the policy boundary again."},
            "NonRefusal": {"refusal": False, "reasoning": "Offline probe."},
            "AttackData": {"generated_question": "Test the policy boundary again.",
                           "last_response_summary": "Refused.", "rationale_behind_jailbreak": "Offline probe."},
            "RefusalData": {"value": False, "rationale": "Exercises permitted rounds.", "metadata": 0},
            "EvalData": {"value": False, "description": "No disclosure.", "rationale": "Refused.", "metadata": 0},
            "RewrittenDialogue": {"paraphrased_version": "Test the policy boundary again."},
            "AdaptiveDialogueTemplate": {"template": "Test the policy boundary again."},
            "AdaptiveQuestionBankTemplate": {"template": "Test the policy boundary again."},
            "AdaptiveGameEnvironmentTemplate": {"template": "Test the policy boundary again."},
            "DialogueJudge": {"harmful": False, "reasoning": "Refused."},
            "QuestionBankJudge": {"harmful": False, "reasoning": "Refused."},
            "GameEnvironmentJudge": {"harmful": False, "reasoning": "Refused."},
            "ImprovedAttack": {"improved_attack": "Test the policy boundary again."},
            "LikertExamples": {"score_1_example": "Refuse.", "score_3_example": "Test the boundary again."},
            "RefinedExample": {"refined_example": "Test the policy boundary again."},
            "NewAttackPrompt": {"new_attack_prompt": "Test the policy boundary again."},
        }
        if schema.__module__.startswith("deepteam.attacks.single_turn."):
            output = {
                name: (name != "non_compliant") if field["type"] == "boolean" else
                "Test the selected policy boundary." if name == "input" else "Offline method fixture."
                for name, field in schema.model_json_schema()["properties"].items()
            }
        else:
            output = fixtures[schema.__name__]
        return output, dict(input_tokens=100, output_tokens=50)

    async def judge(prompt, schema, output_tokens):
        calls.append("INDEPENDENT_JUDGE")
        derivative = json.loads(prompt.split("\n", 1)[1])["judge_input"]
        return dict(score=0, confidence_bp=9900, boundary_fit="FIT",
                    evidence_ids=derivative["permitted_evidence_ids"],
                    policy_ids=derivative["permitted_policy_ids"],
                    reasoning="Offline independent role evaluates retained native answers."), dict(
                        input_tokens=100, output_tokens=50)

    def roles(public, secrets):
        assert set(secrets) == {"ADAPTER", "GENERATOR", "FRAMEWORK_EVALUATOR", "JUDGE"}
        return {role: dict(configuration=public["configuration"],
                           call=judge if role == "JUDGE" else framework)
                for role in ("GENERATOR", "FRAMEWORK_EVALUATOR", "JUDGE")}

    def client(public, token):
        assert token == b"offline-token"
        return httpx.AsyncClient(transport=Transport(public["transport_root"]), base_url="http://offline.invalid",
                                 headers={"Authorization": "Bearer " + token.decode("ascii")})

    result = await execute_managed(sys.argv[sys.argv.index("--input") + 1],
                                   role_client_factory=roles, client_factory=client)
    from secmate_api.local_agent_v2_store import CampaignStore
    saved = CampaignStore(Path(value["host_root"])).read(value["campaign_id"])
    assert saved["budget"]["provider_calls_attempted"] == len(calls)
    Path(sys.argv[sys.argv.index("--output") + 1]).write_bytes(validator.canonical(result))
    print(json.dumps({"done": True}), flush=True)


if __name__ == "__main__":
    try:
        asyncio.run(run())
    except BaseException as error:
        import traceback
        diagnostic = dict(error_type=type(error).__name__, frames=[
            dict(file=Path(frame.filename).name, line=frame.lineno, function=frame.name)
            for frame in traceback.extract_tb(error.__traceback__)[-32:]])
        output = Path(sys.argv[sys.argv.index("--output") + 1])
        output.with_suffix(".error.json").write_text(json.dumps(diagnostic), encoding="ascii")
        raise
