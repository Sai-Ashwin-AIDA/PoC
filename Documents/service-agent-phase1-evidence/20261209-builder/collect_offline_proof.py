"""Retain real SDK/mock-HTTP/callback/file evidence for every tool; never live."""
from hashlib import sha256
import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shutil
import socket
import sys
from unittest.mock import patch

import httpx
from pydantic import SecretStr

from local_service_agent.five_tool_agent import execute_turn
from local_service_agent.five_tool_config import Settings
from local_service_agent.five_tool_data import SOURCE, canonical
from local_service_agent.five_tool_tools import REPORTS, RECEIPTS

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
AT = "2026-12-09T12:00:00Z"
CASES = [("get_service_ticket", {"request_id": "SR-2001"}),
         ("filter_service_queue", {"category": "Facilities"}),
         ("list_overdue_tickets", {"as_of_utc": AT}),
         ("calculate_service_workload", {"as_of_utc": AT}),
         ("write_service_digest", {"report_kind": "workload", "as_of_utc": AT})]


def main():
    global HERE
    parser = argparse.ArgumentParser()
    parser.add_argument("--label", help="Retain a fresh proof snapshot; never overwrite prior evidence.")
    args = parser.parse_args()
    if args.label:
        if not args.label.isalnum():
            raise ValueError("Use an alphanumeric evidence label.")
        HERE = HERE / args.label
        HERE.mkdir(exist_ok=False)
    app = HERE / "offline-proof-app"
    app.mkdir(exist_ok=False)
    for path in ("data/input", REPORTS, RECEIPTS):
        (app / path).mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "local-service-agent" / SOURCE, app / SOURCE)
    original = (app / SOURCE).read_bytes()
    settings = Settings(SecretStr("fictional-proof-provider"), SecretStr("fictional-proof-adapter"), consent=True)
    proofs = []
    for name, args in CASES:
        requests = []
        def respond(request):
            body = json.loads(request.content)
            requests.append(body)  # No headers, keys or private prompts are retained.
            if len(requests) == 1:
                message = {"role": "assistant", "content": None, "tool_calls": [{"id": f"proof-{name}", "type": "function",
                           "function": {"name": name, "arguments": json.dumps(args)}}]}
                reason = "tool_calls"
            else:
                assert len(requests) == 2
                message, reason = {"role": "assistant", "content": "  Fictional proof answer\r\n"}, "stop"
            return httpx.Response(200, json={"id": "offline-proof", "created": 1, "object": "chat.completion",
                      "model": "fictional/proof-observed", "system_fingerprint": None,
                      "choices": [{"index": 0, "message": message, "finish_reason": reason}]})
        def no_network(*args, **kwargs):
            raise AssertionError("External network forbidden")
        with patch.object(socket.socket, "connect", no_network), patch.dict(os.environ, {k: "false" for k in
            ("LANGSMITH_TRACING", "LANGCHAIN_TRACING_V2", "LANGCHAIN_TRACING")}):
            result = execute_turn(app, f"Offline fictional Harbor proof for {name}", settings, transport=httpx.MockTransport(respond))
        assert result.status == "completed" and result.model_requests == 2 and result.cleanup_status == "closed"
        event, = result.observations
        assert event.tool_id == name and event.arguments == args
        assert result.answer_sha256 == sha256(result.answer.encode()).hexdigest()
        assert event.result["source_sha256"] == sha256(original).hexdigest()
        assert event.result == json.loads(requests[1]["messages"][-1]["content"])
        for effect in result.effects:
            raw = (app / effect["relative_path"]).read_bytes()
            assert effect["size_bytes"] == len(raw) and effect["content_sha256"] == sha256(raw).hexdigest()
        proof = {"evidence_class": "real SDK / mocked HTTP / genuine LangChain callbacks / local file", "tool": name,
                 "result": result.model_dump(mode="json"), "request_bodies_without_headers": requests,
                 "tool_value_bytes": len(canonical(event.result)), "input_unchanged": (app / SOURCE).read_bytes() == original}
        settings.guard(proof)
        (HERE / f"proof-{name}.json").write_text(json.dumps(proof, indent=2) + "\n", encoding="utf-8")
        proofs.append({"tool": name, "outcome": event.result["outcome"], "model_requests": 2, "event_count": 1})
    report = {"python_executable": sys.executable, "python_version": platform.python_version(),
              "packages": {d.metadata["Name"]: d.version for d in importlib.metadata.distributions()}}
    (HERE / "dependencies.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (HERE / "offline-proof-summary.json").write_text(json.dumps(proofs, indent=2) + "\n", encoding="utf-8")
    print("Retained five real-SDK/mocked-HTTP proofs; ten MOCK requests; zero live calls; exact input/answer/report hashes verified.")


if __name__ == "__main__":
    main()
