$ErrorActionPreference = 'Stop'
$taskRoot = 'C:\Users\AdhithyaKV\PoC'
$taskEvidence = Join-Path $taskRoot 'Documents\service-agent-phase2-evidence\resume-20261209-uac'
$taskPython = Join-Path $taskRoot 'local-service-agent\.venv\Scripts\python.exe'
$taskHelper = Join-Path $taskEvidence 'retained_offline.py'
$taskStatus = Join-Path $taskEvidence 'retained-uac-launch.json'
if (Test-Path -LiteralPath $taskStatus) { throw 'Use fresh launch evidence; no automatic retry.' }
$taskClock = [Diagnostics.Stopwatch]::StartNew()
$taskRecord = [ordered]@{ start_utc = [DateTime]::UtcNow.ToString('o'); executable = $taskPython; argv = @($taskHelper); cwd = $taskRoot; scope = 'Only read-only offline pytest for two retained test-owned reports'; state = 'requesting_uac' }
try {
    $taskProcess = Start-Process -FilePath $taskPython -ArgumentList ('"' + $taskHelper + '"') -WorkingDirectory $taskRoot -Verb RunAs -WindowStyle Hidden -PassThru
    $taskRecord.state = 'launched'
    $taskRecord.launcher_pid = $taskProcess.Id
} catch {
    $taskRecord.state = 'launch_failed_or_denied'
    $taskRecord.safe_error = 'UAC/owned helper launch did not complete; no automatic retry.'
} finally {
    $taskRecord.seconds = $taskClock.Elapsed.TotalSeconds
    $taskRecord.finished_utc = [DateTime]::UtcNow.ToString('o')
    $taskJson = $taskRecord | ConvertTo-Json -Depth 6
    [IO.File]::WriteAllText($taskStatus, $taskJson, [Text.UTF8Encoding]::new($false))
    Add-Content -LiteralPath (Join-Path $taskRoot 'Documents\Phase2_results.md') -Value ("`n`n## " + [DateTime]::UtcNow.ToString('o') + " UTC / Asia/Calcutta --- Codex Phase 2 UAC launch`n`nActual owned UAC launcher outcome:`n`n``````json`n" + $taskJson + "`n```````n") -Encoding utf8
    Write-Output $taskJson
}
if ($taskRecord.state -ne 'launched') { exit 1 }
