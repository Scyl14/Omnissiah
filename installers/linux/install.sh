#!/usr/bin/env bash
# Agentic Host Scanner - Linux Installer
# Run with sudo

set -e

INSTALL_DIR="/opt/agentic-host-scanner"
TOOLS_DIR="$INSTALL_DIR/tools"
PYTHON_DIR="$INSTALL_DIR/python"

echo "Agentic Host Scanner - Linux setup starting..."

# 1. System packages
if command -v apt-get >/dev/null; then
    apt-get update
    apt-get install -y curl wget python3 python3-pip python3-venv git
elif command -v dnf >/dev/null; then
    dnf install -y curl wget python3 python3-pip git
fi

# 2. Application directory
mkdir -p "$INSTALL_DIR" "$TOOLS_DIR"

# 3. Clone repo (placeholder)
echo "Setting up application files..."
# TODO: git clone or download release into $INSTALL_DIR

# 4. Python venv + dependencies
if [ ! -d "$INSTALL_DIR/venv" ]; then
    python3 -m venv "$INSTALL_DIR/venv"
fi
"$INSTALL_DIR/venv/bin/pip" install -r "$INSTALL_DIR/requirements.txt"

# 5. Ollama
echo "Checking Ollama..."
# TODO: install Ollama if missing and pull model

# 6. Tools
echo "Tool download placeholders (ClamAV / YARA / OSQuery) will be implemented here."

# 7. Systemd service (user or system)
echo "Configuring persistence..."
# TODO: create systemd unit for the tray app

echo "Setup completed."
