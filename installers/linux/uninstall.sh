#!/usr/bin/env bash
# Omnissiah - Linux Uninstaller
# Run with sudo

set -e

INSTALL_DIR="/opt/omnissiah"
APP_DIR="$HOME/.omnissiah"
SERVICE_NAME="omnissiah"

echo "Uninstalling Omnissiah..."

# 1. Stop and disable systemd service
echo "Removing systemd service..."
systemctl stop "$SERVICE_NAME" 2>/dev/null || true
systemctl disable "$SERVICE_NAME" 2>/dev/null || true
rm -f "/etc/systemd/system/${SERVICE_NAME}.service"
systemctl daemon-reload

# 2. Remove application directory
if [ -d "$INSTALL_DIR" ]; then
    echo "Removing application files..."
    rm -rf "$INSTALL_DIR"
fi

# 3. Remove user data
if [ -d "$APP_DIR" ]; then
    echo "Removing user data and settings..."
    rm -rf "$APP_DIR"
fi

# 4. Optional: remove Ollama model
# ollama rm qwen2.5:1.5b 2>/dev/null || true

echo "Omnissiah has been uninstalled."
echo "Note: System packages (ClamAV, YARA, OSQuery, Ollama) were left installed."
echo "Remove them manually with your package manager if no longer needed."
