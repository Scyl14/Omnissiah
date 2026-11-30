"""Base interface for all scanners."""

from abc import ABC, abstractmethod
from typing import List, Dict, Any
from pathlib import Path


class BaseScanner(ABC):
    def __init__(self, tools_dir: Path):
        self.tools_dir = tools_dir

    @abstractmethod
    def is_available(self) -> bool:
        """Check if the tool is installed and ready."""
        pass

    @abstractmethod
    def scan(self, paths: List[str]) -> List[Dict[str, Any]]:
        """Run scan and return structured findings."""
        pass

    def normalize_finding(self, source: str, path: str, rule: str, risk: str = "medium", details: dict = None) -> Dict[str, Any]:
        return {
            "source": source,
            "path": path,
            "rule_or_signature": rule,
            "risk_level": risk,
            "details": details or {}
        }
