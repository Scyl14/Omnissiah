"""YARA scanner wrapper."""

import shutil
import subprocess
from pathlib import Path
from typing import List, Dict, Any

from .base import BaseScanner


class YaraScanner(BaseScanner):
    def is_available(self) -> bool:
        return shutil.which("yara") is not None or (self.tools_dir / "yara" / "yara.exe").exists()

    def scan(self, paths: List[str]) -> List[Dict[str, Any]]:
        findings = []
        # TODO: implement yara invocation
        # Example: yara -r rules.yar path
        # Parse output and normalize findings
        return findings
