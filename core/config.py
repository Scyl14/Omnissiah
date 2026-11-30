"""Central configuration for Omnissiah."""

from pathlib import Path

# Paths
APP_DIR = Path.home() / ".omnissiah"
TOOLS_DIR = APP_DIR / "tools"
DATA_DIR = APP_DIR / "data"
LOGS_DIR = APP_DIR / "logs"

# Default scan paths
DEFAULT_SCAN_PATHS = [
    str(Path.home() / "Downloads"),
    str(Path.home() / "Desktop"),
    str(Path.home() / "Documents"),
]

# Model settings
DEFAULT_OLLAMA_MODEL = "qwen2.5:1.5b"

# Ensure directories exist
for d in (APP_DIR, TOOLS_DIR, DATA_DIR, LOGS_DIR):
    d.mkdir(parents=True, exist_ok=True)
