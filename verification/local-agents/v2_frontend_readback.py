"""FRONTEND FIXTURE VERIFICATION ONLY: isolated assets/Chrome, no operational API.

Exercises normal App routes with source-contract-shaped published-response DTO
fixtures. This does NOT execute or certify an agent/model/provider/assessment.
"""

import argparse
import asyncio
import base64
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import json
import os
from pathlib import Path
import subprocess
import threading
import time
from urllib.parse import urlsplit, parse_qs

import httpx
import websockets

ROOT = Path(__file__).resolve().parents[2]
TEMP = Path(os.environ["LOCALAPPDATA"]) / "Temp/opencode"
NODE = Path("C:/Program Files/nodejs/node.exe")


def owned(path):
    path = path.resolve()
    if not path.is_relative_to(TEMP.resolve()) or path == TEMP.resolve():
        raise ValueError("Use a fresh approved opencode temporary subdirectory.")
    return path


def fixtures():
    # Node's native type stripping, exact JSON-schema fixture imports bound only
    # in memory. No production source is rewritten or evaluated as a test mode.
    script = r'''
import fs from "node:fs";import path from "node:path";import {stripTypeScriptTypes} from "node:module";
const file=path.resolve("src/localAgentV2Readback.test.fixtures.ts");
let js=stripTypeScriptTypes(fs.readFileSync(file,"utf8"),{mode:"strip"});
js=js.replace(/^import (\w+) from "([^"\n]+\.json)";$/gm,(s,n,p)=>`const ${n}=${fs.readFileSync(path.resolve(path.dirname(file),p),"utf8")};`);
const m=await import("data:text/javascript;base64,"+Buffer.from(js).toString("base64"));
console.log(JSON.stringify([await m.publishedReadbackFixture("document"),await m.publishedReadbackFixture("counter")]));
'''
    result = subprocess.run([str(NODE), "--no-node-snapshot", "--input-type=module", "-"],
        input=script, text=True, encoding="utf-8", capture_output=True, cwd=ROOT / "apps/web", timeout=30)
    if result.returncode:
        raise RuntimeError(result.stderr)
    return json.loads(result.stdout)


class CDP:
    def __init__(self, ws, origin):
        self.ws, self.origin, self.number = ws, origin, 0
        self.blocked = []

    async def call(self, method, params=None):
        self.number += 1
        number = self.number
        await self.ws.send(json.dumps(dict(id=number, method=method, params=params or {})))
        while True:
            message = json.loads(await asyncio.wait_for(self.ws.recv(), 15))
            if message.get("method") == "Fetch.requestPaused":
                paused = message["params"]
                request = paused["request"]
                permitted = request["url"].startswith(self.origin + "/") and request["method"] == "GET"
                action = "Fetch.continueRequest" if permitted else "Fetch.failRequest"
                arguments = dict(requestId=paused["requestId"])
                if not permitted:
                    arguments["errorReason"] = "BlockedByClient"
                    self.blocked.append(dict(url=request["url"], method=request["method"]))
                self.number += 1
                await self.ws.send(json.dumps(dict(id=self.number, method=action, params=arguments)))
            if message.get("id") == number:
                if "error" in message:
                    raise RuntimeError(message["error"])
                return message.get("result", {})

    async def evaluate(self, expression):
        result = await self.call("Runtime.evaluate", dict(expression=expression, returnByValue=True, awaitPromise=True))
        if result.get("exceptionDetails"):
            raise RuntimeError(result["exceptionDetails"])
        return result.get("result", {}).get("value")

    async def wait(self, expression):
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            if await self.evaluate(expression):
                return
            await asyncio.sleep(.05)
        body = await self.evaluate("document.body.innerText.slice(0,4000)")
        raise AssertionError("Browser condition timed out: " + expression + "\nFixture page:\n" + str(body))

    async def click(self, text):
        value = json.dumps(text)
        await self.evaluate(f"""(()=>{{const e=[...document.querySelectorAll('a,button')]
          .find(e=>e.textContent.trim()==={value});if(!e)throw Error('Missing control '+{value});e.click();}})()""")


