$ErrorActionPreference = 'Stop'
$all = Get-CimInstance Win32_Process
$supervisor = $all | Where-Object ProcessId -eq 23236
if (!$supervisor -or $supervisor.CommandLine -notmatch 'concurrently' -or $supervisor.CommandLine -notmatch 'kill-others') { throw 'Supervisor changed; no shutdown authority inferred.' }
$pending = [System.Collections.Generic.Queue[int]]::new()
$pending.Enqueue(23236)
$tree = @()
while ($pending.Count -gt 0) {
    $nextId = $pending.Dequeue()
    $current = $all | Where-Object ProcessId -eq $nextId
    if (!$current) { continue }
    $tree += [pscustomobject]@{pid=$current.ProcessId;parent=$current.ParentProcessId;name=$current.Name;created=$current.CreationDate.ToUniversalTime().ToString('o')}
    foreach ($child in @($all | Where-Object ParentProcessId -eq $nextId)) { $pending.Enqueue([int]$child.ProcessId) }
}
$listeners = @(Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | Where-Object {$_.LocalPort -in @(7310,7311,7312,8000,5173)} | ForEach-Object {[pscustomobject]@{port=$_.LocalPort;pid=$_.OwningProcess;address=$_.LocalAddress;inDevelopmentGroup=($_.OwningProcess -in $tree.pid)}})
[pscustomobject]@{supervisor=$supervisor.ProcessId;supervisorCreated=$supervisor.CreationDate.ToUniversalTime().ToString('o');tree=$tree;listeners=$listeners;processesStopped=0} | ConvertTo-Json -Depth 6
