# Undo what instalar.ps1 did:
#   powershell -ExecutionPolicy Bypass -File desinstalar.ps1 [-All]
# Stops NexoControl and removes its shortcuts, Python environment and speech models.
# With -All it also deletes your NexoControl settings and data in this folder (config.json, datos\).
# It never touches Python, ffmpeg, Claude Code or the keys in %USERPROFILE%\.jarvis.
param([switch]$All)
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Here
if (Test-Path ".venv\Scripts\pythonw.exe") {
    Start-Process ".venv\Scripts\pythonw.exe" -ArgumentList "iniciar.pyw --apagar" -Wait -ErrorAction SilentlyContinue
}
foreach ($lnk in @((Join-Path ([Environment]::GetFolderPath("Programs")) "NexoControl.lnk"),
                   (Join-Path ([Environment]::GetFolderPath("Startup")) "NexoControl.lnk"),
                   (Join-Path ([Environment]::GetFolderPath("Programs")) "Nexo Control.lnk"),
                   (Join-Path ([Environment]::GetFolderPath("Startup")) "Nexo Control.lnk"))) {
    if (Test-Path $lnk) { Remove-Item $lnk -Force; Write-Host "Removed $lnk" }
}
foreach ($d in @(".venv", "modelos")) { if (Test-Path $d) { Remove-Item $d -Recurse -Force; Write-Host "Removed $d" } }
if ($All) {
    foreach ($d in @("config.json", "datos", "nexo.log", "instalar.log")) {
        if (Test-Path $d) { Remove-Item $d -Recurse -Force; Write-Host "Removed $d" }
    }
}
Write-Host "NexoControl removed. You can delete this folder now."
