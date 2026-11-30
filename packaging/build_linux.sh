#!/usr/bin/env bash
# Build standalone Linux binary with PyInstaller
# Run from the project root after installing dependencies

set -e

echo "Building Agentic Host Scanner (Linux)..."

python3 -m pip install pyinstaller

pyinstaller \
    --noconfirm \
    --onefile \
    --name "AgenticHostScanner" \
    --add-data "core:core" \
    --add-data "app:app" \
    --hidden-import=plyer.platforms.linux.notification \
    app/main.py

echo "Build completed. Binary is in dist/AgenticHostScanner"
