#!/usr/bin/env bash
# Agentic Host Scanner - Linux Installer (Complete)
# Run with sudo

set -e

INSTALL_DIR="/opt/agentic-host-scanner"
TOOLS_DIR="$INSTALL_DIR/tools"
APP_BIN="$INSTALL_DIR/AgenticHostScanner"
USER_HOME=$(eval echo ~${SUDO_USER:-$USER})

echo "Agentic Host Scanner - Linux setup starting..."

# 1. System packages
if command -v apt-get >/dev/null; then
    apt-get update
    apt-get install -y curl wget python3 python3-pip python3-venv git clamav clamav-daemon yara osquery
elif command -v dnf >/dev/null; then
    dnf install -y curl wget python3 python3-pip git clamav yara osquery
fi

# 2. Directories
mkdir -p "$INSTALL_DIR" "$TOOLS_DIR"

# 3. Application binary (placeholder)
if [ ! -f "$APP_BIN" ]; then
    echo "Downloading application..."
    # TODO: replace with actual GitHub release asset URL
    # wget -O "$APP_BIN" "https://github.com/Scyl14/agentic-host-scanner/releases/latest/download/AgenticHostScanner"
    # chmod +x "$APP_BIN"
    echo "[Placeholder] Copy your built AgenticHostScanner binary to $INSTALL_DIR"
fi
chmod +x "$APP_BIN" 2>/dev/null || true

# 4. Ollama
if ! command -v ollama >/dev/null; then
    echo "Installing Ollama..."
    curl -fsSL https://ollama.com/install.sh | sh
fi
# Start service and pull model
systemctl enable ollama || true
systemctl start ollama || true
sleep 3
ollama pull qwen2.5:1.5b || true

# 5. Tools are installed via package manager above
echo "Detection tools installed via system packages."

# 6. Systemd user service (or system service)
echo "Configuring persistence..."
SERVICE_FILE="/etc/systemd/system/agentic-host-scanner.service"
cat > "$SERVICE_FILE" << EOF
[Unit]
Description=Agentic Host Scanner
After=network.target

[Service]
Type=simple
User=${SUDO_USER:-$USER}
ExecStart=$APP_BIN
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable agentic-host-scanner.service
systemctl start agentic-host-scanner.service || true

echo "Setup completed."
echo "Service enabled. Check status with: systemctl status agentic-host-scanner"
