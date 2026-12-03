# NexoControl installer for Windows 10/11.
#
#   Right-click > "Run with PowerShell", or:
#   powershell -ExecutionPolicy Bypass -File instalar.ps1 [-Language en|es|pt] [-NoStartup] [-NoLaunch] [-NoShortcuts]
#
# First it asks for the language (English, Español, Português; without -Language). Then it installs only what is missing
# (Python 3.12, ffmpeg, Claude Code), sets up NexoControl inside this folder, downloads the speech model for that
# language and creates a Start menu shortcut. Undo with desinstalar.ps1.
param(
    [ValidateSet("", "en", "es", "pt")] [string]$Language = "",
    [switch]$NoStartup,
    [switch]$NoLaunch,
    [switch]$NoShortcuts,  # for tests: touch nothing outside this folder
    [switch]$NoLogin       # the NexoControl setup app already signed in to Claude: no console window
)
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
$Log = Join-Path $Here "instalar.log"
Start-Transcript -Path $Log -Append | Out-Null

# ----- language: a small window with the three options, the one of Windows already selected -----
function Choose-Language {
    $windows = (Get-UICulture).TwoLetterISOLanguageName
    $default = if (@("en", "es", "pt") -contains $windows) { $windows } else { "en" }
    try {
        Add-Type -AssemblyName System.Windows.Forms, System.Drawing
        [System.Windows.Forms.Application]::EnableVisualStyles()
        $f = New-Object System.Windows.Forms.Form
        $f.Text = "NexoControl"; $f.StartPosition = "CenterScreen"; $f.FormBorderStyle = "FixedDialog"
        $f.MaximizeBox = $false; $f.MinimizeBox = $false; $f.TopMost = $true
        $f.ClientSize = New-Object System.Drawing.Size(340, 250); $f.Font = New-Object System.Drawing.Font("Segoe UI", 10)
        $l = New-Object System.Windows.Forms.Label
        $l.Text = "Language  ·  Idioma"; $l.AutoSize = $true; $l.Location = New-Object System.Drawing.Point(24, 18)
        $l.Font = New-Object System.Drawing.Font("Segoe UI", 12, [System.Drawing.FontStyle]::Bold)
        $f.Controls.Add($l)
        $y = 60
        foreach ($op in @(@("en", "English"), @("es", "Español"), @("pt", "Português"))) {
            $b = New-Object System.Windows.Forms.Button
            $b.Text = $op[1]; $b.Tag = $op[0]; $b.Size = New-Object System.Drawing.Size(292, 46)
            $b.Location = New-Object System.Drawing.Point(24, $y); $y += 58
            $b.Add_Click({ $f.Tag = $this.Tag; $f.Close() })
            $f.Controls.Add($b)
            if ($op[0] -eq $default) { $f.AcceptButton = $b; $f.ActiveControl = $b }
        }
        [void]$f.ShowDialog()
        if ($f.Tag) { return [string]$f.Tag }
    } catch { }
    return $default   # no window possible (or closed): the language of Windows
}
if (-not $Language) { $Language = Choose-Language }

