# NexoControl installer for Windows 10/11.
#
#   Right-click > "Run with PowerShell", or:
#   powershell -ExecutionPolicy Bypass -File instalar.ps1 [-Language en|es|pt] [-NoStartup] [-NoLaunch] [-NoShortcuts]
#
# It installs only what is missing (Python 3.12, ffmpeg, Claude Code), sets up NexoControl inside this folder,
# downloads the speech model for your language, and creates a Start menu shortcut. Undo with desinstalar.ps1.
param(
    [ValidateSet("en", "es", "pt")] [string]$Language = "en",
    [switch]$NoStartup,
    [switch]$NoLaunch,
    [switch]$NoShortcuts   # for tests: touch nothing outside this folder
)
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
$Log = Join-Path $Here "instalar.log"
Start-Transcript -Path $Log -Append | Out-Null

function Step($text) { Write-Host ""; Write-Host "== $text" -ForegroundColor Cyan }
function Ok($text) { Write-Host "   OK  $text" -ForegroundColor Green }
function Warn($text) { Write-Host "   !!  $text" -ForegroundColor Yellow }
function Have($cmd) { return [bool](Get-Command $cmd -ErrorAction SilentlyContinue) }
function Refresh-Path {
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "User") + ";" + [Environment]::GetEnvironmentVariable("Path", "Machine")
    $local = Join-Path $env:USERPROFILE ".local\bin"
    if (Test-Path $local) { $env:Path = "$local;$env:Path" }
}
function Winget-Install($id) {
    if (-not (Have "winget")) { return $false }
    winget install -e --id $id --scope user --silent --accept-package-agreements --accept-source-agreements | Out-Null
    Refresh-Path
    return $true
}

try {
    Step "Windows"
    $ver = [Environment]::OSVersion.Version
    if ($ver.Major -lt 10) { throw "NexoControl needs Windows 10 or 11." }
    Ok "Windows $($ver.Major).$($ver.Build)"

    Step "Python 3.12"
    $py = $null
    try { & py -3.12 -c "import sys" 2>$null; if ($LASTEXITCODE -eq 0) { $py = "py" } } catch {}
    if (-not $py) {
        Write-Host "   Installing Python 3.12…"
        if (-not (Winget-Install "Python.Python.3.12")) {
            $exe = Join-Path $env:TEMP "python-3.12.10-amd64.exe"
            Invoke-WebRequest "https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe" -OutFile $exe
            Start-Process $exe -ArgumentList "/quiet InstallAllUsers=0 Include_launcher=1 PrependPath=0" -Wait
            Refresh-Path
        }
        & py -3.12 -c "import sys" 2>$null
        if ($LASTEXITCODE -ne 0) { throw "Python 3.12 could not be installed. Install it from python.org and run this again." }
    }
    Ok (& py -3.12 --version)

    Step "ffmpeg (audio from the phone)"
    if (-not (Have "ffmpeg")) {
        Write-Host "   Installing ffmpeg…"
        if (-not (Winget-Install "Gyan.FFmpeg")) { Warn "ffmpeg not installed: the PC works, but voice from the phone needs it." }
    }
    if (Have "ffmpeg") { Ok "ffmpeg found" }

    Step "Claude Code"
    Refresh-Path
    # Also valid: the claude.exe that comes with the Claude Code extension for VS Code (NexoControl finds it too)
    $vsClaude = Get-ChildItem (Join-Path $env:USERPROFILE ".vscode\extensions") -Filter "claude.exe" -Recurse -Depth 4 `
        -ErrorAction SilentlyContinue | Where-Object { $_.FullName -like "*anthropic.claude-code-*" } | Select-Object -First 1
    if (-not (Have "claude") -and -not $vsClaude) {
        Write-Host "   Installing Claude Code (official installer)…"
        Invoke-RestMethod https://claude.ai/install.ps1 | Invoke-Expression
        Refresh-Path
    }
    if (-not (Have "claude") -and -not $vsClaude) { throw "Claude Code could not be installed. See https://claude.com/claude-code and run this again." }
    Ok ("Claude Code found" + $(if ($vsClaude -and -not (Have "claude")) { " (VS Code extension)" } else { "" }))
    $loggedIn = Test-Path (Join-Path $env:USERPROFILE ".claude\.credentials.json")

    Step "NexoControl"
    Set-Location $Here
    if (-not (Test-Path ".venv\Scripts\python.exe")) { & py -3.12 -m venv .venv }
    & .venv\Scripts\python.exe -m pip install --quiet --upgrade pip
    & .venv\Scripts\python.exe -m pip install --quiet -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw "Installing the Python packages failed (see instalar.log)." }
    Ok "Python packages installed"

    Step "Speech model ($Language)"
    & .venv\Scripts\python.exe herramientas\descargar_modelos.py $Language
    if ($LASTEXITCODE -ne 0) { throw "The speech model could not be downloaded (check the internet connection)." }
    Ok "Speech model ready"

    $pyw = Join-Path $Here ".venv\Scripts\pythonw.exe"
    if (-not $NoShortcuts) {
    Step "Shortcuts"
    $shell = New-Object -ComObject WScript.Shell
    $start = Join-Path ([Environment]::GetFolderPath("Programs")) "NexoControl.lnk"
    $s = $shell.CreateShortcut($start)
    $s.TargetPath = $pyw; $s.Arguments = "`"$(Join-Path $Here 'iniciar.pyw')`""; $s.WorkingDirectory = $Here
    $s.IconLocation = (Join-Path $Here "web\nexo.ico"); $s.Description = "NexoControl"; $s.Save()
    Ok "Start menu: NexoControl"
    if (-not $NoStartup) {
        $auto = Join-Path ([Environment]::GetFolderPath("Startup")) "NexoControl.lnk"
        Copy-Item $start $auto -Force
        Ok "Starts with Windows (remove it with desinstalar.ps1 or from the Startup folder)"
    }
    }

    Step "Done"
    if (-not $loggedIn) {
        Warn "Claude Code is not signed in yet. A window will open: type /login and sign in with your Claude account."
        Start-Process "cmd.exe" -ArgumentList "/k claude"
    }
    if (-not $NoLaunch) {
        Start-Process $pyw -ArgumentList "`"$(Join-Path $Here 'iniciar.pyw')`"" -WorkingDirectory $Here
        Ok "NexoControl is starting: the setup page opens in your browser."
    }
    Write-Host ""
    Write-Host "   If NexoControl is useful to you, a star on GitHub helps other people find it:"
    Write-Host "   https://github.com/nexo-control/nexo-control" -ForegroundColor Cyan
    exit 0
}
catch {
    Write-Host ""
    Write-Host "   ERROR  $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "   Details in $Log"
    exit 1
}
finally {
    Stop-Transcript | Out-Null
}
