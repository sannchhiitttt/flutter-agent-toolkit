# ==============================================================================
# Flutter Agent Toolkit — Cross-Platform Installer (Windows PowerShell)
# Installs MCP Servers (Dart, Marionette, Graphify, EvolveMem, Headroom),
# deploys Agent Skills, resolves paths, and cross-checks the setup.
# ==============================================================================

[CmdletBinding()]
param (
    [string]$Target = (Get-Location).Path,
    [switch]$Global,
    [string]$HeadroomProxyUrl = "",
    [switch]$Verify,
    [switch]$Yes
)

$ErrorActionPreference = "Stop"

function Write-Step {
    param([string]$Message)
    Write-Host "`n[STEP] $Message" -ForegroundColor Cyan
}

function Write-Success {
    param([string]$Message)
    Write-Host "[SUCCESS] $Message" -ForegroundColor Green
}

function Write-Warn {
    param([string]$Message)
    Write-Host "[WARNING] $Message" -ForegroundColor Yellow
}

function Write-Err {
    param([string]$Message)
    Write-Host "[ERROR] $Message" -ForegroundColor Red
}

function Add-ToolPathsToSession {
    $candidates = @(
        (Join-Path $env:LOCALAPPDATA "Pub\Cache\bin"),
        (Join-Path $env:USERPROFILE ".local\bin"),
        (Join-Path $env:USERPROFILE ".cargo\bin")
    )
    foreach ($dir in $candidates) {
        if ((Test-Path $dir) -and ($env:Path -notlike "*$dir*")) {
            $env:Path = "$dir;$env:Path"
        }
    }
}

Write-Host @"
╔════════════════════════════════════════════════════════════════════╗
║                   FLUTTER AGENT TOOLKIT                            ║
║     AI-Agentic MCP Servers, Headroom & Skills for Flutter          ║
╚════════════════════════════════════════════════════════════════════╝
"@ -ForegroundColor Cyan

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not (Test-Path $Target)) {
    New-Item -ItemType Directory -Path $Target -Force | Out-Null
}
$Target = (Resolve-Path $Target).Path
Add-ToolPathsToSession

# 1. Prerequisites Check
Write-Step "Checking prerequisites on Windows..."

function Resolve-Python310Plus {
    $candidates = @()
    foreach ($cmdName in @("python", "python3", "py")) {
        foreach ($cmd in (Get-Command -All $cmdName -ErrorAction SilentlyContinue)) {
            if ($cmd.Source -and ($cmd.Source -notlike "*\Microsoft\WindowsApps\*")) {
                $candidates += $cmd.Source
            }
        }
    }
    $extraGlobs = @(
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python3*\python.exe"),
        "C:\Python3*\python.exe",
        (Join-Path $env:ProgramFiles "Python3*\python.exe"),
        (Join-Path $env:APPDATA "uv\python\cpython-3.*\python.exe")
    )
    foreach ($pattern in $extraGlobs) {
        Get-Item $pattern -ErrorAction SilentlyContinue | ForEach-Object { $candidates += $_.FullName }
    }

    foreach ($exe in ($candidates | Select-Object -Unique)) {
        try {
            $ok = & $exe -c "import sys; print('1' if sys.version_info >= (3, 10) else '0')" 2>$null
            if ($LASTEXITCODE -eq 0 -and $ok -eq "1") {
                return $exe
            }
        } catch {
            continue
        }
    }
    return $null
}

$PythonPath = Resolve-Python310Plus
if (-not $PythonPath) {
    Write-Err "Python 3.10+ was not found (note: Microsoft Store WindowsApps stubs are ignored)."
    Write-Err "Install Python via 'winget install Python.Python.3.12' and re-run this script."
    exit 1
}
Write-Success "Found Python 3.10+ at: $PythonPath"

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Err "Git is not installed. Please install Git via 'winget install Git.Git'."
    exit 1
}
Write-Success "Found Git."

# Detect Dart / Flutter across PATH and standard Windows SDK locations
$DartCmd = Get-Command dart -ErrorAction SilentlyContinue
if (-not $DartCmd) {
    $CommonFlutterPaths = @(
        (Join-Path $env:USERPROFILE "flutter\bin"),
        (Join-Path $env:USERPROFILE "develop\flutter\bin"),
        (Join-Path $env:USERPROFILE "fvm\default\bin"),
        "C:\src\flutter\bin",
        "C:\flutter\bin",
        "C:\tools\flutter\bin"
    )
    foreach ($p in $CommonFlutterPaths) {
        if ((Test-Path (Join-Path $p "dart.bat")) -or (Test-Path (Join-Path $p "dart.exe"))) {
            $env:Path = "$p;$env:Path"
            $DartCmd = Get-Command dart -ErrorAction SilentlyContinue
            Write-Success "Found Dart/Flutter SDK at: $p"
            break
        }
    }
}
if ($DartCmd) {
    Write-Success "Found Dart SDK at: $($DartCmd.Source)"
} else {
    Write-Warn "Neither 'dart' nor 'flutter' was found in PATH or standard directories."
    Write-Warn "Dart SDK MCP and Marionette MCP require Flutter/Dart SDK."
}

if ($Verify) {
    Write-Step "Cross-checking requirements and MCP server health..."
    $VerifyArgs = @("$ScriptDir\tools\verify_toolkit.py", "--target", $Target, "--toolkit", $ScriptDir)
    if ($Global) {
        $VerifyArgs += "--global-skills"
    }
    & $PythonPath @VerifyArgs
    exit $LASTEXITCODE
}

