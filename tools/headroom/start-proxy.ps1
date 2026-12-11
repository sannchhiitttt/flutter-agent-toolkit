<#
.SYNOPSIS
Launch Headroom local compression proxy on Windows.
#>
[CmdletBinding()]
param(
    [int]$Port = 8787
)

$ErrorActionPreference = "Stop"

function Resolve-HeadroomBin {
    $cmd = Get-Command headroom -ErrorAction SilentlyContinue
    if ($cmd) {
        return $cmd.Source
    }
    $candidates = @(
        (Join-Path $env:USERPROFILE ".local\bin\headroom.exe"),
        (Join-Path $env:USERPROFILE ".cargo\bin\headroom.exe"),
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python313\Scripts\headroom.exe"),
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python312\Scripts\headroom.exe"),
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python311\Scripts\headroom.exe")
    )
    foreach ($candidate in $candidates) {
        if (Test-Path $candidate) {
            return $candidate
        }
    }
    return $null
}

$HeadroomBin = Resolve-HeadroomBin
if (-not $HeadroomBin) {
    Write-Error "headroom executable not found. Install it with: uv tool install `"headroom-ai[all]`""
    exit 1
}

Write-Host "Starting Headroom proxy on http://127.0.0.1:$Port" -ForegroundColor Cyan
Write-Host "Configure your agent/client in PowerShell with:"
Write-Host "  `$env:ANTHROPIC_BASE_URL = 'http://127.0.0.1:$Port'"
Write-Host "  `$env:OPENAI_BASE_URL = 'http://127.0.0.1:$Port/v1'"
Write-Host "Or launch Claude Code wrapped directly via: `"$HeadroomBin`" wrap claude`n"

& $HeadroomBin proxy --port $Port