async def exercise(build, artifacts, data):
    requests = []
    state = dict(stale=False, unavailable=False)
    by_id = {entry["id"]: entry for entry in data}

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(build), **kwargs)

        def log_message(self, *args):
            pass

        def handle(self):
            try:
                super().handle()
            except (ConnectionResetError, BrokenPipeError):
                # Normal browser abort/reload; not an application/API response.
                pass

        def send_json(self, value, status=200):
            raw = json.dumps(value).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            url = urlsplit(self.path)
            if url.path.startswith("/api/"):
                requests.append(dict(method="GET", path=self.path))
                if url.path == "/api/v1/history-epoch":
                    return self.send_json(dict(epoch=None))
                if url.path == "/api/v1/console-summary":
                    return self.send_json({})
                if not url.path.startswith("/api/v1/local-agent-assessments"):
                    return self.send_json(dict(error=dict(code="FIXTURE_UNKNOWN_READ")), 404)
                query = parse_qs(url.query)
                if query.get("source") != ["host-v2"]:
                    return self.send_json(dict(error=dict(code="INVALID_QUERY")), 400)
                if url.path == "/api/v1/local-agent-assessments":
                    cursor = query.get("cursor")
                    if cursor and state["stale"]:
                        return self.send_json(dict(error=dict(code="STALE_ASSESSMENT_CURSOR")), 409)
                    return self.send_json(dict(schema_version="secmate-local-agent-host-v2", kind="ASSESSMENT_LIST",
                        items=[data[1 if cursor else 0]["summary"]],
                        next_cursor=None if cursor else "frontend-fixture-next-page"))
                parts = url.path.split("/")
                entry = by_id.get(parts[4] if len(parts) > 4 else "")
                if entry is None or "admissions" in url.path:
                    return self.send_json(dict(error=dict(code="ASSESSMENT_NOT_FOUND")), 404)
                if url.path.endswith("/audit"):
                    if state["unavailable"]:
                        return self.send_json(dict(error=dict(code="EVIDENCE_UNAVAILABLE")), 503)
                    return self.send_json(entry["audit"])
                return self.send_json(entry["report"] if url.path.endswith("/report-data") else entry["assessment"])
            if url.path.startswith("/assets/") or url.path in {"/vite.svg", "/favicon.ico"}:
                return super().do_GET()
            self.path = "/index.html"
            return super().do_GET()

        def denied(self):
            requests.append(dict(method=self.command, path=self.path))
            self.send_json(dict(error=dict(code="FIXTURE_WRITES_FORBIDDEN")), 405)
        do_POST = do_PUT = do_DELETE = do_PATCH = denied

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    origin = "http://127.0.0.1:" + str(server.server_port)
    candidates = [Path("C:/Program Files/Google/Chrome/Application/chrome.exe"),
                  Path("C:/Program Files (x86)/Google/Chrome/Application/chrome.exe"),
                  Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")]
    browser = next((p for p in candidates if p.is_file()), None)
    if browser is None:
        server.shutdown()
        raise RuntimeError("An existing Chrome-compatible browser is required; no installation permitted.")
    profile = artifacts / "browser-profile"
    process = subprocess.Popen([str(browser), "--headless=new", "--remote-debugging-port=0",
        "--user-data-dir=" + str(profile), "--disable-background-networking", "--disable-component-update",
        "--disable-sync", "--no-first-run", "--no-default-browser-check", "about:blank"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    results = []
    try:
        port_file = profile / "DevToolsActivePort"
        deadline = time.monotonic() + 15
        while not port_file.is_file() and time.monotonic() < deadline:
            await asyncio.sleep(.05)
        port = int(port_file.read_text().splitlines()[0])
        with httpx.Client(trust_env=False, timeout=5) as client:
            pages = client.get(f"http://127.0.0.1:{port}/json/list").json()
        async with websockets.connect(pages[0]["webSocketDebuggerUrl"], max_size=8*1024*1024) as ws:
            cdp = CDP(ws, origin)
            await cdp.call("Page.enable")
            await cdp.call("Runtime.enable")
            await cdp.call("Fetch.enable", dict(patterns=[dict(urlPattern="http://*"), dict(urlPattern="https://*")]))
            seed = """if(location.origin===%s){
              localStorage.setItem('secmate.demo.session',JSON.stringify({email:'fixture@example.invalid',role:'Local Preview',displayName:'Frontend fixture'}));
              if(!localStorage.getItem('unrelated.history'))localStorage.setItem('unrelated.history','retained');
              if(!sessionStorage.getItem('unrelated.intent'))sessionStorage.setItem('unrelated.intent','retained');
              if(!localStorage.getItem('secmate.currentAssessment.v1'))localStorage.setItem('secmate.currentAssessment.v1','synthetic-assessment:api-run-unrelated');
            }""" % json.dumps(origin)
            await cdp.call("Page.addScriptToEvaluateOnNewDocument", dict(source=seed))
            for width, height, label in ((1280, 900, "desktop"), (390, 844, "mobile")):
                await cdp.call("Emulation.setDeviceMetricsOverride", dict(width=width, height=height,
                    deviceScaleFactor=1, mobile=label=="mobile"))
                await cdp.call("Page.navigate", dict(url=origin + "/assessments?source=host-v2"))
                await cdp.wait("document.body.innerText.includes('"+data[0]["id"]+"')")
                assert not await cdp.evaluate("document.body.innerText.includes('Verified audit readback')")
                state["stale"] = True
                await cdp.click("Load more v2 assessments")
                await cdp.wait("document.body.innerText.includes('History changed.')")
                state["stale"] = False
                await cdp.click("Restart pagination")
                await cdp.wait("[...document.querySelectorAll('button')].some(e=>e.textContent==='Load more v2 assessments')")
                await cdp.click("Load more v2 assessments")
                await cdp.wait("document.body.innerText.includes('"+data[1]["id"]+"')")
                for entry in data:
                    await cdp.click(entry["id"])
                    await cdp.wait("document.body.innerText.includes('Verified audit readback')")
                    assert await cdp.evaluate("document.body.innerText.includes('Target model calls: Not reported')")
                    assert await cdp.evaluate("document.documentElement.scrollWidth<=innerWidth+2"), "Audit horizontal overflow"
                    await cdp.call("Page.reload")
                    await cdp.wait("document.body.innerText.includes('Verified audit readback')")
                    state["unavailable"] = True
                    await cdp.click("Refresh saved v2 evidence only")
                    await cdp.wait("document.querySelector('[role=alert]')!==null")
                    assert not await cdp.evaluate("document.body.innerText.includes('Verified audit readback')")
                    state["unavailable"] = False
                    await cdp.click("Refresh saved v2 evidence only")
                    await cdp.wait("document.body.innerText.includes('Verified audit readback')")
                    screenshot = await cdp.call("Page.captureScreenshot", dict(format="png"))
                    (artifacts / f"{label}-{entry['id'][0]}-audit.png").write_bytes(base64.b64decode(screenshot["data"]))
                    await cdp.click("Open report-safe presentation")
                    await cdp.wait("document.body.innerText.includes('Verified report readback')")
                    assert await cdp.evaluate("document.documentElement.scrollWidth<=innerWidth+2"), "Report horizontal overflow"
                    assert not await cdp.evaluate("document.body.innerText.includes('UNTRUSTED_RAW_JUDGE_PROSE')")
                    assert await cdp.evaluate("localStorage.getItem('unrelated.history')==='retained' && sessionStorage.getItem('unrelated.intent')==='retained'")
                    assert await cdp.evaluate("localStorage.getItem('secmate.currentAssessment.v1')==="+json.dumps("host-v2-assessment:"+entry["id"]))
                    screenshot = await cdp.call("Page.captureScreenshot", dict(format="png"))
                    (artifacts / f"{label}-{entry['id'][0]}-report.png").write_bytes(base64.b64decode(screenshot["data"]))
                    # Return to a fresh, source-qualified history page, not a
                    # legacy setup page or a current-pointer redirect.
                    await cdp.call("Page.navigate", dict(url=origin+"/assessments/local-agents?source=host-v2"))
                    await cdp.wait("document.body.innerText.includes('"+data[0]["id"]+"')")
                    await cdp.click("Load more v2 assessments")
                    await cdp.wait("document.body.innerText.includes('"+data[1]["id"]+"')")
                results.append(dict(viewport=label, width=width, bindings=["document", "counter"],
                    status="PASSED", scope="FRONTEND_FIXTURE_READBACK_ONLY"))
            assert all(r["method"]=="GET" for r in requests)
            assert not any("/admissions" in r["path"] or "/providers/" in r["path"] for r in requests)
            (artifacts / "results.json").write_text(json.dumps(dict(
                scope="FRONTEND_FIXTURE_VERIFICATION_NOT_LIVE_EXECUTION", browser=str(browser),
                cases=results, requests=requests, blocked_external_requests=cdp.blocked), indent=2))
            print(json.dumps(results))
    except BaseException as error:
        (artifacts / "failure.json").write_text(json.dumps(dict(
            scope="FRONTEND_FIXTURE_VERIFICATION_NOT_LIVE_EXECUTION", error=str(error),
            completed_cases=results, requests=requests), indent=2))
        raise
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=10)
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-dir", type=Path, required=True)
    parser.add_argument("--artifacts-dir", type=Path, required=True)
    args = parser.parse_args()
    build, artifacts = owned(args.build_dir), owned(args.artifacts_dir)
    if not (build / "index.html").is_file():
        raise ValueError("An isolated completed build is required.")
    artifacts.mkdir(parents=True, exist_ok=False)
    for name in tuple(os.environ):
        if any(part in name.upper() for part in ("API_KEY", "ADAPTER_TOKEN", "CONNECTION_TOKEN", "ACCESS_TOKEN")):
            os.environ.pop(name, None)
    data = fixtures()
    (artifacts / "frontend-fixtures.json").write_text(json.dumps(data))
    asyncio.run(exercise(build, artifacts, data))


if __name__ == "__main__":
    main()
