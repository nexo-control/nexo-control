# NexoControl

**Control VS Code from your phone, from anywhere.** Give VS Code on your Windows PC a task by voice or text and watch it
code live while you're out. Plus a personal AI agent for your errands, and your PC on the TV. Free and open source.

[![License: MIT](https://img.shields.io/badge/license-MIT-7FE7F2)](LICENSE) ![Windows 10 and 11](https://img.shields.io/badge/Windows-10%20%7C%2011-06141B)
![Languages](https://img.shields.io/badge/voice-EN%20%C2%B7%20ES%20%C2%B7%20PT-7FE7F2) ![Version 1.0.0](https://img.shields.io/badge/version-1.0.0-7FE7F2)

**[Download the installer for Windows](https://getnexocontrol.com/descargar/InstalarNexoControl.exe)** (Windows 10 and 11).
If something breaks, [open an issue](https://github.com/nexo-control/nexo-control/issues) or write to hola@getnexocontrol.com.

![NexoControl: your Windows PC, by voice, from anywhere](docs/img/banner.jpg)

https://github.com/user-attachments/assets/862ed82d-d7eb-41d0-b6f7-8256d4d1feab

<sub>Voice: ElevenLabs.</sub>

If NexoControl is useful to you, **a ⭐ star helps other people find it.**

Website: [getnexocontrol.com](https://getnexocontrol.com) · Contact: hola@getnexocontrol.com · X: [@getnexocontrol](https://x.com/getnexocontrol)

**In short:** a voice assistant for Windows that runs on your own computer. From your phone you get two tabs: **VS Code**,
to give coding tasks to VS Code on your PC and watch it work, and **Nexo**, a personal AI agent that does everything else
(WhatsApp, email, sign-ups, research, shopping lists) in the background. You can also see your PC's temperatures and how
much of your Claude plan is left, control several PCs from the same phone, and use the phone as a trackpad and keyboard
while your PC shows on the TV.

NexoControl is a voice assistant for Windows that runs on your own computer and uses your own Claude subscription
(through Claude Code). Ask it something about your PC and it answers instantly; ask anything else and Claude does it:
open programs and files, search the web, read your Gmail, set timers, or drive any app with the mouse and keyboard.

![NexoControl on the PC: the core, live system data and a real conversation](docs/img/hud.png)

## What it does

- **Voice or text, in English, Spanish or Portuguese.** Say "Nexo" and what you want, press the hotkey, or type.
  Speech recognition runs locally (faster-whisper and Vosk), and so does its voice (Kokoro, Apache 2.0).
- **Instant answers** about your computer (memory, disks, temperatures), the time, the date and the local weather
  (Open-Meteo, no account or key), without waiting for Claude.
- **Everything else goes to Claude** through Claude Code, with clear rules: it asks before deleting anything, spending
  money or sending messages.
- **Moves fast in any program**: a quick screen view (about half a second), one-step actions, and waits that watch the
  screen instead of fixed delays. WhatsApp Desktop messages go out in a couple of seconds.
- **Phone app** (optional): talk to it from your phone, see the screen and use the phone as a trackpad, get a
  notification when a long task is done. The phone always connects through a small server, even on your home
  Wi-Fi: your own Debian or Ubuntu VPS (free [setup script](herramientas/preparar_vps.py) in this repository)
  or [NexoControl Pro](https://getnexocontrol.com/pro.html), with nothing to set up.
- **Remote desktop from any browser** (through the same server as the phone app) and **screen sharing to an
  Android TV** (optional).
- **Gmail, timers, alarms, reminders and lists.**
- **AI images and videos** with the cheapest good model first, switching to the next service by itself when one runs
  out of credits. It always tells you the cost and waits for your yes before spending.

## Requirements

- Windows 10 or 11.
- Python 3.12.
- [Claude Code](https://claude.com/claude-code), unmodified, signed in with your own Claude subscription or your own
  Anthropic API key. NexoControl runs it in the background (`claude -p`) and never reads, stores or uses your Claude
  credentials: you sign in through Anthropic's own flow.
- [ffmpeg](https://ffmpeg.org) in the PATH (for audio from the phone).
- A microphone (optional: you can also type, or talk from the phone).

## Install

**The easy way:** download [InstalarNexoControl.exe](https://getnexocontrol.com/descargar/InstalarNexoControl.exe) and
open it. It talks you through every step in English, Spanish or Portuguese, checks what your PC already has, installs
only what is missing and backs up your VS Code first, so you can go back if you change your mind. Windows may say the
publisher is unknown: click **More info** and then **Run anyway**.

**From the source:** download the code (or `git clone`), then right-click **instalar.ps1** > **Run with PowerShell**. It installs only what is
missing (Python 3.12, ffmpeg, Claude Code), sets everything up inside the folder, downloads the speech model and adds a
Start menu shortcut. Full guide, in English and Spanish: [docs/INSTALL.md](docs/INSTALL.md). Uninstall with
**desinstalar.ps1**.

The first time, your browser opens the setup page: language, your name, the wake word, your city (for the weather)
and your folders. Everything can be changed later.

![First-run setup](docs/img/setup.png)

## Code signing policy

Free code signing provided by [SignPath.io](https://signpath.io), certificate by [SignPath Foundation](https://signpath.org).

Status: the application to the SignPath Foundation programme is under review. Until it is accepted, the installer is not
signed yet and Windows SmartScreen may show a warning.

- Only the installer built from this repository by GitHub Actions, from a tagged release, is sent for signing.
- Committers and reviewers: [members of the nexo-control organisation](https://github.com/orgs/nexo-control/people).
- Approvers: [owners of the nexo-control organisation](https://github.com/orgs/nexo-control/people). Every signing request is approved by hand.
- Everyone with access to the repository or to signing uses multi-factor authentication.

Privacy: apart from what it needs to do what you ask, the program sends our server an anonymous status message and
error reports, never your conversations, files or voice. Both can be turned off while installing and in the program. Details: [privacy policy](https://getnexocontrol.com/privacy.html). Full page:
[getnexocontrol.com/code-signing.html](https://getnexocontrol.com/code-signing.html).

## Privacy

- It runs on your PC. Your voice is transcribed locally.
- What you ask Claude goes to Anthropic through your own Claude Code account, as when you use Claude Code yourself.
- Keys and personal data live in `%USERPROFILE%\.jarvis\`, outside the project. If you contribute, install
  `herramientas/revisar_secretos.py` as a git pre-commit hook: it blocks anything that looks like a secret.

## Project layout

| Folder | What is inside |
|---|---|
| `nexo/` | The assistant: server, brain (Claude Code), ears, voice, phone, screen, Gmail, generators |
| `web/` | PC screen, phone app, remote desktop, TV page, setup page (texts in `web/textos.js`) |
| `instrucciones.md` | The instructions template Claude follows (filled in for each installation) |
| `herramientas/` | Model download, key saving and the secret checker |
| `tests/` | Tests: `.venv\Scripts\python -m pip install -r requirements-dev.txt`, then `.venv\Scripts\python -m pytest -q` |

## License

NexoControl is an independent project, not affiliated with or endorsed by Anthropic. It runs Claude Code; Claude and
Claude Code are trademarks of Anthropic.

[MIT](LICENSE). Music, fonts and other third-party pieces keep their own licenses (see `demo/LICENCIAS.md`).
