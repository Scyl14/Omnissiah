# Agentic Host Scanner - Windows Installer
# Run as Administrator

$ErrorActionPreference = "Stop"
$InstallDir = "$env:ProgramFiles\AgenticHostScanner"
$ToolsDir = "$InstallDir\tools"
$PythonDir = "$InstallDir\python"

Write-Host "Agentic Host Scanner - Windows setup starting..." -ForegroundColor Cyan

# 1. Portable Python (embeddable)
if (-not (Test-Path "$PythonDir\python.exe")) {
    Write-Host "Downloading portable Python..."
    $pyUrl = "https://www.python.org/ftp/python/3.12.7/python-3.12.7-embed-amd64.zip"
    $pyZip = "$env:TEMP\python-embed.zip"
    Invoke-WebRequest -Uri $pyUrl -OutFile $pyZip
    Expand-Archive -Path $pyZip -DestinationPath $PythonDir -Force
    $pth = Get-ChildItem $PythonDir -Filter "python*._pth" | Select-Object -First 1
    if ($pth) {
        (Get-Content $pth.FullName) -replace "#import site", "import site" | Set-Content $pth.FullName
    }
    $getPip = "$env:TEMP\get-pip.py"
    Invoke-WebRequest -Uri "https://bootstrap.pypa.io/get-pip.py" -OutFile $getPip
    & "$PythonDir\python.exe" $getPip
}

# 2. Application files
Write-Host "Setting up application files..."
# TODO: download latest release or git clone

# 3. Python dependencies
Write-Host "Installing Python dependencies..."
& "$PythonDir\python.exe" -m pip install -r "$InstallDir\requirements.txt"

# 4. Ollama
Write-Host "Setting up Ollama..."
$ollamaExe = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe"
if (-not (Test-Path $ollamaExe)) {
    Write-Host "Downloading Ollama installer..."
    $ollamaInstaller = "$env:TEMP\OllamaSetup.exe"
    Invoke-WebRequest -Uri "https://ollama.com/download/OllamaSetup.exe" -OutFile $ollamaInstaller
    Start-Process -FilePath $ollamaInstaller -ArgumentList "/S" -Wait
}
# Pull default model
& $ollamaExe pull qwen2.5:1.5b

# 5. Tools
New-Item -ItemType Directory -Force -Path $ToolsDir | Out-Null

# ClamAV (portable)
$clamDir = "$ToolsDir\clamav"
if (-not (Test-Path "$clamDir\clamscan.exe")) {
    Write-Host "Downloading ClamAV..."
    # TODO: replace with actual latest portable ClamAV URL
    # Example: https://www.clamav.net/downloads
}

# YARA
$yaraDir = "$ToolsDir\yara"
if (-not (Test-Path "$yaraDir\yara.exe")) {
    Write-Host "Downloading YARA..."
    # TODO: download YARA Windows binary
}

# OSQuery
$osqDir = "$ToolsDir\osquery"
if (-not (Test-Path "$osqDir\osqueryi.exe")) {
    Write-Host "Downloading OSQuery..."
    # TODO: download OSQuery Windows package
}

# 6. Persistence
Write-Host "Configuring startup..."
# TODO: Scheduled Task

Write-Host "Setup completed." -ForegroundColor Green
