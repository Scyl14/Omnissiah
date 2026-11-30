# Omnissiah

Lightweight, fully local AI-powered host scanner for Windows and Linux.

A simple installer that the user runs with administrative privileges. It then automatically:

- Sets up Ollama and pulls a small local model
- Configures open-source detection tools (ClamAV, YARA, OSQuery)
- Installs the tray application with persistence
- Provides on-screen alerts, whitelist management, and approval-based cleanup

## Core Principles

- Fully local — no cloud dependency
- Minimal resource usage — small models, on-demand loading, low-priority scans
- User in control — AI proposes actions; user approves or rejects (optional auto mode)
- Cross-platform — Windows + Linux
- Open-source stack

## Features

- **Full system scan by default** (entire drive, low priority)
- Periodic and on-demand scans
- **Automatic scan on download** (watches Downloads folder + optional extra folders)
- Local AI triage with 3 clear states:
  1. **No threats Found**
  2. **Suspicious Behaviour** (attention only, no eradication)
  3. **Malicious Activity** (proposes cleanup actions)
- System tray app with notifications
- Action Pending flow (approve/reject or auto-execute)
- Whitelist management
- Scan history (last 10 results, color-coded)
- Full Aggressive Scan (Windows, on-demand Zimmerman tools)
- **Desktop Pet** (Windows only) — servoskull overlay that shows notifications

## Full System Scan

By default every scan covers the entire system drive (`C:\` on Windows, `/` on Linux).

- Process priority is lowered so the PC remains usable
- Some high-noise system paths are excluded (e.g. `WinSxS`, `/proc`)
- ClamAV + YARA + OSQuery run on every scan
- Zimmerman tools are used only when **Full Aggressive Scan** is explicitly requested

## Desktop Pet (Windows)

Optional transparent, borderless overlay of a servoskull.

- Always on top, no background, no window box
- Fixed in the bottom-right corner of the screen (idle animation only)
- Shows a speech balloon when notifications arrive
- Can be toggled from the tray menu (**Desktop Pet**)
- Controlled by `enable_desktop_pet` in settings

## Download Watcher

The tray application continuously monitors the user's Downloads folder.

When a new file appears:
1. Temporary download files are ignored.
2. After 20 seconds the file is checked for stability.
3. If stable, a targeted scan is triggered on that file only.

You can add extra folders from the tray menu → **Watched Folders**.

## Full Aggressive Scan (Windows)

Optional feature activated from the tray menu.

- Click **"Activate Full Aggressive Scan"** to download Zimmerman tools on demand.
- Once downloaded, **"Full Aggressive Scan"** becomes available.
- Normal scans stay focused on ClamAV + YARA + OSQuery.
- The Full Aggressive Scan also runs PECmd, AmcacheParser, AppCompatCacheParser, SBECmd and JLECmd.

## Installer

Single script (PowerShell on Windows, Bash on Linux) that:

1. Sets up the application directory
2. Downloads / places the binary
3. Installs Ollama and pulls `qwen2.5:1.5b`
4. Configures detection tools
5. Sets up persistence (Scheduled Task / systemd)
6. Starts the application

Zimmerman tools are **not** included. They are downloaded on demand.

## Uninstall

Complete removal scripts that restore the system as much as possible:

- **Windows**: `installers/windows/uninstall.ps1` (run as Administrator)
- **Linux**: `installers/linux/uninstall.sh` (run with sudo)

These scripts remove:
- Application files and user data (`~/.omnissiah`)
- Persistence (Scheduled Task / systemd service)
- Ollama (including the model)
- Detection tools (ClamAV, YARA, OSQuery) on Linux

## Settings

Stored in `~/.omnissiah/settings.json`.

- `auto_approve` (bool): if true, malicious actions are executed immediately.
- `watched_folders` (list of paths): extra folders to monitor for downloads (Downloads is always watched).
- `enable_desktop_pet` (bool): show the servoskull desktop pet (Windows).

## Packaging

PyInstaller scripts in `packaging/`:

- Windows: `packaging/build_windows.ps1`
- Linux: `packaging/build_linux.sh`

## Status

Functional prototype with:

- Real scanner wrappers (ClamAV, YARA, OSQuery, **Zimmerman**)
- Local LLM integration (Ollama) with 3 response states
- Tray app + Action Pending + Whitelist + History + Watched Folders
- **Desktop Pet** (Windows, transparent overlay, static idle)
- Action executor (delete / quarantine / kill)
- **Download watcher** (automatic scan on new files)
- **Full system scan** (low priority, entire drive)
- On-demand Zimmerman downloader + real scanner implementation
- Installers, complete uninstallers, and packaging scripts
- Findings are saved in the database

## License

MIT
