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
    # Enable site-packages
    $pth = Get-ChildItem $PythonDir -Filter "python*._pth" | Select-Object -First 1
    if ($pth) {
        (Get-Content $pth.FullName) -replace "#import site", "import site" | Set-Content $pth.FullName
    }
    # Install pip
    $getPip = "$env:TEMP\get-pip.py"
    Invoke-WebRequest -Uri "https://bootstrap.pypa.io/get-pip.py" -OutFile $getPip
    & "$PythonDir\python.exe" $getPip
}

# 2. Clone / update repo (placeholder — in production download release)
Write-Host "Setting up application files..."
# TODO: git clone or download release zip into $InstallDir

# 3. Install Python dependencies
Write-Host "Installing Python dependencies..."
& "$PythonDir\python.exe" -m pip install -r "$InstallDir\requirements.txt"

# 4. Ollama
Write-Host "Checking Ollama..."
# TODO: download Ollama installer if not present and pull model

# 5. Tools (ClamAV, YARA, OSQuery)
New-Item -ItemType Directory -Force -Path $ToolsDir | Out-Null
Write-Host "Tool download placeholders (ClamAV / YARA / OSQuery) will be implemented here."

# 6. Persistence (Scheduled Task)
Write-Host "Configuring startup..."
# TODO: create scheduled task that runs the tray app at logon

Write-Host "Setup completed. You can now run the application." -ForegroundColor Green