# Check or install Astral 'uv'
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Step "Installing uv (fast Python package manager)..."
    try {
        Invoke-RestMethod https://astral.sh/uv/install.ps1 | Invoke-Expression
        Add-ToolPathsToSession
    } catch {
        Write-Warn "Could not install uv automatically. Falling back to standard pip."
    }
}

# 2. Install MCP Servers
Write-Step "Installing MCP Servers..."

# Marionette MCP (Flutter UI Automation)
if (Get-Command dart -ErrorAction SilentlyContinue) {
    Write-Host "Activating marionette_mcp via dart pub..."
    dart pub global activate marionette_mcp
    Add-ToolPathsToSession
    Write-Success "marionette_mcp installed."
} else {
    Write-Warn "Skipping marionette_mcp installation (dart not found)."
}

# Graphify MCP (AST Knowledge Graph)
Write-Host "Installing graphify MCP server..."
if (Get-Command uv -ErrorAction SilentlyContinue) {
    uv tool install --force graphifyy
    if ($LASTEXITCODE -ne 0) {
        & $PythonPath -m pip install --user graphifyy
    }
} else {
    & $PythonPath -m pip install --user graphifyy
}
Add-ToolPathsToSession
Write-Success "graphify-mcp installed."

# Headroom (Context Compression MCP + Proxy)
Write-Host "Installing Headroom (headroom-ai[all])..."
if (Get-Command uv -ErrorAction SilentlyContinue) {
    uv tool install --force "headroom-ai[all]"
    if ($LASTEXITCODE -ne 0) {
        & $PythonPath -m pip install --user "headroom-ai[all]"
    }
} else {
    & $PythonPath -m pip install --user "headroom-ai[all]"
}
Add-ToolPathsToSession
Write-Success "headroom installed."

# EvolveMem MCP (Persistent Memory)
Write-Host "Configuring EvolveMem MCP server..."
$EvolveMemDir = Join-Path $env:USERPROFILE ".evolvemem"
if (-not (Test-Path $EvolveMemDir)) {
    New-Item -ItemType Directory -Path $EvolveMemDir -Force | Out-Null
}

$VenvDir = Join-Path $EvolveMemDir "venv"
if (-not (Test-Path $VenvDir)) {
    Write-Host "Creating Python virtual environment at $VenvDir..."
    & $PythonPath -m venv $VenvDir
}

$VenvPython = Join-Path $VenvDir "Scripts\python.exe"

& $VenvPython -m pip install --quiet --upgrade pip
$ReqFile = Join-Path $ScriptDir "tools\evolvemem_mcp\requirements.txt"
& $VenvPython -m pip install --quiet -r $ReqFile

$MemDbPath = Join-Path $EvolveMemDir "memories.sqlite3"
$ServerPy = Join-Path $ScriptDir "tools\evolvemem_mcp\server.py"

# Store wrapper in ~/.evolvemem so the cloned repo stays clean
$CmdWrapper = Join-Path $EvolveMemDir "run_evolvemem.cmd"
$WrapperContent = "@echo off`r`n`"$VenvPython`" `"$ServerPy`" --db `"$MemDbPath`" %*`r`n"
[System.IO.File]::WriteAllText($CmdWrapper, $WrapperContent, [System.Text.UTF8Encoding]::new($false))

Write-Success "EvolveMem configured with SQLite database at $MemDbPath"

# 3. Deploy Skills
Write-Step "Deploying Agent Skills..."
$SkillArgs = @("$ScriptDir\tools\install_skills.py", "--target", $Target, "--toolkit", $ScriptDir)
if ($Global) {
    $SkillArgs += "--global"
}
& $PythonPath @SkillArgs

# 4. Resolve Paths & Merge MCP Configuration (UTF-8 without BOM)
Write-Step "Resolving executable paths and generating MCP configuration files..."
$CfgArgs = @(
    "$ScriptDir\tools\configure_mcp.py",
    "--target", $Target,
    "--toolkit", $ScriptDir,
    "--evolvemem-python", $VenvPython,
    "--evolvemem-db", $MemDbPath
)
if ($HeadroomProxyUrl) {
    $CfgArgs += @("--headroom-proxy-url", $HeadroomProxyUrl)
}
if ($Global) {
    $CfgArgs += "--global"
}
& $PythonPath @CfgArgs
if ($LASTEXITCODE -ne 0) {
    Write-Err "Failed to configure MCP JSON files."
    exit $LASTEXITCODE
}

# 5. Cross-Check Everything
Write-Step "Cross-checking all requirements, paths, and MCP servers..."
$VerifyArgs = @("$ScriptDir\tools\verify_toolkit.py", "--target", $Target, "--toolkit", $ScriptDir)
if ($Global) {
    $VerifyArgs += "--global-skills"
}
& $PythonPath @VerifyArgs
$VerifyExit = $LASTEXITCODE

if ($VerifyExit -ne 0) {
    Write-Err "One or more required checks failed. Review the [FAIL] items above."
    exit $VerifyExit
}

Write-Host @"

════════════════════════════════════════════════════════════════════
🎉 Installation Complete! Flutter Agent Toolkit is Ready on Windows! 🎉
════════════════════════════════════════════════════════════════════

Optional Headroom Proxy Mode:
  Run '.\tools\headroom\start-proxy.ps1' or 'headroom wrap claude'
  for automatic transparent context compression.

Next Steps:
  1. Open $Target in VS Code, Cursor, or Antigravity.
  2. Launch your Flutter app and let your AI agent write, test, and refactor!
  3. Re-run '.\install.ps1 -Verify -Target "$Target"' anytime to cross-check.
"@ -ForegroundColor Green
