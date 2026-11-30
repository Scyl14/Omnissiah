# Omnissiah - Windows Installer
# Run as Administrator

$ErrorActionPreference = "Stop"
$InstallDir = "$env:ProgramFiles\Omnissiah"
$ToolsDir = "$InstallDir\tools"
$SourceDir = "$InstallDir\src"
$Launcher = "$InstallDir\launcher.py"

Write-Host "Omnissiah - Windows setup starting..." -ForegroundColor Cyan

New-Item -ItemType Directory -Force -Path $InstallDir, $ToolsDir, $SourceDir | Out-Null

# Prefer system Python 3.12 if available
$pythonExe = $null
$candidates = @(
    "C:\Program Files\Python312\python.exe",
    "C:\Program Files\Python311\python.exe",
    "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
)
foreach ($c in $candidates) {
    if (Test-Path $c) {
        $pythonExe = $c
        break
    }
}

# Fallback to embeddable if no system Python
if (-not $pythonExe) {
    $PythonDir = "$InstallDir\python"
    New-Item -ItemType Directory -Force -Path $PythonDir | Out-Null
    $pythonExe = "$PythonDir\python.exe"
    if (-not (Test-Path $pythonExe)) {
        Write-Host "Downloading embeddable Python..."
        $pyZip = "$env:TEMP\python-embed.zip"
        Invoke-WebRequest -Uri "https://www.python.org/ftp/python/3.12.4/python-3.12.4-embed-amd64.zip" -OutFile $pyZip
        Expand-Archive -Path $pyZip -DestinationPath $PythonDir -Force
        Remove-Item $pyZip
        $pth = Get-ChildItem "$PythonDir\python*._pth" | Select-Object -First 1
        if ($pth) {
            (Get-Content $pth.FullName) -replace '#import site', 'import site' | Set-Content $pth.FullName
        }
        Invoke-WebRequest -Uri "https://bootstrap.pypa.io/get-pip.py" -OutFile "$PythonDir\get-pip.py"
        & $pythonExe "$PythonDir\get-pip.py"
    }
}

Write-Host "Using Python: $pythonExe"

# Clone / update source
Write-Host "Getting application source..."
if (-not (Test-Path "$SourceDir\.git")) {
    git clone --depth 1 https://github.com/Scyl14/Omnissiah.git $SourceDir
} else {
    Push-Location $SourceDir
    git pull
    Pop-Location
}

# Install dependencies
Write-Host "Installing Python packages..."
& $pythonExe -m pip install --upgrade pip
& $pythonExe -m pip install pystray pillow plyer requests watchdog

# Create launcher
$launcherContent = @"
import sys
import os
src = r'$SourceDir'
sys.path.insert(0, src)
os.chdir(src)
from app.tray import main
main()
"@
Set-Content -Path $Launcher -Value $launcherContent -Encoding UTF8

# Ollama
Write-Host "Setting up Ollama..."
$ollamaExe = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe"
if (-not (Test-Path $ollamaExe)) {
    Write-Host "Downloading Ollama..."
    $ollamaInstaller = "$env:TEMP\OllamaSetup.exe"
    Invoke-WebRequest -Uri "https://ollama.com/download/OllamaSetup.exe" -OutFile $ollamaInstaller
    Start-Process -FilePath $ollamaInstaller -ArgumentList "/S" -Wait
    Start-Sleep -Seconds 5
}
if (Test-Path $ollamaExe) {
    Start-Process -FilePath $ollamaExe -ArgumentList "serve" -WindowStyle Hidden -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 3
    & $ollamaExe pull qwen2.5:1.5b
}

# Tools folders
foreach ($tool in @("clamav", "yara", "osquery")) {
    New-Item -ItemType Directory -Force -Path "$ToolsDir\$tool" | Out-Null
}

# Ensure pet assets folder exists
New-Item -ItemType Directory -Force -Path "$SourceDir\assets\pet" | Out-Null

# Persistence
Write-Host "Configuring startup..."
$taskName = "Omnissiah"
$action = New-ScheduledTaskAction -Execute $pythonExe -Argument "`"$Launcher`"" -WorkingDirectory $SourceDir
$trigger = New-ScheduledTaskTrigger -AtLogOn
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction SilentlyContinue
Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Force | Out-Null

# User data dir
$userDir = "$env:USERPROFILE\.omnissiah"
New-Item -ItemType Directory -Force -Path $userDir | Out-Null

Write-Host "Setup completed." -ForegroundColor Green
Write-Host "Place animation frames (frame_*.png) in:"
Write-Host "  $SourceDir\assets\pet\"
Write-Host ""
Write-Host "Start now with: Start-ScheduledTask -TaskName Omnissiah"
