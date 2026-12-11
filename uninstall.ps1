<#
.SYNOPSIS
Flutter Agent Toolkit — Uninstaller (Windows PowerShell)
#>

$ErrorActionPreference = "Continue"

Write-Host "Uninstalling Flutter Agent Toolkit MCP servers and tools..." -ForegroundColor Cyan

$EvolveMemWrapper = Join-Path $env:USERPROFILE ".evolvemem\run_evolvemem.cmd"
if (Test-Path $EvolveMemWrapper) {
    Remove-Item $EvolveMemWrapper -Force
}

$GlobalAgPlugin = Join-Path $env:USERPROFILE ".gemini\config\plugins\flutter-agent-toolkit"
if (Test-Path $GlobalAgPlugin) {
    Remove-Item $GlobalAgPlugin -Recurse -Force
}

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$LegacyWrapper = Join-Path $ScriptDir "tools\evolvemem_mcp\run_evolvemem.cmd"
if (Test-Path $LegacyWrapper) {
    Remove-Item $LegacyWrapper -Force
}

if (Get-Command dart -ErrorAction SilentlyContinue) {
    dart pub global deactivate marionette_mcp 2>$null
}

if (Get-Command uv -ErrorAction SilentlyContinue) {
    uv tool uninstall graphifyy 2>$null
    uv tool uninstall headroom-ai 2>$null
}

$PythonCmd = Get-Command -All python, py, python3 -ErrorAction SilentlyContinue |
    Where-Object { $_.Source -and ($_.Source -notlike "*\Microsoft\WindowsApps\*") } |
    Select-Object -First 1
if ($PythonCmd) {
    & $PythonCmd.Source -m pip uninstall -y graphifyy headroom-ai 2>$null
}

Write-Host "`nTo remove the EvolveMem SQLite database and virtual environment, run:" -ForegroundColor Yellow
Write-Host "  Remove-Item -Recurse -Force `"$env:USERPROFILE\.evolvemem`""
Write-Host "`nUninstall complete." -ForegroundColor Green
