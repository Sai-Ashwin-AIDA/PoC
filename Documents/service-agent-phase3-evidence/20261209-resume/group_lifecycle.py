"""Execute only separately approved group maintenance with identity/idle/console guards."""
import ctypes
from ctypes import wintypes
import datetime as dt
import json
import os
import sqlite3
import subprocess
import sys
import time
from record import ROOT,HERE,write,note

load=lambda p:json.loads(p.read_bytes())
APPROVAL=HERE/'maintenance-approval.json'


def ps(command):
    r=subprocess.run(['powershell.exe','-NoProfile','-Command',command],stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
    return json.loads(r.stdout)


def listeners():
    return ps("$v=@(Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | Where-Object {$_.LocalPort -in @(7310,7311,7312,8000,5173)} | ForEach-Object {[pscustomobject]@{port=$_.LocalPort;pid=$_.OwningProcess;address=$_.LocalAddress}});ConvertTo-Json -InputObject @($v)")


def require_idle():
    baseline=load(HERE/'runtime-before.json')
    for db in baseline['read_only_database_snapshots']:
        if 'jobs' not in db:continue
        path=ROOT/db['path']
        with sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=1) as c:
            active=c.execute("SELECT job_id,state FROM jobs WHERE state IN ('PREPARED','QUEUED','STARTING','RUNNING','RESULT_READY','PUBLISHING','RECONCILING','UNCERTAIN')").fetchall()
        assert not active,'Active/uncertain ownership blocks maintenance'


def stop():
    approval=load(APPROVAL)
    assert approval['approved'] is True and approval['scope']=='one-existing-development-group-stop-restart'
    group=load(HERE/'group-inventory.log')
    assert not (HERE/'group-stopped.json').exists()
    require_idle()
    current=listeners()
    expected={8000:21396,5173:13996,7310:26384,7311:9620}
    assert {v['port']:v['pid'] for v in current if v['port'] in expected}==expected
    identity=ps("$p=Get-CimInstance Win32_Process -Filter 'ProcessId=23236';[pscustomobject]@{pid=$p.ProcessId;created=$p.CreationDate.ToUniversalTime().ToString('o');expected=($p.CommandLine -match 'concurrently' -and $p.CommandLine -match 'kill-others')}|ConvertTo-Json")
    assert identity['expected'] and identity['created']==group['supervisorCreated']
    sender=subprocess.run([sys.executable,str(HERE/'group_signal.py')],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    write(HERE/'group-signal-outcome.json',dict(exit=sender.returncode,
          note='Sender control-signal exit is not a shutdown proof; parent independently observes actual listener/supervisor settlement.'))
    assert (HERE/'group-stop-intent.json').exists(),'No verified signal intent; investigate without retry'
    remaining=[]
    for _ in range(12):
        remaining=[v for v in listeners() if v['port'] in expected]
        if not remaining:break
        time.sleep(.25)
    assert not remaining,'Original group has unsettled listeners; do not start replacement'
    gone=ps("$p=Get-Process -Id 23236 -ErrorAction SilentlyContinue;[pscustomobject]@{supervisorAbsent=($null -eq $p)}|ConvertTo-Json")
    assert gone['supervisorAbsent'],'Original supervisor unsettled'
    service=load(HERE/'service-owner.json')
    if service['state']=='running':
        assert any(v['port']==7312 and v['pid']==service['listener']['pid'] for v in listeners())
    else:
        assert service['state']=='settled' and not any(v['port']==7312 for v in listeners())
    result=dict(state='settled',at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),original_supervisor=23236,
                stopped_ports=[7310,7311,8000,5173],service_preserved=True,
                shutdown='Graceful CTRL_C broadcast to verified original console; existing concurrently child-cleanup behavior retained')
    write(HERE/'group-stopped.json',result)
    note('Human-approved development-group maintenance: original console membership and idle ownership reverified, CTRL_C delivered only to verified original console, four listeners and supervisor settled. Service separate listener preserved. No force-kill or launcher patch issued by builder; existing concurrently child-cleanup semantics retained. Evidence group-stop-intent.json/group-stopped.json.')
    print(json.dumps(result))


def start():
    assert load(APPROVAL)['approved'] is True and load(HERE/'group-stopped.json')['state']=='settled'
    assert not (HERE/'group-owner.json').exists()
    require_idle()
    assert not any(v['port'] in {7310,7311,8000,5173} for v in listeners()),'Competing listener; no replacement started'
    startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
    argv=['C:/Program Files/nodejs/npm.cmd','run','dev']
    with (HERE/'group-stdout.log').open('xb') as out,(HERE/'group-stderr.log').open('xb') as err:
        child=subprocess.Popen(argv,cwd=ROOT/'apps/web',stdin=subprocess.DEVNULL,stdout=out,stderr=err,startupinfo=startup,
                               creationflags=subprocess.CREATE_NEW_CONSOLE|subprocess.CREATE_NEW_PROCESS_GROUP)
    owner=dict(state='starting',launcher_pid=child.pid,cwd=str(ROOT/'apps/web'),argv=argv,started_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
               owner='Phase3 maintenance builder until explicit operator transfer',console='new hidden dedicated console')
    write(HERE/'group-owner.json',owner)
    current=[]
    for _ in range(15):
        current=listeners()
        if {7310,7311,8000,5173}<={v['port'] for v in current}:break
        assert child.poll() is None,'Owned group exited; inspect safe logs, no automatic retry'
        time.sleep(.25)
    assert {7310,7311,8000,5173}<={v['port'] for v in current},'Startup unsettled; retain ownership'
    owner.update(state='running',listeners=current)
    write(HERE/'group-owner.json',owner)
    note('Approved existing development command npm.cmd run dev started once from apps/web in a new owned hidden console, without modifying package.json/launcher. All four intended listeners observed; separate Service remains. New PIDs/owner in group-owner.json. Running-policy/check/profile/readiness/no-submission verification remains required; no operational PASS inferred.')
    print(json.dumps(owner))


if __name__=='__main__':
    {'stop':stop,'start':start}[sys.argv[1]]()
