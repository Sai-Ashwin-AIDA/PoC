"""Read-only saved-run layout diagnosis. Temporary browser CSS probe only; no app edits."""
import asyncio
import hashlib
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

ROOT=Path(r"C:\Users\SaiAshwinPadmanaba\PoC")
BASE="http://127.0.0.1:5173"
RUN="9413812d-7f90-441c-bf4e-336daf8e22c7"
OUT=Path(__file__).with_name("universal-layout-diagnosis-"+uuid4().hex+".json")


async def check(url):
    options={"max_size":4*1024*1024,"open_timeout":5}
    if "proxy" in inspect.signature(websockets.connect).parameters:
        options["proxy"]=None
    async with websockets.connect(url,**options) as ws:
        sequence=0
        pending={}
        mutations=[]
        async def call(method,params=None,wait=True):
            nonlocal sequence
            sequence+=1
            number=sequence
            future=asyncio.get_running_loop().create_future()
            if wait: pending[number]=future
            await ws.send(json.dumps(dict(id=number,method=method,params=params or {})))
            return await asyncio.wait_for(future,15) if wait else None
        async def read():
            async for raw in ws:
                value=json.loads(raw)
                if value.get("id") in pending:
                    f=pending.pop(value["id"])
                    if not f.done(): f.set_result(value)
                if value.get("method")=="Fetch.requestPaused":
                    event=value["params"]
                    r=event["request"]
                    if r["method"] not in {"GET","HEAD"}:
                        mutations.append({"method":r["method"],"path":urlsplit(r["url"]).path})
                        await call("Fetch.failRequest",{"requestId":event["requestId"],"errorReason":"BlockedByClient"},False)
                    else:
                        await call("Fetch.continueRequest",{"requestId":event["requestId"]},False)
        reader=asyncio.create_task(read())
        async def evaluate(expression):
            answer=await call("Runtime.evaluate",{"expression":expression,"returnByValue":True,"awaitPromise":True})
            assert "error" not in answer and "exceptionDetails" not in answer["result"]
            return answer["result"]["result"].get("value")
        async def until(expression):
            end=time.monotonic()+25
            while time.monotonic()<end:
                if await evaluate(expression): return
                await asyncio.sleep(.15)
            raise RuntimeError("Page condition not reached")
        metrics="""(() => {
          const describe=e=>{const s=getComputedStyle(e),r=e.getBoundingClientRect();return {
            tag:e.tagName,className:e.className,width:Math.round(r.width),clientWidth:e.clientWidth,scrollWidth:e.scrollWidth,
            minWidth:s.minWidth,display:s.display,gridColumns:s.gridTemplateColumns,whiteSpace:s.whiteSpace,overflowX:s.overflowX,
            overflowWrap:s.overflowWrap,maxWidth:s.maxWidth}};
          return {viewport:innerWidth,documentClient:document.documentElement.clientWidth,
            documentScroll:document.documentElement.scrollWidth,
            containers:Array.from(document.querySelectorAll('.app-shell,.workspace,.module-page,.deepteam-assessment,.assessment-run-panel')).map(describe),
            pre:Array.from(document.querySelectorAll('.assessment-run-panel pre')).map(e=>({...describe(e),
              chars:e.textContent.length,longestLine:Math.max(...e.textContent.split('\\n').map(x=>x.length)),
              heading:e.previousElementSibling?.tagName==='H3' ? e.previousElementSibling.textContent : e.parentElement.querySelector('summary')?.textContent,
              ancestors:[e.parentElement,e.parentElement.parentElement,e.parentElement.parentElement.parentElement].map(describe)}))};
        })()"""
        try:
            for method in ("Page.enable","Network.enable"): await call(method)
            await call("Fetch.enable",{"patterns":[{"urlPattern":"*","requestStage":"Request"}]})
            await call("Emulation.setDeviceMetricsOverride",{"width":1886,"height":1000,"deviceScaleFactor":1,"mobile":False})
            await call("Page.navigate",{"url":BASE+"/assessments?workflow=socmate"})
            await until("!!document.querySelector('input[type=password]')")
            await evaluate("document.querySelector('input[type=text]').focus();true")
            await call("Input.insertText",{"text":"layout-diagnostic"})
            await evaluate("document.querySelector('input[type=password]').focus();true")
            await call("Input.insertText",{"text":"fictional-preview"})
            await evaluate("document.querySelector('button[type=submit]').click();true")
            await until("!!document.querySelector('.deepteam-assessment [role=combobox]')")
            normal=await evaluate(metrics)
            await call("Page.navigate",{"url":BASE+"/assessments?workflow=socmate&universal="+RUN})
            await until("Array.from(document.querySelectorAll('h2')).some(x=>x.textContent==='FAILED: ERROR')")
            restored=await evaluate(metrics)
            # Temporary presentation probe in this owned browser only. Original
            # DOM text, artifacts, application source and deployed assets unchanged.
            await evaluate("""const probe=document.createElement('style');probe.id='temporary-layout-probe';
              probe.textContent='.assessment-run-panel pre {white-space:pre-wrap;overflow-wrap:anywhere;max-width:100%;overflow-x:auto;}';
              document.head.append(probe);true""")
            wrapped=await evaluate(metrics)
            await evaluate("document.getElementById('temporary-layout-probe').remove();true")
            result={"normal":normal,"saved_run_unmodified":restored,"temporary_pre_wrapping_only":wrapped,
                "application_files_changed":False,"saved_evidence_changed":False,"start_clicked":False,
                "attempted_browser_mutations":mutations}
            assert not mutations
            OUT.write_text(json.dumps(result,indent=2),encoding="utf-8")
            print(json.dumps(result,indent=2),flush=True)
            print("Diagnostic:",OUT,flush=True)
        finally:
            try: await call("Browser.close")
            except (websockets.exceptions.ConnectionClosed,asyncio.TimeoutError): pass
            reader.cancel()


