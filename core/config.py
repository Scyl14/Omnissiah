"""Central configuration for Omnissiah."""

import os
from pathlib import Path

# Paths
APP_DIR = Path.home() / ".omnissiah"
TOOLS_DIR = APP_DIR / "tools"
DATA_DIR = APP_DIR / "data"
LOGS_DIR = APP_DIR / "logs"

# Full system scan paths (Windows / Linux)
if os.name == "nt":
    DEFAULT_SCAN_PATHS = [
        "C:\\",
    ]
else:
    DEFAULT_SCAN_PATHS = [
        "/",
    ]

# Paths to exclude from full scans (high noise / system)
EXCLUDE_PATHS = [
    "C:\\Windows\\WinSxS",
    "C:\\Windows\\SoftwareDistribution",
    "C:\\$Recycle.Bin",
    "/proc",
    "/sys",
    "/dev",
    "/run",
]

# Model settings
DEFAULT_OLLAMA_MODEL = "qwen2.5:1.5b"

# Ensure directories exist
for d in (APP_DIR, TOOLS_DIR, DATA_DIR, LOGS_DIR):
    d.mkdir(parents=True, exist_ok=True)
