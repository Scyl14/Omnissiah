"""Central configuration for Omnissiah."""

import os
from pathlib import Path

APP_DIR = Path.home() / ".omnissiah"
DATA_DIR = APP_DIR / "data"
LOGS_DIR = APP_DIR / "logs"

_BINARY_MARKERS = ("clamscan.exe", "clamscan", "yara.exe", "yara64.exe", "yara", "osqueryi.exe", "osqueryi")


def _has_scanner_binary(directory: Path) -> bool:
    if not directory.exists():
        return False
    markers = {name.lower() for name in _BINARY_MARKERS}
    try:
        for path in directory.rglob("*"):
            if path.is_file() and path.name.lower() in markers:
                return True
    except OSError:
        return False
    return False


def tool_search_dirs() -> list:
    """Every directory that may contain ClamAV, YARA, or OSQuery."""
    dirs = []
    env = os.environ.get("OMNISSIAH_TOOLS")
    if env:
        dirs.append(Path(env))
    if os.name == "nt":
        program_files = os.environ.get("ProgramFiles", r"C:\Program Files")
        dirs.append(Path(program_files) / "Omnissiah" / "tools")
    dirs.append(APP_DIR / "tools")
    # De-duplicate while keeping order.
    unique = []
    seen = set()
    for directory in dirs:
        key = str(directory).lower()
        if key not in seen:
            seen.add(key)
            unique.append(directory)
    return unique


def resolve_tools_dir() -> Path:
    """Prefer the install directory that actually contains scanner binaries."""
    candidates = tool_search_dirs()
    for directory in candidates:
        if _has_scanner_binary(directory):
            return directory
    for directory in candidates:
        if directory.exists():
            return directory
    fallback = APP_DIR / "tools"
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback


TOOLS_DIR = resolve_tools_dir()

if os.name == "nt":
    DEFAULT_SCAN_PATHS = ["C:\\"]
else:
    DEFAULT_SCAN_PATHS = ["/"]

# Directory names skipped by the built-in filename walk and passed to ClamAV.
SKIP_DIR_NAMES = {
    "winsxs",
    "softwaredistribution",
    "installer",
    "assembly",
    "windowsapps",
    "system volume information",
    "$recycle.bin",
    "node_modules",
    ".git",
    "__pycache__",
    "omnissiah",
}

DEFAULT_OLLAMA_MODEL = "qwen2.5:1.5b"

for directory in (APP_DIR, TOOLS_DIR, DATA_DIR, LOGS_DIR):
    directory.mkdir(parents=True, exist_ok=True)
