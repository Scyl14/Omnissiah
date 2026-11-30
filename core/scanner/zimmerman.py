"""Eric Zimmerman tools wrapper (Windows, Full Aggressive Scan only)."""

import shutil
from pathlib import Path
from typing import List, Dict, Any

from .base import BaseScanner


class ZimmermanScanner(BaseScanner):
    """On-demand only. Tools are downloaded when user enables Full Aggressive Scan."""

    TOOLS = ["PECmd", "AmcacheParser", "AppCompatCacheParser", "SBECmd", "JLECmd"]

    def is_available(self) -> bool:
        tools_dir = self.tools_dir / "zimmerman"
        return tools_dir.exists() and any(tools_dir.glob("*.exe"))

    def scan(self, paths: List[str] = None) -> List[Dict[str, Any]]:
        findings = []
        # TODO: run selected Zimmerman tools and normalize output
        # Prefetch, Amcache, Shimcache, ShellBags, JumpLists
        return findings
