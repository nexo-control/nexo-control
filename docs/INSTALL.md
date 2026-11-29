# Install NexoControl

About 5-10 minutes and 2 GB of disk (speech models and Nexo's own voice). Windows 10 or 11.

## 1. Get NexoControl
Download the code (green **Code** button on GitHub > **Download ZIP**) and unzip it where you want it to live, for
example `Documents\NexoControl`. Or, with git: `git clone https://github.com/nexo-control/nexo-control.git`.

## 2. Run the installer
In the folder, right-click **instalar.ps1** > **Run with PowerShell**. If Windows asks, allow it.

It installs only what is missing:
- Python 3.12 (from winget, or python.org if winget is not available)
- ffmpeg (needed only for voice from the phone)
- Claude Code (official installer). If you already use the Claude Code extension in VS Code, that one is used.

Then it sets up NexoControl in this folder, downloads the speech model for your language and adds **NexoControl** to
the Start menu and to the programs that start with Windows.

Options: `-Language es` or `-Language pt` for the speech model, `-NoStartup` to not start with Windows.

## 3. Sign in to Claude
NexoControl uses your own Claude subscription through Claude Code. If you are not signed in yet, the installer opens a
window: type `/login` and sign in with your Claude account. You only do this once.

## 4. First setup
NexoControl opens in your browser with a short setup: language, your name, the wake word, your city (for the weather)
and your folders. Then say "Nexo" and what you want, press **Ctrl+F12**, or type.

## Optional
- **Phone**: the phone app reaches your PC through a small server of your own, at home or away. Rent the cheapest
  Linux server (VPS) with Debian or Ubuntu from any provider (about $4-5 a month) and run, once: `.venv\Scripts\python herramientas\preparar_vps.py <server IP>`. Type the server password
  when asked. It installs Caddy with free HTTPS at `https://nexo.<your-ip>.sslip.io` (no domain to buy) and a locked-down
  `nexo` user that can only open the tunnel to your PC. Then restart NexoControl and link the phone again.
- **Better speech recognition (free)**: get a free key at console.groq.com, save it as `GROQ_API_KEY` in
  `%USERPROFILE%\.jarvis\apis.env` and set `"transcripcion": "groq"` in `config.json`. Your voice is then transcribed
  by Groq's large Whisper model (faster and more accurate; the audio leaves your PC). Without internet it falls back to
  the local model.
- **Gmail**: give it a Google app password in the setup (not your normal password).
- **AI images and videos**: put your API keys in `%USERPROFILE%\.jarvis\apis.env` (KIE, Higgsfield, Runway, fal.ai).

If something doesn't work, see [When something doesn't work](TROUBLESHOOTING.md).

## Uninstall
Right-click **desinstalar.ps1** > **Run with PowerShell**. It stops NexoControl and removes its shortcuts, Python
environment and speech models. Add `-All` to also delete your settings. Python, ffmpeg and Claude Code stay installed.

---

# Instalar NexoControl (español)

Unos 5-10 minutos y 2 GB de disco (modelos de voz y la voz propia de Nexo). Windows 10 u 11.

1. **Descarga** el código (botón verde **Code** en GitHub > **Download ZIP**) y descomprímelo donde quieras.
2. **Instala**: en la carpeta, clic derecho en **instalar.ps1** > **Ejecutar con PowerShell**. Instala solo lo que
   falte (Python 3.12, ffmpeg, Claude Code), prepara NexoControl, baja el modelo de voz y crea el acceso directo.
   Para español: `-Language es`.
3. **Entra en Claude**: si no tenías sesión, se abre una ventana: escribe `/login` y entra con tu cuenta de Claude.
4. **Configura**: NexoControl se abre en el navegador con un asistente corto. Después di «Nexo» y lo que quieras,
   pulsa **Ctrl+F12** o escribe.

Si algo no funciona: [Cuando algo no funciona](TROUBLESHOOTING.md#cuando-algo-no-funciona).

Desinstalar: clic derecho en **desinstalar.ps1** > **Ejecutar con PowerShell** (`-All` borra también tu configuración).
