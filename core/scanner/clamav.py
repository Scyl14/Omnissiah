"""ClamAV scanner wrapper."""

import subprocess
import shutil
import re
from pathlib import Path
from typing import List, Dict, Any

from .base import BaseScanner


class ClamAVScanner(BaseScanner):
    def is_available(self) -> bool:
        return shutil.which("clamscan") is not None or (self.tools_dir / "clamav" / "clamscan.exe").exists()

    def _get_binary(self) -> str:
        if shutil.which("clamscan"):
            return "clamscan"
        win_path = self.tools_dir / "clamav" / "clamscan.exe"
        if win_path.exists():
            return str(win_path)
        return "clamscan"

    def scan(self, paths: List[str]) -> List[Dict[str, Any]]:
        findings = []
        binary = self._get_binary()

        for path in paths:
            if not Path(path).exists():
                continue

            cmd = [
                binary,
                "--recursive",
                "--infected",
                "--no-summary",
                "--max-filesize=50M",
                path,
            ]

            try:
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=300,
                )
                # clamscan returns 1 if infected files are found
                output = result.stdout + result.stderr
                findings.extend(self._parse_output(output))
            except subprocess.TimeoutExpired:
                continue
            except Exception:
                continue

        return findings

    def _parse_output(self, output: str) -> List[Dict[str, Any]]:
        findings = []
        # Typical line: /path/to/file: Win.Trojan.Agent FOUND
        pattern = re.compile(r"^(.*?):\s+(.+?)\s+FOUND", re.MULTILINE)
        for match in pattern.finditer(output):
            file_path = match.group(1).strip()
            signature = match.group(2).strip()
            findings.append(
                self.normalize_finding(
                    source="clamav",
                    path=file_path,
                    rule=signature,
                    risk="high",
                    details={"raw": match.group(0)},
                )
            )
        return findings
