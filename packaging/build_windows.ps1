# Build standalone Windows executable with PyInstaller
# Run from the project root after installing dependencies

$ErrorActionPreference = "Stop"

Write-Host "Building Omnissiah (Windows)..." -ForegroundColor Cyan

python -m pip install pyinstaller

pyinstaller `
    --noconfirm `
    --onefile `
    --windowed `
    --name "Omnissiah" `
    --icon=NONE `
    --add-data "core;core" `
    --add-data "app;app" `
    --hidden-import=plyer.platforms.win.notification `
    app/tray.py

Write-Host "Build completed. Executable is in dist/Omnissiah.exe" -ForegroundColor Green