if __name__=="__main__":
    receipt=json.loads((ROOT/"verification/local-agents/click-launch-20261202/static-process.json").read_bytes())
    assert jobs.process_identity(receipt["pid"])==receipt["creation_identity"]
    with httpx.Client(trust_env=False,follow_redirects=False,timeout=5) as client:
        response=client.get(BASE+"/")
        assert response.status_code==200 and hashlib.sha256(response.content).hexdigest()==receipt["static_assets"]["index.html"]
    profile=Path(os.environ["LOCALAPPDATA"])/"Temp/opencode"/("layout-browser-"+uuid4().hex)
    profile.mkdir(exist_ok=False)
    p=subprocess.Popen([r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        "--headless=new","--disable-gpu","--no-first-run","--no-default-browser-check","--disable-background-networking",
        "--disable-component-update","--disable-extensions","--disable-default-apps","--no-pings",
        "--remote-debugging-port=0","--remote-debugging-address=127.0.0.1",
        "--proxy-server=http://127.0.0.1:9","--proxy-bypass-list=127.0.0.1;localhost",
        "--user-data-dir="+str(profile),"about:blank"],
        stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,close_fds=True)
    containment=jobs.ProcessContainment(p)
    try:
        end=time.monotonic()+25
        port=None
        while p.poll() is None and time.monotonic()<end:
            try:
                lines=(profile/"DevToolsActivePort").read_text().splitlines()
                if len(lines)>=2 and lines[0].isdigit(): port=int(lines[0]);break
            except OSError: pass
            time.sleep(.1)
        assert port
        with httpx.Client(trust_env=False,follow_redirects=False,timeout=5) as client:
            targets=client.get(f"http://127.0.0.1:{port}/json/list").json()
        url=next(x for x in targets if x["type"]=="page")["webSocketDebuggerUrl"]
        assert urlsplit(url).hostname=="127.0.0.1"
        asyncio.run(check(url))
        p.wait(timeout=10)
    finally:
        assert containment.terminate_and_wait(timeout=10)