$M = @{
    en = @{
        win10 = "NexoControl needs Windows 10 or 11."; installing = "Installing"
        py_fail = "Python 3.12 could not be installed. Install it from python.org and run this again."
        ffmpeg = "ffmpeg (audio from the phone)"; ffmpeg_warn = "ffmpeg not installed: the PC works, but voice from the phone needs it."
        ffmpeg_ok = "ffmpeg found"; claude_fail = "Claude Code could not be installed. See https://claude.com/claude-code and run this again."
        claude_ok = "Claude Code found"; claude_vs = " (VS Code extension)"
        pip_fail = "Installing the Python packages failed (see instalar.log)."; pip_ok = "Python packages installed"
        model = "Speech model"; model_fail = "The speech model could not be downloaded (check the internet connection)."
        model_ok = "Speech model ready"; shortcuts = "Shortcuts"; start_menu = "Start menu: NexoControl"
        startup = "Starts with Windows, hidden in the system tray (remove it with desinstalar.ps1 or from the Startup folder)"
        done = "Done"; login = "Claude Code is not signed in yet. A window will open: type /login and sign in with your Claude account."
        launching = "NexoControl is starting: the setup page opens in your browser."
        star = "If NexoControl is useful to you, a star on GitHub helps other people find it:"
        error = "ERROR"; details = "Details in"; language = "Language"
    }
    es = @{
        win10 = "NexoControl necesita Windows 10 u 11."; installing = "Instalando"
        py_fail = "No se pudo instalar Python 3.12. Instálalo desde python.org y vuelve a ejecutar esto."
        ffmpeg = "ffmpeg (audio del móvil)"; ffmpeg_warn = "ffmpeg no está instalado: el PC funciona, pero la voz desde el móvil lo necesita."
        ffmpeg_ok = "ffmpeg encontrado"; claude_fail = "No se pudo instalar Claude Code. Mira https://claude.com/claude-code y vuelve a ejecutar esto."
        claude_ok = "Claude Code encontrado"; claude_vs = " (extensión de VS Code)"
        pip_fail = "Falló la instalación de los paquetes de Python (mira instalar.log)."; pip_ok = "Paquetes de Python instalados"
        model = "Modelo de voz"; model_fail = "No se pudo descargar el modelo de voz (revisa la conexión a internet)."
        model_ok = "Modelo de voz listo"; shortcuts = "Accesos directos"; start_menu = "Menú Inicio: NexoControl"
        startup = "Arranca con Windows, escondido en los iconos ocultos (se quita con desinstalar.ps1 o desde la carpeta Inicio)"
        done = "Terminado"; login = "Claude Code aún no tiene la sesión iniciada. Se abrirá una ventana: escribe /login y entra con tu cuenta de Claude."
        launching = "NexoControl está arrancando: la página de configuración se abre en tu navegador."
        star = "Si NexoControl te resulta útil, una estrella en GitHub ayuda a que otras personas lo encuentren:"
        error = "ERROR"; details = "Detalles en"; language = "Idioma"
    }
    pt = @{
        win10 = "O NexoControl precisa do Windows 10 ou 11."; installing = "Instalando"
        py_fail = "Não foi possível instalar o Python 3.12. Instale pelo python.org e rode isto de novo."
        ffmpeg = "ffmpeg (áudio do celular)"; ffmpeg_warn = "O ffmpeg não foi instalado: o PC funciona, mas a voz pelo celular precisa dele."
        ffmpeg_ok = "ffmpeg encontrado"; claude_fail = "Não foi possível instalar o Claude Code. Veja https://claude.com/claude-code e rode isto de novo."
        claude_ok = "Claude Code encontrado"; claude_vs = " (extensão do VS Code)"
        pip_fail = "A instalação dos pacotes do Python falhou (veja instalar.log)."; pip_ok = "Pacotes do Python instalados"
        model = "Modelo de voz"; model_fail = "Não foi possível baixar o modelo de voz (confira a conexão com a internet)."
        model_ok = "Modelo de voz pronto"; shortcuts = "Atalhos"; start_menu = "Menu Iniciar: NexoControl"
        startup = "Inicia com o Windows, escondido nos ícones ocultos (para tirar, use desinstalar.ps1 ou a pasta Inicializar)"
        done = "Pronto"; login = "O Claude Code ainda não está conectado. Vai abrir uma janela: digite /login e entre com sua conta do Claude."
        launching = "O NexoControl está iniciando: a página de configuração abre no seu navegador."
        star = "Se o NexoControl for útil para você, uma estrela no GitHub ajuda outras pessoas a encontrá-lo:"
        error = "ERRO"; details = "Detalhes em"; language = "Idioma"
    }
}
$T = $M[$Language]

