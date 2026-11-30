"""ClamAV scanner wrapper."""

import subprocess
import shutil
from pathlib import Path
from typing import List, Dict, Any

from .base import BaseScanner


class ClamAVScanner(BaseScanner):
    def is_available(self) -> bool:
        return shutil.which("clamscan") is not None or (self.tools_dir / "clamav" / "clamscan.exe").exists()

    def scan(self, paths: List[str]) -> List[Dict[str, Any]]:
        findings = []
        # TODO: implement actual clamscan invocation and parsing
        # Example command: clamscan -r --infected --no-summary path
        for path in paths:
            # Placeholder
            pass
        return findings
