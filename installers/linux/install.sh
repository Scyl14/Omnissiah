#!/usr/bin/env bash
# Agentic Host Scanner - Linux Installer
# Run with sudo

set -e

INSTALL_DIR="/opt/agentic-host-scanner"
TOOLS_DIR="$INSTALL_DIR/tools"

echo "Agentic Host Scanner - Linux setup starting..."

# 1. System packages
if command -v apt-get >/dev/null; then
    apt-get update
    apt-get install -y curl wget python3 python3-pip python3-venv git clamav clamav-daemon yara osquery
elif command -v dnf >/dev/null; then
    dnf install -y curl wget python3 python3-pip git clamav yara osquery
fi

# 2. Application directory
mkdir -p "$INSTALL_DIR" "$TOOLS_DIR"

# 3. Application files
echo "Setting up application files..."
# TODO: git clone or download release

# 4. Python venv + dependencies
if [ ! -d "$INSTALL_DIR/venv" ]; then
    python3 -m venv "$INSTALL_DIR/venv"
fi
"$INSTALL_DIR/venv/bin/pip" install -r "$INSTALL_DIR/requirements.txt"

# 5. Ollama
if ! command -v ollama >/dev/null; then
    echo "Installing Ollama..."
    curl -fsSL https://ollama.com/install.sh | sh
fi
# Pull default model
ollama pull qwen2.5:1.5b || true

# 6. Tools (already installed via package manager above)
echo "Tools installed via system packages (ClamAV, YARA, OSQuery)."

# 7. Systemd
echo "Configuring persistence..."
# TODO: create systemd unit

echo "Setup completed."
