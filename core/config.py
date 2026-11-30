"""Central configuration for Agentic Host Scanner."""

from pathlib import Path

# Paths
APP_DIR = Path.home() / ".agentic-host-scanner"
TOOLS_DIR = APP_DIR / "tools"
DATA_DIR = APP_DIR / "data"
LOGS_DIR = APP_DIR / "logs"

# Default scan paths (platform-specific logic will be added later)
DEFAULT_SCAN_PATHS = [
    str(Path.home() / "Downloads"),
    str(Path.home() / "Desktop"),
    str(Path.home() / "Documents"),
]

# Model settings
DEFAULT_OLLAMA_MODEL = "qwen2.5:1.5b"  # or llama3.2:1b / phi3:mini — lightweight options

# Ensure directories exist
for d in (APP_DIR, TOOLS_DIR, DATA_DIR, LOGS_DIR):
    d.mkdir(parents=True, exist_ok=True)
