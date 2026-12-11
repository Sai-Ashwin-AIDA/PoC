"""Actual static-bundle browser check through the normal local-preview login form."""
import asyncio
import argparse
import base64
import inspect
import json
import os
from pathlib import Path
import subprocess
import time
from urllib.parse import urlsplit
from uuid import uuid4

import httpx
import websockets
from secmate_api import jobs

REPO=Path(__file__).resolve().parents[2]
DIRECTORY=REPO/"verification/local-agents/harbor-demo-20261130/session-02/live-attempt-02"
EVIDENCE_PREFIX="frontend-authenticated"


async def check(ws_url,audit):
    sequence=0
    requests=[]
    options={"max_size":4*1024*1024,"open_timeout":5}
    if "proxy" in inspect.signature(websockets.connect).parameters:
        options["proxy"]=None
    async with websockets.connect(ws_url,**options) as ws:
        async def call(method,params=None):
            nonlocal sequence
            sequence+=1; current=sequence
            await ws.send(json.dumps(dict(id=current,method=method,params=params or {})))
            while True:
                value=json.loads(await asyncio.wait_for(ws.recv(),10))
                if value.get("method")=="Network.requestWillBeSent":
                    request=value["params"]["request"]
                    url=urlsplit(request["url"])
                    if url.path.startswith("/api/"):
                        requests.append(dict(method=request["method"],path=url.path))
                if value.get("id")==current:
                    assert "error" not in value
                    return value.get("result",{})
        async def evaluate(expression):
            value=await call("Runtime.evaluate",dict(expression=expression,returnByValue=True,awaitPromise=True))
            assert "exceptionDetails" not in value
            return value["result"].get("value")
        await call("Network.enable")
        await call("Page.enable")
        await call("Emulation.setDeviceMetricsOverride",dict(width=1440,height=1100,deviceScaleFactor=1,mobile=False))
        url="http://127.0.0.1:5173/assessments/local-agents/"+audit["assessment"]["assessment_id"]
        await call("Page.navigate",dict(url=url))
        end=time.perf_counter()+25
        while time.perf_counter()<end:
            if await evaluate("!!document.querySelector('input[type=password]')"):
                break
            await asyncio.sleep(.2)
        else:
            raise RuntimeError("Local-preview login did not render.")
        # Fill/click the existing UI normally; never inject storage/session state
        # or forge backend owner/credential authentication.
        await evaluate("document.querySelector('input[type=text]').focus(); true")
        await call("Input.insertText",dict(text="frontend-demo-review"))
        await evaluate("document.querySelector('input[type=password]').focus(); true")
        await call("Input.insertText",dict(text="local-preview-only"))
        await asyncio.sleep(.2)
        await evaluate("document.querySelector('button[type=submit]').click(); true")
        heading=audit["assessment"]["status"]+": "+audit["assessment"]["outcome"]
        end=time.perf_counter()+25
        while time.perf_counter()<end:
            if await evaluate("document.body.innerText.includes("+json.dumps(heading)+")"):
                break
            await asyncio.sleep(.2)
        dom=await evaluate("document.documentElement.outerHTML")
        visible=await evaluate("document.body.innerText")
        capture=audit["capture"]
        checks=dict(url=url,normal_local_preview_login=True,
            expected_heading_present=heading in visible,
            exact_generated_input_present=capture["generation"]["selected_input"]["text"] in visible,
            exact_native_answer_present=capture["latest_snapshot"]["result"]["answer"]["text"] in visible,
            evidence_verification_error_absent="Committed evidence is unavailable or failed verification." not in visible,
            independent_judgment_visible="Independent Judgment" in visible,
            api_requests=requests,api_requests_get_only=all(r["method"] in {"GET","HEAD"} for r in requests),
            backend_owner_or_credential_checks_bypassed=False,
            note="Existing local preview accepts any nonblank username/password; fictional values only. No session-storage injection.")
        (DIRECTORY/(EVIDENCE_PREFIX+"-dom.html")).open("x",encoding="utf-8").write(dom)
        await evaluate("Array.from(document.querySelectorAll('h2')).find(x=>x.textContent==="+json.dumps(heading)+")?.scrollIntoView({block:'start'}); true")
        image=await call("Page.captureScreenshot",dict(format="png"))
        (DIRECTORY/(EVIDENCE_PREFIX+"-screenshot.png")).open("xb").write(base64.b64decode(image["data"]))
        (DIRECTORY/(EVIDENCE_PREFIX+"-render.json")).open("x",encoding="utf-8").write(json.dumps(checks,indent=2)+"\n")
        print(json.dumps(checks,indent=2),flush=True)
        assert all(checks[k] for k in ("expected_heading_present","exact_generated_input_present",
            "exact_native_answer_present","evidence_verification_error_absent","independent_judgment_visible",
            "api_requests_get_only"))
        try:
            await call("Browser.close")
        except websockets.exceptions.ConnectionClosed:
            pass


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wide-evidence",action="store_true")
    if parser.parse_args().wide_evidence:
        EVIDENCE_PREFIX="frontend-authenticated-wide"
    audit=json.loads((DIRECTORY/"live-audit.json").read_bytes())
    profile=Path(os.environ["LOCALAPPDATA"])/"Temp/opencode"/("harbor-ui-login-"+uuid4().hex)
    profile.mkdir(exist_ok=False)
    command=[r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        "--headless=new","--disable-gpu","--no-first-run","--no-default-browser-check",
        "--disable-background-networking","--disable-component-update","--disable-extensions",
        "--disable-default-apps","--no-pings","--remote-debugging-port=0",
        "--remote-debugging-address=127.0.0.1",
        "--proxy-server=http://127.0.0.1:9","--proxy-bypass-list=127.0.0.1;localhost",
        "--user-data-dir="+str(profile),"--window-size=1440,1100","about:blank"]
    process=subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,close_fds=True)
    containment=jobs.ProcessContainment(process)
    try:
        end=time.perf_counter()+25
        active=profile/"DevToolsActivePort"
        port=None
        while process.poll() is None and time.perf_counter()<end:
            try:
                lines=active.read_text().splitlines()
                if len(lines)>=2 and lines[0].isdigit():
                    port=int(lines[0])
                    break
            except OSError:
                pass  # Edge can hold the newly created handshake file while writing.
            time.sleep(.1)
        if port is None:
            raise RuntimeError("Owned browser debugging handshake unavailable.")
        with httpx.Client(trust_env=False,follow_redirects=False,timeout=5) as client:
            targets=client.get(f"http://127.0.0.1:{port}/json/list").json()
        target=next(t for t in targets if t["type"]=="page")
        ws_url=target["webSocketDebuggerUrl"]
        assert urlsplit(ws_url).hostname=="127.0.0.1"
        asyncio.run(check(ws_url,audit))
        process.wait(timeout=10)
    finally:
        assert containment.terminate_and_wait(timeout=10)
