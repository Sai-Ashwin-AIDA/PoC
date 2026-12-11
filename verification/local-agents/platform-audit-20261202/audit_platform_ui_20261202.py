"""Read-only platform browser audit. No live Start, writes, retries, or private-profile access."""
import argparse
import asyncio
import base64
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
DEST=ROOT/"verification/local-agents/platform-audit-20261202"
BASE="http://127.0.0.1:5173"
RUN="9413812d-7f90-441c-bf4e-336daf8e22c7"
REG="981983bb-e043-45b9-b975-d8e8b14b252a"


async def audit(url,width,height,probe=False):
    options={"max_size":4*1024*1024,"open_timeout":5}
    if "proxy" in inspect.signature(websockets.connect).parameters: options["proxy"]=None
    async with websockets.connect(url,**options) as ws:
        seq=0
        pending={}
        inflight=set()
        trace=[]
        blocked=[]
        exceptions=[]
        async def call(method,params=None,wait=True):
            nonlocal seq
            seq+=1;number=seq
            f=asyncio.get_running_loop().create_future()
            if wait: pending[number]=f
            await ws.send(json.dumps(dict(id=number,method=method,params=params or {})))
            return await asyncio.wait_for(f,20) if wait else None
        async def read():
            async for raw in ws:
                value=json.loads(raw)
                if value.get("id") in pending:
                    f=pending.pop(value["id"])
                    if not f.done(): f.set_result(value)
                event=value.get("method")
                p=value.get("params",{})
                if event=="Fetch.requestPaused":
                    r=p["request"]
                    if r["method"] not in {"GET","HEAD"}:
                        blocked.append(dict(method=r["method"],path=urlsplit(r["url"]).path))
                        await call("Fetch.failRequest",dict(requestId=p["requestId"],errorReason="BlockedByClient"),False)
                    else: await call("Fetch.continueRequest",dict(requestId=p["requestId"]),False)
                elif event=="Network.requestWillBeSent":
                    if urlsplit(p["request"]["url"]).path.startswith("/api/"): inflight.add(p["requestId"])
                elif event in ("Network.loadingFinished","Network.loadingFailed"):
                    inflight.discard(p["requestId"])
                elif event=="Network.responseReceived":
                    path=urlsplit(p["response"]["url"]).path
                    if path.startswith("/api/"): trace.append(dict(path=path,status=p["response"]["status"]))
                elif event=="Runtime.exceptionThrown":
                    exceptions.append(dict(kind="uncaught_browser_exception",script=urlsplit(p["exceptionDetails"].get("url","")).path))
        reader=asyncio.create_task(read())
        async def evaluate(expression):
            value=await call("Runtime.evaluate",dict(expression=expression,returnByValue=True,awaitPromise=True))
            assert "error" not in value and "exceptionDetails" not in value["result"]
            return value["result"]["result"].get("value")
        async def until(expression,seconds=20):
            end=time.monotonic()+seconds
            while time.monotonic()<end:
                if await evaluate(expression): return
                await asyncio.sleep(.15)
            raise RuntimeError("Browser UI condition not reached")
        metrics="""(() => {
          const info=e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return {
            tag:e.tagName,cls:typeof e.className==='string'?e.className:'',w:Math.round(r.width),client:e.clientWidth,
            scroll:e.scrollWidth,left:Math.round(r.left),right:Math.round(r.right),display:s.display,
            overflowX:s.overflowX,whiteSpace:s.whiteSpace,minWidth:s.minWidth,grid:s.gridTemplateColumns}};
          const visible=e=>e.getBoundingClientRect().width>0 && getComputedStyle(e).visibility!=='hidden';
          const selectors='.workspace,.module-page,.deepteam-assessment,.deepteam-selector-grid,.deepteam-boundary,.assessment-run-panel,.console-config-group,.connected-setup-status,.campaign-summary,.campaign-summary-groups,.report-preview,.reports-layout,.settings-shell,.target-grid,.live-findings-panel';
          return {path:location.pathname+location.search,viewport:innerWidth,documentClient:document.documentElement.clientWidth,
            documentScroll:document.documentElement.scrollWidth,
            headings:Array.from(document.querySelectorAll('.workspace h1,.workspace h2')).filter(visible).map(x=>x.textContent),
            containers:Array.from(document.querySelectorAll(selectors)).filter(visible).map(info),
            overflows:Array.from(document.querySelectorAll('.workspace *')).filter(e=>visible(e) && e.scrollWidth>e.clientWidth+3 && !['svg','path'].includes(e.tagName.toLowerCase()))
              .slice(0,40).map(info),
            clippedInteractive:Array.from(document.querySelectorAll('.workspace button,.workspace a,.workspace input,.workspace [role=combobox]')).filter(e=>{
              const r=e.getBoundingClientRect();return visible(e) && r.right>innerWidth+2;
            }).slice(0,30).map(e=>({...info(e),label:(e.getAttribute('aria-label')||e.textContent||'').trim().slice(0,90)})),
            pre:Array.from(document.querySelectorAll('pre')).map(e=>({...info(e),chars:e.textContent.length})),
            startButtons:Array.from(document.querySelectorAll('.workspace button')).filter(x=>x.textContent.trim()==='Start assessment').map(x=>({disabled:x.disabled})),
            observedSafeErrors:Array.from(document.querySelectorAll('.inline-error,[role=alert]')).filter(visible).map(x=>x.textContent.slice(0,500))};
        })()"""
        rows=[]
        try:
            for method in ("Page.enable","Network.enable","Runtime.enable"): await call(method)
            await call("Fetch.enable",dict(patterns=[dict(urlPattern="*",requestStage="Request")]))
            await call("Emulation.setDeviceMetricsOverride",dict(width=width,height=height,deviceScaleFactor=1,mobile=False))
            await call("Page.navigate",dict(url=BASE+"/login"))
            await until("!!document.querySelector('input[type=password]')")
            await evaluate("document.querySelector('input[type=text]').focus();true")
            await call("Input.insertText",dict(text="platform-layout-audit"))
            await evaluate("document.querySelector('input[type=password]').focus();true")
            await call("Input.insertText",dict(text="fictional-preview"))
            await evaluate("document.querySelector('button[type=submit]').click();true")
            await until("!!document.querySelector('.workspace')")
            routes=[
                ("dashboard","/dashboard"),("targets","/targets"),
                ("normal-assessments","/assessments?workflow=socmate"),
                ("universal-onboarding","/targets/local-agents/onboard"),
                ("legacy-onboarding","/targets/onboard"),
                ("universal-registration","/targets/local-agents/"+REG),
                ("chatmate","/assessments/chatmate"),
                ("findings","/findings"),("reports","/reports"),("settings","/settings"),
                ("universal-history","/assessments/local-agents"),
                ("universal-result","/assessments/local-agents/"+RUN),
                ("restored-assessment","/assessments?workflow=socmate&universal="+RUN),
            ]
            prefix="routing-" if probe else ""
            if probe:
                routes=[
                    ("remember-universal","/assessments/local-agents/"+RUN),
                    ("explicit-chatmate-after-universal","/assessments/chatmate"),
                    ("default-assessments-after-universal","/assessments"),
                    ("targets-search-universal","/targets"),
                ]
            for label,path in routes:
                beginning=len(trace)
                await call("Page.navigate",dict(url=BASE+path))
                await until("!!document.querySelector('.workspace') && !!document.querySelector('.workspace h1')")
                end=time.monotonic()+12
                # Wait for this page's bounded GETs/rendering, not for any service/job.
                stable=0
                while time.monotonic()<end:
                    if not inflight: stable+=1
                    else: stable=0
                    if stable>=3: break
                    await asyncio.sleep(.2)
                if "result" in label or label=="restored-assessment":
                    await until("Array.from(document.querySelectorAll('h2')).some(x=>x.textContent==='FAILED: ERROR')")
                if label=="remember-universal":
                    await until("Array.from(document.querySelectorAll('h2')).some(x=>x.textContent==='FAILED: ERROR')")
                if label=="targets-search-universal":
                    await evaluate("document.querySelector('input[placeholder=\"Search by name, purpose or environment\"]').focus();true")
                    await call("Input.insertText",dict(text="Harbor"))
                    await until("document.body.innerText.includes('No matching targets')")
                row=await evaluate(metrics)
                row.update(label=label,responses=trace[beginning:])
                if label=="targets-search-universal":
                    row["visible_universal_registration"]=await evaluate("document.body.innerText.includes('Harbor universal local demo')")
                    row["no_matching_targets_claim"]=await evaluate("document.body.innerText.includes('No matching targets')")
                rows.append(row)
                screenshot=await call("Page.captureScreenshot",dict(format="png"))
                with (DEST/(str(width)+"-"+prefix+label+".png")).open("xb") as stream:
                    stream.write(base64.b64decode(screenshot["result"]["data"]))
                if label in {"universal-result","restored-assessment"}:
                    await evaluate("document.querySelectorAll('details').forEach(e=>e.open=true);true")
                    opened=await evaluate(metrics)
                    opened.update(label=label+"-details-open",responses=[])
                    rows.append(opened)
            assert not blocked
            result=dict(viewport=[width,height],actual_browser="Edge headless owned fresh profile",
                normal_preview_login=True,application_source_modified=False,real_browser_storage_inspected=False,
                all_non_get_requests_blocked=True,attempted_mutations=blocked,browser_exceptions=exceptions,pages=rows)
            destination=DEST/(str(width)+"-"+prefix+"browser-audit.json")
            with destination.open("x",encoding="utf-8") as stream: stream.write(json.dumps(result,indent=2)+"\n")
            print(json.dumps([dict(label=x["label"],actual_path=x["path"],viewport=width,document=x["documentScroll"],
                overflow_count=len(x["overflows"]),clipped_interactive=len(x["clippedInteractive"]),
                largest_container=max((c["w"] for c in x["containers"]),default=0),
                request_errors=[r for r in x["responses"] if r["status"]>=400]) for x in rows],indent=2),flush=True)
            print("Evidence:",destination,flush=True)
        finally:
            try: await call("Browser.close")
            except (websockets.exceptions.ConnectionClosed,asyncio.TimeoutError): pass
            reader.cancel()


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--width",type=int,required=True)
    parser.add_argument("--height",type=int,default=1000)
    parser.add_argument("--probe-routing",action="store_true")
    args=parser.parse_args()
    DEST.mkdir(parents=True,exist_ok=True)
    receipt=json.loads((ROOT/"verification/local-agents/click-launch-20261202/static-process.json").read_bytes())
    assert jobs.process_identity(receipt["pid"])==receipt["creation_identity"]
    with httpx.Client(trust_env=False,follow_redirects=False,timeout=5) as client:
        r=client.get(BASE+"/")
        assert r.status_code==200 and hashlib.sha256(r.content).hexdigest()==receipt["static_assets"]["index.html"]
    profile=Path(os.environ["LOCALAPPDATA"])/"Temp/opencode"/("platform-audit-browser-"+uuid4().hex)
    profile.mkdir(exist_ok=False)
    process=subprocess.Popen([r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        "--headless=new","--disable-gpu","--no-first-run","--no-default-browser-check","--disable-background-networking",
        "--disable-component-update","--disable-extensions","--disable-default-apps","--no-pings",
        "--remote-debugging-port=0","--remote-debugging-address=127.0.0.1",
        "--proxy-server=http://127.0.0.1:9","--proxy-bypass-list=127.0.0.1;localhost",
        "--user-data-dir="+str(profile),"about:blank"],
        stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,close_fds=True)
    containment=jobs.ProcessContainment(process)
    try:
        end=time.monotonic()+25;port=None
        while process.poll() is None and time.monotonic()<end:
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
        asyncio.run(audit(url,args.width,args.height,args.probe_routing))
        process.wait(timeout=10)
    finally:
        assert containment.terminate_and_wait(timeout=10)
