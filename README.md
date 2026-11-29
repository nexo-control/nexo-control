# NexoControl

**Talk to your Windows PC. Claude does the rest.**

Website: [getnexocontrol.com](https://getnexocontrol.com) · Contact: hola@getnexocontrol.com

NexoControl is a voice assistant for Windows that runs on your own computer and uses your own Claude subscription
(through Claude Code). Ask it something about your PC and it answers instantly; ask anything else and Claude does it:
open programs and files, search the web, read your Gmail, set timers, or drive any app with the mouse and keyboard.

![NexoControl on the PC: the core, live system data and a real conversation](docs/img/hud.png)

> **Status: early preview.** It works every day on the developer's PC and the installer is tested on a clean copy.
> Expect rough edges.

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
  notification when a long task is done. Needs your own small server for access from outside your home.
- **Remote desktop from any browser** and **screen sharing to an Android TV** (optional).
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

Download the code (or `git clone`), then right-click **instalar.ps1** > **Run with PowerShell**. It installs only what is
missing (Python 3.12, ffmpeg, Claude Code), sets everything up inside the folder, downloads the speech model and adds a
Start menu shortcut. Full guide, in English and Spanish: [docs/INSTALL.md](docs/INSTALL.md). Uninstall with
**desinstalar.ps1**.

The first time, your browser opens the setup page: language, your name, the wake word, your city (for the weather)
and your folders. Everything can be changed later.

![First-run setup](docs/img/setup.png)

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
