"""Retain actual checkout and listener identities without command-line secrets."""
from record import run, ROOT

for name, argv in [
    ('root',['git','rev-parse','--show-toplevel']),
    ('branch',['git','branch','--show-current']),
    ('head',['git','rev-parse','HEAD']),
    ('worktree',['git','worktree','list']),
    ('status',['git','status','--porcelain=v1','--untracked-files=all']),
    ('stat',['git','diff','--stat']),
    ('cached',['git','diff','--cached','--stat']),
]:
    assert run('baseline-'+name, argv)['exit']==0

command = '''$ports = @(7310,7311,7312,8000,5173); $rows = @(); foreach ($port in $ports) { $listeners = @(Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue); foreach ($entry in $listeners) { $proc = Get-Process -Id $entry.OwningProcess -ErrorAction SilentlyContinue; $rows += [pscustomobject]@{port=$port;address=$entry.LocalAddress;pid=$entry.OwningProcess;name=$proc.ProcessName;started=if($proc){$proc.StartTime.ToUniversalTime().ToString('o')}else{$null};executable=if($proc){$proc.Path}else{$null}} } }; [pscustomobject]@{listeners=$rows;service7312occupied=(@($rows | Where-Object {$_.port -eq 7312}).Count -gt 0);processes_stopped=0} | ConvertTo-Json -Depth 4'''
assert run('listener-ownership', ['powershell.exe','-NoProfile','-Command',command], evidence_class='read-only-native-process-inventory')['exit']==0
