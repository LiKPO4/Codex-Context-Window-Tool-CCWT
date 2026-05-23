$ErrorActionPreference = "Stop"

$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME ".codex" }
$scriptTarget = Join-Path $codexHome "hooks\context_pollution_guard.py"
$stateTarget = Join-Path $codexHome "hook-state\context_pollution_guard.json"

Remove-Item -Path $scriptTarget -Force -ErrorAction SilentlyContinue
Remove-Item -Path $stateTarget -Force -ErrorAction SilentlyContinue

Write-Host "Removed hook script and state file."
Write-Host "If hooks.json only contained this hook, remove or restore it manually:"
Write-Host (Join-Path $codexHome "hooks.json")
