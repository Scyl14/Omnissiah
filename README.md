# Agentic Host Scanner

Lightweight, fully local AI-powered antivirus / forensic scanner for Windows and Linux.

The goal is a simple installer that the user runs with administrative privileges. It then automatically:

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

## Planned Features

- Periodic and on-demand scans of critical paths
- Local AI triage of findings (using whitelist context)
- System tray app with antivirus-style alerts
- Whitelist management
- "Action Pending" flow for cleanup (delete/quarantine) with user approval
- Scan history (last 10 results retained)
- Settings for automatic vs manual cleanup

## Architecture Overview

- **Detection layer**: ClamAV, YARA, OSQuery
- **AI layer**: Small local model via Ollama (tool-calling capable)
- **App layer**: Cross-platform desktop app (Tauri or Python + system tray)
- **Installers**: Self-contained setup that downloads dependencies and configures persistence

## Status

Early stage — repository initialized. Core design and architecture defined. Implementation starting next.

## License

MIT (to be added)