"""Operator-owned Harbor dev service; never starts assessments or acknowledges startup."""
import argparse
import json
from pathlib import Path
import sys
import threading
import time

import live_http_manifests_20261202 as manifests

ROOT = Path(__file__).resolve().parents[2]
SESSION = ROOT / "verification/local-agents/harbor-demo-20261130/session-02"
REGISTRATION = "981983bb-e043-45b9-b975-d8e8b14b252a"


def refresh_demo_connection(token):
    """Bounded startup handshake only: no registration changes, run or model call."""
    import httpx
    endpoint = "http://127.0.0.1:8000/api/v1/local-agent-registrations/" + REGISTRATION
    deadline = time.monotonic() + 30
    with httpx.Client(trust_env=False, follow_redirects=False, timeout=1) as client:
        while time.monotonic() < deadline:
            try:
                metadata = client.get("http://127.0.0.1:7310/local-agent/v1/metadata",
                    headers={"Authorization": "Bearer " + token}).json()
                saved_response = client.get(endpoint)
                if saved_response.status_code == 200 and metadata.get("admission", {}).get("execution_ready"):
                    saved = saved_response.json()
                    if (saved.get("id") != REGISTRATION or saved.get("endpoint_url") != "http://127.0.0.1:7310"
                        or saved.get("protocol") != "secmate-local-agent-http-v1"):
                        print("Demo connection setup differs from the saved target; no automatic changes made.", flush=True)
                        return
                    break
            except (httpx.HTTPError, ValueError):
                pass
            time.sleep(.25)
        else:
            print("Demo services did not become ready. Check the service terminal; no assessment was started.", flush=True)
            return
        # Exactly one metadata-check POST. A lost response is not retried.
        try:
            checked = client.post(endpoint + "/connection-check",
                headers={"X-SecMate-Local-Run": "confirmed", "Origin": "http://localhost:5173"}, timeout=7)
            current = client.get(endpoint).json() if checked.status_code == 200 else {}
            message = ("Local demo target connected. Open Assessments and click Start."
                       if current.get("assessment_ready") else
                       "Demo connection needs attention; inspect the target status in the UI.")
            print(message, flush=True)
        except (httpx.HTTPError, ValueError):
            print("Demo connection check did not confirm readiness. No assessment or retry was started.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    # Verify the existing approved producer, not an obsolete full API/UI pin.
    # No rebuilding, installing, replacing services or automatic acknowledgment.
    manifests.history()
    manifests.base.require(
        Path(sys.executable).resolve() == (ROOT / "local-document-agent/.venv/Scripts/python.exe").resolve(),
        "Use Harbor's independent reviewed interpreter.")
    manifests.base.installed_payload(
        ROOT / "local-document-agent/.venv/Lib/site-packages", manifests.APPROVED)
    from secmate_local_agent_adapter.contracts import digest, parse_json
    from local_document_agent.http_cli import main as harbor
    from local_document_agent.http_config import load_adapter_settings
    preparation = json.loads((SESSION / "preparation.json").read_bytes())
    for kind in ("manifest", "spec"):
        manifests.base.require(
            digest(parse_json((SESSION / (kind + ".json")).read_bytes(), 32768)) == preparation[kind + "_sha256"],
            "Reviewed Harbor declaration changed.")
    settings = load_adapter_settings(ROOT / "local-document-agent")
    settings.roots()
    manifests.base.require(
        settings.configuration.input_dir == ROOT / "local-document-agent/data/input/mock-workspace"
        and settings.configuration.output_dir == ROOT / "local-document-agent/data/output",
        "Harbor roots differ from the approved local setup.")
    if args.verify_only:
        print("Reviewed Harbor producer, installation, declarations and roots verified. No service started.")
        return 0
    print("Starting Harbor on 127.0.0.1:7310 with the operator-authorized LOCAL DEMO startup policy.", flush=True)
    print("Keep npm run dev running; it owns API, UI and Harbor together.", flush=True)
    print("No manual startup acknowledgment. Existing effects are retained; unresolved prior work still blocks startup.", flush=True)
    threading.Thread(target=refresh_demo_connection, args=(settings.token.get_secret_value(),),
                     name="local-demo-connection", daemon=True).start()
    return harbor(["--app-root", str(ROOT / "local-document-agent"), "--port", "7310",
        "--binding-manifest", str(SESSION / "manifest.json"), "--owner-state-dir", preparation["owner_state_dir"],
        "--local-demo"])


if __name__ == "__main__":
    raise SystemExit(main())
