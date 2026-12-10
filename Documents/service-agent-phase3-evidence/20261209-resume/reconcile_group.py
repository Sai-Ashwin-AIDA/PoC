"""Observe the same launched group after startup observation timeout; never relaunch."""
import datetime as dt
import json
import subprocess
from record import HERE,write,note

path=HERE/'group-owner.json';owner=json.loads(path.read_bytes())
assert owner['state']=='starting'
script="""$all=Get-CimInstance Win32_Process;$out=@();foreach($r in @(Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue|Where-Object {$_.LocalPort -in @(7310,7311,8000,5173)})){$chain=@();$next=[int]$r.OwningProcess;for($i=0;$i -lt 12 -and $next -gt 0;$i++){$p=$all|Where-Object ProcessId -eq $next;if(!$p){break};$chain+=[int]$p.ProcessId;$next=[int]$p.ParentProcessId};$p=$all|Where-Object ProcessId -eq $r.OwningProcess;$out+=[pscustomobject]@{port=$r.LocalPort;pid=$r.OwningProcess;address=$r.LocalAddress;executable=$p.ExecutablePath;created=$p.CreationDate.ToUniversalTime().ToString('o');chain=$chain}};ConvertTo-Json -InputObject @($out) -Depth 5"""
r=subprocess.run(['powershell.exe','-NoProfile','-Command',script],stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
listeners=json.loads(r.stdout)
assert {v['port'] for v in listeners}=={7310,7311,8000,5173}
assert all(owner['launcher_pid'] in v['chain'] for v in listeners)
owner.update(state='running',listeners=listeners,observed_running_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
             startup_observation='Initial40-second helper window expired; same launched group later verified healthy without another start')
write(path,owner)
write(HERE/'group-startup-reconciliation.json',dict(launch_count=1,restarted_again=False,owner=owner,all_intended_listeners_owned=True))
note('P3-03/11: group-start command exited1 because its approximately40-second observation window elapsed during API startup. No startup/process was retried. API later completed initialization; fresh native ancestry verifies all four listeners descend from original owned launcher25340. Updated group-owner.json to running from actual observation; initial failure/proxy-refused logs retained. No production deadline changed, no competing API or launcher/source edit.')
print(json.dumps(owner))
