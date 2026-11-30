# Build standalone Windows executable with PyInstaller
# Run from the project root after installing dependencies

$ErrorActionPreference = "Stop"

Write-Host "Building Agentic Host Scanner (Windows)..." -ForegroundColor Cyan

# Ensure PyInstaller is available
python -m pip install pyinstaller

# Build
pyinstaller `
    --noconfirm `
    --onefile `
    --windowed `
    --name "AgenticHostScanner" `
    --icon=NONE `
    --add-data "core;core" `
    --add-data "app;app" `
    --hidden-import=plyer.platforms.win.notification `
    app/main.py

Write-Host "Build completed. Executable is in dist/AgenticHostScanner.exe" -ForegroundColor Green
