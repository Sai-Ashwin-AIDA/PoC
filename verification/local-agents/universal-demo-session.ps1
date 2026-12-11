# Dot-source ONLY in a dedicated demo terminal after the recorded approvals.
# This sets process-local overrides; it does not edit dotenv/user/machine settings,
# read credentials, initialize a store, acknowledge ownership, or start services.
$selectionPath = Join-Path $PSScriptRoot 'universal-demo-root-20261130.json'
$selection = Get-Content -Raw -LiteralPath $selectionPath | ConvertFrom-Json
if ($selection.label -ne 'EXPLICIT_FRESH_UNIVERSAL_DEMO_ROOT_NO_STORE_INITIALIZED') {
    throw 'Unrecognized demo selection receipt.'
}
$demoRoot = [IO.Path]::GetFullPath([string]$selection.selected_data_root)
if (-not (Test-Path -LiteralPath $demoRoot -PathType Container)) {
    throw 'Selected demo root is unavailable; do not silently select another root.'
}
$env:SECMATE_API_DATA_ROOT = $demoRoot
$env:SECMATE_TARGET_ALLOWED_DESTINATIONS = '["http://127.0.0.1:7310"]'
Write-Output "Demo process configuration selected: $demoRoot"
Write-Output 'No service, owner acknowledgment, registration or inference started.'
