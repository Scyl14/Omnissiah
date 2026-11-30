#!/usr/bin/env bash
# Omnissiah - Linux Uninstaller (Complete)
# Run with sudo
# Removes the application, user data, service, Ollama, and detection tools.

set -e

INSTALL_DIR="/opt/omnissiah"
APP_DIR="$HOME/.omnissiah"
SERVICE_NAME="omnissiah"

echo "Uninstalling Omnissiah (complete removal)..."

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

# 4. Remove Ollama
if command -v ollama >/dev/null; then
    echo "Removing Ollama..."
    systemctl stop ollama 2>/dev/null || true
    systemctl disable ollama 2>/dev/null || true
    rm -f /usr/local/bin/ollama /usr/bin/ollama 2>/dev/null || true
    rm -rf /usr/share/ollama /var/lib/ollama ~/.ollama 2>/dev/null || true
fi

# 5. Remove detection tools (best effort)
echo "Removing detection tools..."
if command -v apt-get >/dev/null; then
    apt-get remove -y clamav clamav-daemon yara osquery 2>/dev/null || true
    apt-get autoremove -y 2>/dev/null || true
elif command -v dnf >/dev/null; then
    dnf remove -y clamav yara osquery 2>/dev/null || true
fi

echo "Omnissiah and related components have been completely removed."
