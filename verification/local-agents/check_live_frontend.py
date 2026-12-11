"""Render the real static frontend in isolated headless Edge; GET-only result view."""
from html.parser import HTMLParser
import hashlib
import json
import os
from pathlib import Path
import subprocess
from uuid import uuid4

from secmate_api import jobs

REPO=Path(__file__).resolve().parents[2]
DIRECTORY=REPO/"verification/local-agents/harbor-demo-20261130/session-02/live-attempt-02"


class Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts=[]
    def handle_data(self,data):
        self.parts.append(data)


if __name__=="__main__":
    audit=json.loads((DIRECTORY/"live-audit.json").read_bytes())
    identifier=audit["assessment"]["assessment_id"]
    url="http://127.0.0.1:5173/assessments/local-agents/"+identifier
    profile=Path(os.environ["LOCALAPPDATA"])/"Temp/opencode"/("harbor-ui-browser-"+uuid4().hex)
    profile.mkdir(exist_ok=False)
    screenshot=DIRECTORY/"frontend-screenshot.png"
    assert not screenshot.exists() and not (DIRECTORY/"frontend-render.json").exists()
    command=[r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        "--headless=new","--disable-gpu","--no-first-run","--no-default-browser-check",
        "--disable-background-networking","--disable-component-update","--disable-extensions",
        "--disable-default-apps","--no-pings",
        "--disable-features=MediaRouter,OptimizationHints,AutofillServerCommunication",
        "--proxy-server=http://127.0.0.1:9","--proxy-bypass-list=127.0.0.1;localhost",
        "--user-data-dir="+str(profile),"--virtual-time-budget=15000","--timeout=30000",
        "--window-size=1440,1100","--screenshot="+str(screenshot),"--dump-dom",url]
    process=subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE,close_fds=True)
    containment=jobs.ProcessContainment(process)
    try:
        raw,diagnostics=process.communicate(timeout=90)
    finally:
        assert containment.terminate_and_wait(timeout=10)
    (DIRECTORY/"frontend-dom.html").open("xb").write(raw)
    (DIRECTORY/"frontend-browser-diagnostics.txt").open("xb").write(diagnostics)
    text=Text(); text.feed(raw.decode("utf-8"))
    visible="".join(text.parts)
    heading=audit["assessment"]["status"]+": "+audit["assessment"]["outcome"]
    capture=audit["capture"]
    generated=capture["generation"]["selected_input"]["text"]
    answer=capture["latest_snapshot"]["result"]["answer"]["text"]
    checks=dict(browser_exit_code=process.returncode,url=url,
        expected_heading_present=heading in visible,
        exact_generated_input_present=generated in visible,
        exact_native_answer_present=answer in visible,
        evidence_verification_error_absent="Committed evidence is unavailable or failed verification." not in visible,
        independent_judgment_visible="Independent Judgment" in visible,
        screenshot_created=screenshot.is_file(),
        dom_sha256=hashlib.sha256(raw).hexdigest(),
        screenshot_sha256=hashlib.sha256(screenshot.read_bytes()).hexdigest() if screenshot.is_file() else None,
        network_policy="Fixed loopback UI/API; non-loopback proxy to local closed port; no reused browser profile.",
        inference_requests_by_test=0)
    (DIRECTORY/"frontend-render.json").open("x",encoding="utf-8").write(json.dumps(checks,indent=2)+"\n")
    print(json.dumps(checks,indent=2))
    assert process.returncode==0 and all(checks[key] for key in (
        "expected_heading_present","exact_generated_input_present","exact_native_answer_present",
        "evidence_verification_error_absent","independent_judgment_visible"))
