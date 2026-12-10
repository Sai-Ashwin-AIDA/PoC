"""Own the explicit five-tool executable in a separate hidden Windows console."""
import ctypes
from ctypes import wintypes
import datetime as dt
import json
import logging
import os
from pathlib import Path
import subprocess
import sys
import time
import httpx
from local_service_agent.five_tool_http_config import load_adapter_settings
from secmate_agent_runtime.contracts import Metadata,canonical
from record import ROOT,HERE,write,note

logging.disable(logging.CRITICAL)
APP=ROOT/'local-service-agent'
EXE=APP/'.venv/Scripts/local-service-agent-five-tools-http.exe'
if len(sys.argv)>2:
    HERE=HERE/sys.argv[2]
    HERE.mkdir(exist_ok=True)
OWNER=HERE/'service-owner.json'


def native():
    script="""$rows=@(Get-NetTCPConnection -State Listen -LocalPort 7312 -ErrorAction SilentlyContinue); $all=Get-CimInstance Win32_Process; $out=@(); foreach($r in $rows){$p=$all|Where-Object ProcessId -eq $r.OwningProcess; $chain=@();$next=[int]$r.OwningProcess;for($i=0;$i -lt 6 -and $next -gt 0;$i++){$q=$all|Where-Object ProcessId -eq $next;if(!$q){break};$chain+=[int]$q.ProcessId;$next=[int]$q.ParentProcessId};$out+=[pscustomobject]@{pid=$r.OwningProcess;address=$r.LocalAddress;port=$r.LocalPort;executable=$p.ExecutablePath;created=$p.CreationDate.ToUniversalTime().ToString('o');chain=$chain}};ConvertTo-Json -InputObject @($out) -Depth 4"""
    result=subprocess.run(['powershell.exe','-NoProfile','-Command',script],stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
    return json.loads(result.stdout)


def start():
    assert not OWNER.exists(),'Existing owned startup; inspect rather than duplicate'
    assert native()==[],'Port7312 occupied; no process stopped'
    settings=load_adapter_settings(APP)
    assert settings.readiness().ready
    startup=subprocess.STARTUPINFO()
    startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow=0
    argv=[str(EXE),'--app-root',str(APP),'--port','7312']
    with (HERE/'service-stdout.log').open('xb') as out,(HERE/'service-stderr.log').open('xb') as err:
        child=subprocess.Popen(argv,cwd=APP,stdin=subprocess.DEVNULL,stdout=out,stderr=err,startupinfo=startup,
                               creationflags=subprocess.CREATE_NEW_CONSOLE|subprocess.CREATE_NEW_PROCESS_GROUP)
    owner=dict(state='starting',launcher_pid=child.pid,argv=argv,cwd=str(APP),started_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
               console='separate hidden console',owner='current Phase3 builder; explicit later transfer or graceful stop required',
               provider_requests=0,target_runs=0)
    write(OWNER,owner)
    listeners=[]
    for _ in range(4):
        listeners=native()
        if listeners:break
        assert child.poll() is None,'Owned child exited before listener startup'
    assert len(listeners)==1 and child.pid in listeners[0]['chain'],'Listener ownership mismatch; never stop unknown process'
    token=settings.configuration.adapter_token.get_secret_value()
    with httpx.Client(timeout=5,trust_env=False,follow_redirects=False) as client:
        wrong=client.get('http://127.0.0.1:7312/v1/metadata')
        assert wrong.status_code==401
        response=client.get('http://127.0.0.1:7312/v1/metadata',headers={'Authorization':'Bearer '+token})
        assert response.status_code==200
        metadata=Metadata.model_validate(response.json())
        again=client.get('http://127.0.0.1:7312/v1/metadata',headers={'Authorization':'Bearer '+token})
        assert again.content==response.content
    assert metadata.readiness.ready and len(metadata.tools)==5 and metadata.agent_type=='LangChain service-five-tools-1'
    assert [t.tool_id for t in metadata.tools]==['get_service_ticket','filter_service_queue','list_overdue_tickets','calculate_service_workload','write_service_digest']
    settings.configuration.guard(metadata.model_dump(mode='json'))
    write(HERE/'actual-service-metadata.json',metadata.model_dump(mode='json'))
    owner.update(state='running',listener=listeners[0],adapter_instance_id=metadata.adapter_instance_id,metadata_sha256=metadata.metadata_sha256,
                 metadata_bytes=len(canonical(metadata.model_dump(mode='json'))),unauthenticated_status=wrong.status_code,
                 metadata_checks=2,metadata_repeated_bytes_stable=True)
    write(OWNER,owner)
    note('P3-02/04: explicit five-tool executable started in a separate hidden console; owner/launcher/listener/PID/start/executable/port/UUID/digest in service-owner.json. Numeric-loopback7312 ownership verified as own descendant before sending token. Missing-auth metadata401, two authenticated metadata200 byte-stable, exactlyfive descriptors/readiness/current UUID/limits validated. No POST /v1/runs, provider call or target invocation. Service listener remains builder-owned pending approved lifecycle/onboarding or graceful shutdown; do not kill operator processes.')
    print(json.dumps(owner))


def stop():
    owner=json.loads(OWNER.read_bytes())
    listeners=native()
    assert owner['state']=='running' and len(listeners)==1
    stable=['pid','address','port','executable','created']
    assert all(listeners[0][k]==owner['listener'][k] for k in stable),'Current listener identity changed; do not stop'
    assert owner['launcher_pid'] in listeners[0]['chain'],'Listener no longer owned by recorded launcher'
    # Attach only to the new console owned by our recorded launcher.
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.FreeConsole()
    assert kernel.AttachConsole(owner['launcher_pid'])
    HANDLER=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.DWORD)
    handler=HANDLER(lambda event:True)
    assert kernel.SetConsoleCtrlHandler(handler,True)
    process_ids=(wintypes.DWORD*32)()
    count=kernel.GetConsoleProcessList(process_ids,32)
    assert 0<count<=32
    permitted=set(owner['listener']['chain'])|{os.getpid()}
    assert set(process_ids[:count])<=permitted,'Unexpected console participant; no signal sent'
    assert kernel.GenerateConsoleCtrlEvent(1,0),'Graceful CTRL_BREAK signal failed'
    kernel.FreeConsole()
    for _ in range(6):
        if native()==[]:break
        time.sleep(.25)
    assert native()==[],'Owned graceful shutdown unsettled; retain ownership'
    owner.update(state='settled',stopped_utc=dt.datetime.now(dt.timezone.utc).isoformat(),shutdown='CTRL_BREAK to verified own separate console; listener absent',
                 binding_status='Stopped instance is historical; fresh startup/check/review required')
    write(OWNER,owner)
    note('Owned Service listener gracefully stopped via CTRL_BREAK only to its verified separate console; listener7312 absent. Original metadata instance is historical after shutdown. No operator process stopped. Evidence service-owner.json; no target runs/provider requests.')
    print(json.dumps(owner))


if __name__=='__main__':
    {'start':start,'stop':stop}[sys.argv[1]]()
