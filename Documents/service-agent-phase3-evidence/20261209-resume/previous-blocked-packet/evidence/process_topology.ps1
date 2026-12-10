$ErrorActionPreference = 'Stop'
$listeners = @(Get-NetTCPConnection -State Listen -LocalPort 8000)
if ($listeners.Count -ne 1) { throw 'Expected one API listener; no process action taken.' }
$processes = Get-CimInstance Win32_Process
$ownerId = [int]$listeners[0].OwningProcess
$chain = @()
for ($index = 0; $index -lt 12 -and $ownerId -gt 0; $index++) {
    $current = $processes | Where-Object ProcessId -eq $ownerId
    if (!$current) { break }
    $chain += [pscustomobject]@{
        pid = $current.ProcessId
        parent = $current.ParentProcessId
        name = $current.Name
        uvicorn = ($current.CommandLine -match 'uvicorn')
        concurrently = ($current.CommandLine -match 'concurrently')
        killOthers = ($current.CommandLine -match 'kill-others')
    }
    $ownerId = [int]$current.ParentProcessId
}
[pscustomobject]@{
    chain = $chain
    apiOnlyRestartSafeUnderCurrentScope = !(@($chain | Where-Object { $_.concurrently -and $_.killOthers }).Count -gt 0)
    reason = 'The running API belongs to a kill-others development group. Exiting its child may stop protected siblings.'
    processesStopped = 0
    configurationChanged = $false
} | ConvertTo-Json -Depth 5
