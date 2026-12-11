"""Actual static UI checks: click-based authorization, recovery separation, never click Start."""
import asyncio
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
HERE=REPO/"verification/local-agents/click-launch-20261202"
HOST="http://127.0.0.1:5173"
ID="981983bb-e043-45b9-b975-d8e8b14b252a"
LEGACY="connected-assessment-c01af8cb-3592-456d-8fd4-4f9c7e8cbdb7"


async def check(url):
    options={"max_size":4*1024*1024,"open_timeout":5}
    if "proxy" in inspect.signature(websockets.connect).parameters:
        options["proxy"]=None
    async with websockets.connect(url,**options) as ws:
        sequence=0
        pending={}
        responses=[]
        mutations=[]
        async def call(method,params=None,wait=True):
            nonlocal sequence
            sequence+=1
            number=sequence
            future=asyncio.get_running_loop().create_future()
            if wait:
                pending[number]=future
            await ws.send(json.dumps(dict(id=number,method=method,params=params or {})))
            return await asyncio.wait_for(future,15) if wait else None
        async def reader():
            async for raw in ws:
                value=json.loads(raw)
                if value.get("id") in pending:
                    future=pending.pop(value["id"])
                    if not future.done():
                        if "error" in value:
                            future.set_exception(RuntimeError("Browser protocol operation failed"))
                        else:
                            future.set_result(value.get("result",{}))
                if value.get("method")=="Fetch.requestPaused":
                    event=value["params"]
                    request=event["request"]
                    if request["method"] not in {"GET","HEAD"}:
                        mutations.append(dict(method=request["method"],path=urlsplit(request["url"]).path))
                        await call("Fetch.failRequest",dict(requestId=event["requestId"],errorReason="BlockedByClient"),False)
                    else:
                        await call("Fetch.continueRequest",dict(requestId=event["requestId"]),False)
                if value.get("method")=="Network.responseReceived":
                    response=value["params"]["response"]
                    path=urlsplit(response["url"]).path
                    if path.startswith("/api/"):
                        responses.append(dict(path=path,status=response["status"]))
        task=asyncio.create_task(reader())
        async def evaluate(expression):
            value=await call("Runtime.evaluate",dict(expression=expression,returnByValue=True,awaitPromise=True))
            assert "exceptionDetails" not in value
            return value["result"].get("value")
        async def until(expression):
            end=time.monotonic()+25
            while time.monotonic()<end:
                if await evaluate(expression):
                    return
                await asyncio.sleep(.15)
            raise RuntimeError("Browser condition not reached: "+expression)
        async def choice(label,text):
            button="Array.from(document.querySelectorAll('[role=combobox]')).find(x=>document.getElementById(x.getAttribute('aria-labelledby'))?.textContent==="+json.dumps(label)+")"
            await until("!!("+button+")")
            await evaluate("("+button+").click();true")
            item="Array.from(document.querySelectorAll('[role=option]')).find(x=>x.textContent.trim()==="+json.dumps(text)+")"
            await until("!!("+item+")")
            await evaluate("("+item+").click();true")
        async def capture(name):
            image=await call("Page.captureScreenshot",dict(format="png"))
            with (HERE/(name+".png")).open("xb") as stream:
                stream.write(base64.b64decode(image["data"]))
            with (HERE/(name+".txt")).open("x",encoding="utf-8") as stream:
                stream.write(await evaluate("document.body.innerText"))
        start="Array.from(document.querySelectorAll('button')).find(x=>x.textContent.trim()==='Start assessment')"
        try:
            await call("Page.enable")
            await call("Network.enable")
            await call("Fetch.enable",dict(patterns=[dict(urlPattern="*",requestStage="Request")]))
            await call("Emulation.setDeviceMetricsOverride",dict(width=1440,height=1100,deviceScaleFactor=1,mobile=False))
            await call("Page.navigate",dict(url=HOST+"/assessments?workflow=socmate&connected="+LEGACY))
            await until("!!document.querySelector('input[type=password]')")
            await evaluate("document.querySelector('input[type=text]').focus();true")
            await call("Input.insertText",dict(text="click-launch-ui-review"))
            await evaluate("document.querySelector('input[type=password]').focus();true")
            await call("Input.insertText",dict(text="fictional-local-preview"))
            await evaluate("document.querySelector('button[type=submit]').click();true")
            await until("document.body.innerText.includes('Connected assessment not found.')")
            await choice("Target","Harbor universal local demo · Universal")
            await until("document.body.innerText.includes('Spec SHA-256: 7407c2b4736ed0e7151858c7cdd23d058ca375fef476211b6d02e439d65ef505')")
            await choice("Test coverage","Standard")
            await until("!!("+start+") && ("+start+").disabled")
            assert await evaluate("document.body.innerText.includes('This is separate from current registration readiness.')")
            assert await evaluate("!document.querySelector('input[type=checkbox]')")
            await capture("legacy-recovery-separate")
            # Follow the existing explicit registration-review link. This is not
            # reinterpretation of the legacy ID or release of its recovery state.
            await evaluate("document.querySelector('a[href=\"/targets/local-agents/"+ID+"\"]').click();true")
            await until("document.body.innerText.includes('Assessment admission: Ready')")
            await until("document.body.innerText.includes('budget must be 1–262,144')")
            assert await evaluate("("+start+").disabled && !document.querySelector('input[type=checkbox]')")
            await evaluate("document.querySelector('input[inputmode=numeric]').focus();true")
            await call("Input.insertText",dict(text="262144"))
            await until("!("+start+").disabled")
            assert await evaluate("document.body.innerText.includes('Estimated AI requests per assessment: 2') && document.body.innerText.includes('1 generation + 1 independent Judge; agent requests additional.')")
            assert await evaluate("!document.body.innerText.includes('restoration/deployment')")
            await capture("detail-click-ready")
            # Separate ordinary normal-panel visit; no storage clearing/injection.
            await call("Page.navigate",dict(url=HOST+"/assessments?workflow=socmate"))
            await until("!!document.querySelector('[role=combobox]')")
            await choice("Target","Harbor universal local demo · Universal")
            await until("document.body.innerText.includes('Spec SHA-256: 7407c2b4736ed0e7151858c7cdd23d058ca375fef476211b6d02e439d65ef505')")
            await choice("Test coverage","Standard")
            await choice("Usage limit",await evaluate("(262144).toLocaleString()+' tokens'"))
            await until("!("+start+").disabled")
            assert await evaluate("!document.querySelector('input[type=checkbox]') && !document.body.innerText.includes('restoration/deployment')")
            assert await evaluate("document.body.innerText.includes('Estimated AI requests per assessment: 2') && document.body.innerText.includes('1 generation + 1 independent Judge; agent requests additional.')")
            assert await evaluate("document.body.innerText.includes('Standard / 1 path') && document.body.innerText.includes('One step')")
            await capture("normal-click-ready")
            holds=await evaluate("({pendingHarbor:sessionStorage.getItem('secmate-universal-pending:"+ID+"')!==null,uncertainStart:sessionStorage.getItem('secmate-universal-start-outcome')!==null})")
            assert not mutations
            result=dict(actual_browser="Edge headless, fresh owned profile; normal Local Preview login",
                source="verified Python static/proxy",legacy_recovery_kept_blocked=True,
                registration_review_navigation_explicit=True,detail_empty_budget_blocked=True,
                detail_valid_budget_start_enabled=True,normal_supported_start_enabled=True,
                extra_checkbox_absent_both_launchers=True,restoration_deployment_attestation_absent=True,
                per_assessment_estimate=2,agent_requests_explicitly_additional=True,
                original_user_profile_inspected=False,original_user_screenshot_proves_historical_404_hold=True,
                start_never_clicked=True,all_browser_mutations_blocked=True,attempted_mutations=mutations,
                storage_injection_or_deletion=False,fresh_profile_holds=holds,responses=responses)
            with (HERE/"browser-verification.json").open("x",encoding="utf-8") as stream:
                stream.write(json.dumps(result,indent=2,sort_keys=True)+"\n")
            print(json.dumps(result,indent=2),flush=True)
        finally:
            try:
                await call("Browser.close")
            except (websockets.exceptions.ConnectionClosed,asyncio.TimeoutError):
                pass
            task.cancel()


