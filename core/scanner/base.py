"""Base interface for all scanners."""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from pathlib import Path

from core.config import tool_search_dirs


class BaseScanner(ABC):
    def __init__(self, tools_dir: Path):
        self.tools_dir = tools_dir
        self.last_status = "not_run"
        self.last_error = ""

    @abstractmethod
    def is_available(self) -> bool:
        """Check if the tool is installed and ready."""

    @abstractmethod
    def scan(self, paths: List[str]) -> List[Dict[str, Any]]:
        """Run scan and return structured findings."""

    def search_dirs(self) -> List[Path]:
        dirs = []
        seen = set()
        for directory in [self.tools_dir, *tool_search_dirs()]:
            key = str(directory).lower()
            if key in seen:
                continue
            seen.add(key)
            dirs.append(directory)
        return dirs

    def find_tool(self, *names: str) -> Optional[Path]:
        """Find a scanner binary in any known tools directory, including nested zip layouts."""
        wanted = {name.lower() for name in names}
        for directory in self.search_dirs():
            if not directory.exists():
                continue
            for name in names:
                direct = directory / name
                if direct.is_file():
                    return direct
            try:
                for path in directory.rglob("*"):
                    if path.is_file() and path.name.lower() in wanted:
                        return path
            except OSError:
                continue
        return None

    def normalize_finding(self, source: str, path: str, rule: str, risk: str = "medium", details: dict = None) -> Dict[str, Any]:
        return {
            "source": source,
            "path": path,
            "rule_or_signature": rule,
            "risk_level": risk,
            "details": details or {},
        }
