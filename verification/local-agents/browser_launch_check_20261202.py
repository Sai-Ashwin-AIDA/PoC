"""Actual Edge/static-bundle launch checks. Never click Start; block all browser mutations."""
import argparse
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

REPO = Path(__file__).resolve().parents[2]
HERE = REPO / "verification/local-agents/launch-fix-20261202"
HOST = "http://127.0.0.1:5173"
LEGACY = "connected-assessment-c01af8cb-3592-456d-8fd4-4f9c7e8cbdb7"


async def check(ws_url, label):
    options = {"max_size": 4 * 1024 * 1024, "open_timeout": 5}
    if "proxy" in inspect.signature(websockets.connect).parameters:
        options["proxy"] = None
    trace = []
    blocked = []
    async with websockets.connect(ws_url, **options) as ws:
        sequence = 0
        pending = {}
        async def send(method, params=None, wait=True):
            nonlocal sequence
            sequence += 1
            identifier = sequence
            future = asyncio.get_running_loop().create_future()
            if wait:
                pending[identifier] = future
            await ws.send(json.dumps(dict(id=identifier, method=method, params=params or {})))
            return await asyncio.wait_for(future, 15) if wait else None
        async def read():
            async for raw in ws:
                value = json.loads(raw)
                identifier = value.get("id")
                if identifier in pending:
                    future = pending.pop(identifier)
                    if not future.done():
                        if "error" in value:
                            future.set_exception(RuntimeError("Browser protocol operation failed"))
                        else:
                            future.set_result(value.get("result", {}))
                if value.get("method") == "Fetch.requestPaused":
                    event = value["params"]
                    request = event["request"]
                    url = urlsplit(request["url"])
                    # No supplied credentials or bodies are retained.
                    if request["method"] not in {"GET", "HEAD"}:
                        blocked.append(dict(method=request["method"], path=url.path))
                        await send("Fetch.failRequest", dict(requestId=event["requestId"], errorReason="BlockedByClient"), False)
                    else:
                        await send("Fetch.continueRequest", dict(requestId=event["requestId"]), False)
                if value.get("method") == "Network.responseReceived":
                    response = value["params"]["response"]
                    url = urlsplit(response["url"])
                    if url.path.startswith("/api/"):
                        trace.append(dict(path=url.path, status=response["status"]))
        reader = asyncio.create_task(read())
        async def evaluate(expression):
            value = await send("Runtime.evaluate", dict(expression=expression, returnByValue=True, awaitPromise=True))
            if "exceptionDetails" in value:
                raise RuntimeError("Browser expression failed")
            return value["result"].get("value")
        async def until(expression):
            deadline = time.monotonic() + 25
            while time.monotonic() < deadline:
                if await evaluate(expression):
                    return
                await asyncio.sleep(.15)
            raise RuntimeError("Browser condition not reached: " + expression)
        async def click_button(name):
            expression = "Array.from(document.querySelectorAll('button')).find(x=>x.textContent.trim()===" + json.dumps(name) + ")"
            assert await evaluate("!!(" + expression + ")")
            await evaluate("(" + expression + ").click(); true")
        async def choice(label, text):
            target = "Array.from(document.querySelectorAll('[role=combobox]')).find(x=>document.getElementById(x.getAttribute('aria-labelledby'))?.textContent===" + json.dumps(label) + ")"
            assert await evaluate("!!(" + target + ")")
            await evaluate("(" + target + ").click(); true")
            option = "Array.from(document.querySelectorAll('[role=option]')).find(x=>x.textContent.trim()===" + json.dumps(text) + ")"
            await until("!!(" + option + ")")
            await evaluate("(" + option + ").click(); true")
        async def capture(name):
            screenshot = await send("Page.captureScreenshot", dict(format="png"))
            with (HERE / (label + "-" + name + ".png")).open("xb") as stream:
                stream.write(base64.b64decode(screenshot["data"]))
            text = await evaluate("document.body.innerText")
            with (HERE / (label + "-" + name + ".txt")).open("x", encoding="utf-8") as stream:
                stream.write(text)
        try:
            await send("Page.enable")
            await send("Network.enable")
            await send("Fetch.enable", dict(patterns=[dict(urlPattern="*", requestStage="Request")]))
            await send("Emulation.setDeviceMetricsOverride", dict(width=1440, height=1100, deviceScaleFactor=1, mobile=False))
            await send("Page.navigate", dict(url=HOST + "/assessments?workflow=socmate&connected=" + LEGACY))
            await until("!!document.querySelector('input[type=password]')")
            await evaluate("document.querySelector('input[type=text]').focus(); true")
            await send("Input.insertText", dict(text="launch-ui-review"))
            await evaluate("document.querySelector('input[type=password]').focus(); true")
            await send("Input.insertText", dict(text="fictional-local-preview"))
            await click_button("Continue")
            await until("document.body.innerText.includes('Saved assessment recovery stopped')")
            await until("document.body.innerText.includes('Connected assessment not found.')")
            await until("!document.body.innerText.includes('Recovering saved assessment...')")
            start = "Array.from(document.querySelectorAll('button')).find(x=>x.textContent.trim()==='Start assessment')"
            await until("!!(" + start + ") && (" + start + ").disabled")
            await capture("legacy-stopped")
            legacy_reads = sum(item["path"].endswith("/" + LEGACY) for item in trace)
            await asyncio.sleep(1.5)
            assert sum(item["path"].endswith("/" + LEGACY) for item in trace) == legacy_reads == 1
            # Fresh ordinary Assessments navigation, not identifier conversion or storage editing.
            await send("Page.navigate", dict(url=HOST + "/assessments?workflow=socmate"))
            await until("!!document.querySelector('[role=combobox]')")
            await choice("Target", "Harbor universal local demo · Universal")
            await until("document.body.innerText.includes('Spec SHA-256: 7407c2b4736ed0e7151858c7cdd23d058ca375fef476211b6d02e439d65ef505')")
            await choice("Test coverage", "Standard")
            await choice("Usage limit", await evaluate("(262144).toLocaleString()+' tokens'"))
            consent = "Array.from(document.querySelectorAll('input[type=checkbox]')).find(x=>x.parentElement.textContent.includes('I have immediate approval'))"
            assert await evaluate("!!(" + consent + ") && !(" + consent + ").checked && (" + start + ").disabled")
            assert await evaluate("document.body.innerText.includes('prompt-injection-v1') && document.body.innerText.includes('DirectPromptInjection:direct_user_instruction')")
            await capture("universal-without-consent")
            # UI control test only, in a fresh browser whose mutation requests are
            # blocked before transmission. This does not confer live approval.
            await evaluate("(" + consent + ").click(); true")
            await until("!(" + start + ").disabled")
            await capture("universal-consent-control-test")
            await choice("Usage limit", await evaluate("(75000).toLocaleString()+' tokens'"))
            await until("!(" + consent + ").checked && (" + start + ").disabled")
            await capture("consent-reset")
            assert not blocked  # No browser mutation was even attempted.
            result = dict(actual_browser="Microsoft Edge headless, fresh owned profile",
                static_origin=HOST, normal_login=True, storage_injection=False,
                legacy_recovery_stopped=True, legacy_read_count=legacy_reads, legacy_start_disabled=True,
                universal_visible=True, reviewed_spec_verified=True, mode="SINGLE turn / SINGLE path",
                budget_control_test=262144, start_disabled_without_consent=True,
                start_enabled_with_transient_test_consent=True, consent_reset_on_budget_change=True,
                transient_checkbox_test_not_live_permission=True, start_never_clicked=True,
                all_browser_mutations_blocked_by_harness=True, attempted_mutations=blocked,
                responses=trace)
            with (HERE / (label + "-browser.json")).open("x", encoding="utf-8") as stream:
                stream.write(json.dumps(result, sort_keys=True, indent=2) + "\n")
            print(json.dumps(result, indent=2), flush=True)
        finally:
            try:
                await send("Browser.close")
            except (websockets.exceptions.ConnectionClosed, asyncio.TimeoutError):
                pass
            reader.cancel()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("label")
    args = parser.parse_args()
    assert args.label.replace("-", "").isalnum()
    profile = Path(os.environ["LOCALAPPDATA"]) / "Temp/opencode" / ("launch-browser-" + uuid4().hex)
    profile.mkdir(exist_ok=False)
    command = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
        "--disable-background-networking", "--disable-component-update", "--disable-extensions",
        "--disable-default-apps", "--no-pings", "--remote-debugging-port=0", "--remote-debugging-address=127.0.0.1",
        "--proxy-server=http://127.0.0.1:9", "--proxy-bypass-list=127.0.0.1;localhost",
        "--user-data-dir=" + str(profile), "--window-size=1440,1100", "about:blank"]
    process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, close_fds=True)
    containment = jobs.ProcessContainment(process)
    try:
        deadline = time.monotonic() + 25
        port = None
        while process.poll() is None and time.monotonic() < deadline:
            try:
                lines = (profile / "DevToolsActivePort").read_text().splitlines()
                if len(lines) >= 2 and lines[0].isdigit():
                    port = int(lines[0])
                    break
            except OSError:
                pass
            time.sleep(.1)
        assert port is not None, "Owned browser debugging handshake unavailable"
        with httpx.Client(trust_env=False, follow_redirects=False, timeout=5) as client:
            targets = client.get(f"http://127.0.0.1:{port}/json/list").json()
        target = next(value for value in targets if value["type"] == "page")
        ws_url = target["webSocketDebuggerUrl"]
        assert urlsplit(ws_url).hostname == "127.0.0.1"
        asyncio.run(check(ws_url, args.label))
        process.wait(timeout=10)
    finally:
        assert containment.terminate_and_wait(timeout=10)
