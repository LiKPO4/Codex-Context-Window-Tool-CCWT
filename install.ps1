param(
    [switch]$Force
)

$ErrorActionPreference = "Stop"

$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME ".codex" }
$hookDir = Join-Path $codexHome "hooks"
$stateDir = Join-Path $codexHome "hook-state"
$scriptSource = Join-Path $PSScriptRoot "hooks\context_pollution_guard.py"
$scriptTarget = Join-Path $hookDir "context_pollution_guard.py"
$templatePath = Join-Path $PSScriptRoot "hooks.json.template"
$hooksJson = Join-Path $codexHome "hooks.json"

$pythonCommand = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCommand) {
    $pythonCommand = Get-Command py -ErrorAction SilentlyContinue
}
if (-not $pythonCommand) {
    throw "Python was not found on PATH. Install Python 3 or edit hooks.json manually after installation."
}

New-Item -ItemType Directory -Force -Path $hookDir | Out-Null
New-Item -ItemType Directory -Force -Path $stateDir | Out-Null

if ((Test-Path $hooksJson) -and -not $Force) {
    $backup = "$hooksJson.bak-context-pollution-guard-$(Get-Date -Format yyyyMMdd-HHmmss)"
    Copy-Item -Path $hooksJson -Destination $backup -Force
    Write-Host "Existing hooks.json backed up to $backup"
}

Copy-Item -Path $scriptSource -Destination $scriptTarget -Force

$pythonExe = $pythonCommand.Source
$escapedCodexHome = $codexHome -replace "\\", "\\"
$escapedPython = $pythonExe -replace "\\", "\\"
$template = Get-Content -Path $templatePath -Raw
$rendered = $template.Replace("{{CODEX_HOME}}", $escapedCodexHome).Replace("{{PYTHON_EXE}}", $escapedPython)
Set-Content -Path $hooksJson -Value $rendered -Encoding UTF8

Write-Host "Installed Context Pollution Guard hook."
Write-Host "Hook config: $hooksJson"
Write-Host "Hook script: $scriptTarget"
Write-Host "Next: restart Codex if needed, open Hooks, and trust the new hook entries."
