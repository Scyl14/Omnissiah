# Agentic Host Scanner

Lightweight, fully local AI-powered antivirus / forensic scanner for Windows and Linux.

The goal is a simple installer that the user runs with administrative privileges. It then automatically:

- Downloads and installs a portable Python runtime (if not already present)
- Downloads and installs the required open-source detection tools (ClamAV, YARA, OSQuery)
- Downloads a small local LLM model (via Ollama)
- Sets up persistent background scanning
- Provides a desktop app with system tray icon, on-screen alerts, whitelist management, and approval-based cleanup actions

## Core Principles

- **Fully local** — no cloud dependency for scanning or analysis
- **Minimal resource usage** — small models (1.5B–3B), on-demand loading, scoped scans
- **User in control** — AI proposes actions; user approves or rejects (with optional auto mode in settings)
- **Cross-platform** — Windows + Linux with platform-specific detection adaptations
- **Open-source stack** — ClamAV + YARA + OSQuery + local LLM
- **Zero external dependencies** — the installer brings its own Python runtime

## Installer Strategy

The installer is a single script (PowerShell on Windows, Bash on Linux) that the user runs with administrative privileges. It handles everything automatically:

1. Sets up the application directory
2. Downloads / places the application binary
3. Downloads Ollama and pulls a small local model (`qwen2.5:1.5b`)
4. Configures detection tools (system packages on Linux, portable folders on Windows)
5. Sets up persistence (Scheduled Task on Windows, systemd service on Linux)
6. Starts the application

Zimmerman tools are **not** included in the installer. They are downloaded on-demand only when the user activates the Full Aggressive Scan feature from the tray menu.

## Planned Features

- Periodic and on-demand scans of critical paths
- Local AI triage of findings (using whitelist context)
- System tray app with antivirus-style alerts
- Whitelist management
- "Action Pending" flow for cleanup (delete/quarantine) with user approval
- Scan history (last 10 results retained)
- Settings for automatic vs manual cleanup
- **Full Aggressive Scan** (Windows, on-demand only)

## Full Aggressive Scan (Windows)

Feature opzionale e manuale, attivabile dall’utente.

- Nel menu del tray: **"Attiva Full Aggressive Scan"** → scarica on-demand i tool di Eric Zimmerman.
- Una volta scaricati, si sblocca la voce **"Full Aggressive Scan"**.
- Lo scan normale resta sempre leggero (solo ClamAV + YARA + OSQuery).
- Il Full Aggressive Scan aggiunge i parser forensi di Zimmerman.

### Tool Zimmerman inclusi

- PECmd (Prefetch)
- AmcacheParser
- AppCompatCacheParser (Shimcache)
- SBECmd (ShellBags)
- JLECmd (JumpLists)

## LLM Response States

Dopo ogni scan l’LLM risponde con uno di questi 3 stati:

1. **No threats Found** — summary esattamente "No threats Found". Nessuna azione.
2. **Suspicious Behaviour** — segnala file/processi sospetti all’attenzione dell’utente, ma **non** propone azioni di eradication.
3. **Malicious Activity** — l’LLM è sicuro. Segnala la minaccia e propone azioni di eradication (Action Pending).

## Settings

Settings are stored in `~/.agentic-host-scanner/settings.json`.

- `auto_approve` (bool): if `true`, malicious actions are executed immediately without user confirmation.

## Packaging

Simple PyInstaller scripts are available in the `packaging/` folder:

- Windows: `packaging/build_windows.ps1` → `dist/AgenticHostScanner.exe`
- Linux: `packaging/build_linux.sh` → `dist/AgenticHostScanner`

## Architecture Overview

- **Detection layer**: ClamAV, YARA, OSQuery (+ Zimmerman suite on-demand per Full Aggressive Scan)
- **AI layer**: Small local model via Ollama
- **App layer**: Cross-platform desktop app (Python + system tray + Tkinter windows)
- **Installers**: Self-contained setup that downloads Ollama, configures tools, and sets up persistence

## Status

Core + full UI + real scanners + action execution + settings + Zimmerman downloader + packaging + complete installers:
- SQLite schema + Database manager (whitelist, last 10 scans, Action Pending)
- Real scanner wrappers: ClamAV, YARA, OSQuery (+ Zimmerman skeleton)
- AI agent orchestrator with real Ollama integration, 3 clear response states, and auto-approve support
- System tray app with notifications, Action Pending, color-coded History, Whitelist window, and on-demand Zimmerman download
- Action Executor (delete / quarantine / kill_process)
- Settings manager (`auto_approve`)
- **Complete installers** (Windows Scheduled Task + Linux systemd service + Ollama setup)
- Packaging scripts (PyInstaller for Windows and Linux)
- Prompt template, configuration, requirements

Next: finalize tool download URLs and publish first release.

## License

MIT (to be added)