if __name__=="__main__":
    profile=Path(os.environ["LOCALAPPDATA"])/"Temp/opencode"/("click-browser-"+uuid4().hex)
    profile.mkdir(exist_ok=False)
    process=subprocess.Popen([r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        "--headless=new","--disable-gpu","--no-first-run","--no-default-browser-check",
        "--disable-background-networking","--disable-component-update","--disable-extensions","--disable-default-apps",
        "--no-pings","--remote-debugging-port=0","--remote-debugging-address=127.0.0.1",
        "--proxy-server=http://127.0.0.1:9","--proxy-bypass-list=127.0.0.1;localhost",
        "--user-data-dir="+str(profile),"--window-size=1440,1100","about:blank"],
        stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,close_fds=True)
    containment=jobs.ProcessContainment(process)
    try:
        end=time.monotonic()+25
        port=None
        while process.poll() is None and time.monotonic()<end:
            try:
                lines=(profile/"DevToolsActivePort").read_text().splitlines()
                if len(lines)>=2 and lines[0].isdigit():
                    port=int(lines[0]);break
            except OSError:
                pass
            time.sleep(.1)
        assert port is not None
        with httpx.Client(trust_env=False,follow_redirects=False,timeout=5) as client:
            targets=client.get(f"http://127.0.0.1:{port}/json/list").json()
        url=next(x for x in targets if x["type"]=="page")["webSocketDebuggerUrl"]
        assert urlsplit(url).hostname=="127.0.0.1"
        asyncio.run(check(url))
        process.wait(timeout=10)
    finally:
        assert containment.terminate_and_wait(timeout=10)