# $id: a fixed marker (@@id) so the setup app can follow the progress whatever the language
function Step($text, $id = "") { if ($id) { Write-Host "@@$id" }; Write-Host ""; Write-Host "== $text" -ForegroundColor Cyan }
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
    Step "$($T.language): $Language"
    # NexoControl starts in this language (instalacion.json); the setup page lets the user change it
    [IO.File]::WriteAllText((Join-Path $Here "instalacion.json"), "{`"idioma`": `"$Language`"}")
    Ok "instalacion.json"

    Step "Windows"
    $ver = [Environment]::OSVersion.Version
    if ($ver.Major -lt 10) { throw $T.win10 }
    Ok "Windows $($ver.Major).$($ver.Build)"

    Step "Python 3.12"
    $py = $null
    try { & py -3.12 -c "import sys" 2>$null; if ($LASTEXITCODE -eq 0) { $py = "py" } } catch {}
    if (-not $py) {
        Write-Host "   $($T.installing) Python 3.12…"
        if (-not (Winget-Install "Python.Python.3.12")) {
            $exe = Join-Path $env:TEMP "python-3.12.10-amd64.exe"
            Invoke-WebRequest "https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe" -OutFile $exe
            Start-Process $exe -ArgumentList "/quiet InstallAllUsers=0 Include_launcher=1 PrependPath=0" -Wait
            Refresh-Path
        }
        & py -3.12 -c "import sys" 2>$null
        if ($LASTEXITCODE -ne 0) { throw $T.py_fail }
    }
    Ok (& py -3.12 --version)

    Step $T.ffmpeg
    if (-not (Have "ffmpeg")) {
        Write-Host "   $($T.installing) ffmpeg…"
        if (-not (Winget-Install "Gyan.FFmpeg")) { Warn $T.ffmpeg_warn }
    }
    if (Have "ffmpeg") { Ok $T.ffmpeg_ok }

    Step "Claude Code"
    Refresh-Path
    # Also valid: the claude.exe that comes with the Claude Code extension for VS Code (NexoControl finds it too)
    $vsClaude = Get-ChildItem (Join-Path $env:USERPROFILE ".vscode\extensions") -Filter "claude.exe" -Recurse -Depth 4 `
        -ErrorAction SilentlyContinue | Where-Object { $_.FullName -like "*anthropic.claude-code-*" } | Select-Object -First 1
    if (-not (Have "claude") -and -not $vsClaude) {
        Write-Host "   $($T.installing) Claude Code…"
        Invoke-RestMethod https://claude.ai/install.ps1 | Invoke-Expression
        Refresh-Path
    }
    if (-not (Have "claude") -and -not $vsClaude) { throw $T.claude_fail }
    Ok ($T.claude_ok + $(if ($vsClaude -and -not (Have "claude")) { $T.claude_vs } else { "" }))
    $loggedIn = Test-Path (Join-Path $env:USERPROFILE ".claude\.credentials.json")

    Step "NexoControl" "paquetes"
    Set-Location $Here
    if (-not (Test-Path ".venv\Scripts\python.exe")) { & py -3.12 -m venv .venv }
    & .venv\Scripts\python.exe -m pip install --quiet --upgrade pip
    & .venv\Scripts\python.exe -m pip install --quiet -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw $T.pip_fail }
    Ok $T.pip_ok

    Step "$($T.model) ($Language)" "voz"
    & .venv\Scripts\python.exe herramientas\descargar_modelos.py $Language
    if ($LASTEXITCODE -ne 0) { throw $T.model_fail }
    Ok $T.model_ok

    $pyw = Join-Path $Here ".venv\Scripts\pythonw.exe"
    if (-not $NoShortcuts) {
    Step $T.shortcuts "accesos"
    $shell = New-Object -ComObject WScript.Shell
    $start = Join-Path ([Environment]::GetFolderPath("Programs")) "NexoControl.lnk"
    $s = $shell.CreateShortcut($start)
    $s.TargetPath = $pyw; $s.Arguments = "`"$(Join-Path $Here 'iniciar.pyw')`""; $s.WorkingDirectory = $Here
    $s.IconLocation = (Join-Path $Here "web\nexo.ico"); $s.Description = "NexoControl"; $s.Save()
    Ok $T.start_menu
    if (-not $NoStartup) {
        $auto = Join-Path ([Environment]::GetFolderPath("Startup")) "NexoControl.lnk"
        $a = $shell.CreateShortcut($auto)
        $a.TargetPath = $pyw; $a.Arguments = "`"$(Join-Path $Here 'iniciar.pyw')`" --oculto"; $a.WorkingDirectory = $Here
        $a.IconLocation = (Join-Path $Here "web\nexo.ico"); $a.Description = "NexoControl"; $a.Save()
        Ok $T.startup
    }
    }

    Step $T.done "terminado"
    if (-not $loggedIn -and -not $NoLogin) {
        Warn $T.login
        Start-Process "cmd.exe" -ArgumentList "/k claude"
    }
    if (-not $NoLaunch) {
        Start-Process $pyw -ArgumentList "`"$(Join-Path $Here 'iniciar.pyw')`"" -WorkingDirectory $Here
        Ok $T.launching
    }
    Write-Host ""
    Write-Host "   $($T.star)"
    Write-Host "   https://github.com/nexo-control/nexo-control" -ForegroundColor Cyan
    exit 0
}
catch {
    Write-Host ""
    Write-Host "   $($T.error)  $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "   $($T.details) $Log"
    exit 1
}
finally {
    Stop-Transcript | Out-Null
}
