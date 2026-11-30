"""ClamAV scanner wrapper."""

import shutil
import subprocess
import re
from pathlib import Path
from typing import List, Dict, Any, Optional

from core.config import SKIP_DIR_NAMES
from .base import BaseScanner


class ClamAVScanner(BaseScanner):
    def is_available(self) -> bool:
        if shutil.which("clamscan"):
            return True
        return self.find_tool("clamscan.exe", "clamscan") is not None

    def _get_binary(self) -> str:
        found = self.find_tool("clamscan.exe", "clamscan")
        if found:
            return str(found)
        if shutil.which("clamscan"):
            return "clamscan"
        return "clamscan"

    def _find_database(self, binary: str) -> Optional[Path]:
        roots = []
        binary_path = Path(binary)
        if binary_path.is_file():
            roots.append(binary_path.parent)
        roots.extend(self.search_dirs())
        markers = {"main.cvd", "main.cld", "daily.cvd", "daily.cld"}
        for root in roots:
            if not root.exists():
                continue
            try:
                for path in root.rglob("*"):
                    if path.is_file() and path.name.lower() in markers:
                        return path.parent
            except OSError:
                continue
        return None

    def scan(self, paths: List[str]) -> List[Dict[str, Any]]:
        self.last_status = "ok"
        self.last_error = ""
        findings = []
        if not self.is_available():
            self.last_status = "missing"
            return findings

        binary = self._get_binary()
        database = self._find_database(binary)
        if database is None and not shutil.which("clamscan"):
            self.last_status = "no_database"
            self.last_error = "ClamAV signature database was not found"
            return findings

        for path in paths:
            if not Path(path).exists():
                continue
            cmd = [binary, "--recursive", "--infected", "--no-summary", "--max-filesize=100M"]
            if database is not None:
                cmd.extend(["--database", str(database)])
            for name in sorted(SKIP_DIR_NAMES):
                cmd.append(f"--exclude-dir={name}")
            cmd.append(path)
            try:
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=7200)
                findings.extend(self._parse_output(result.stdout + result.stderr))
            except subprocess.TimeoutExpired:
                self.last_status = "timeout"
                self.last_error = f"ClamAV timed out on {path}"
            except Exception as exc:
                self.last_status = "error"
                self.last_error = str(exc)
        return findings

    def _parse_output(self, output: str) -> List[Dict[str, Any]]:
        findings = []
        pattern = re.compile(r"^(.*?):\s+(.+?)\s+FOUND", re.MULTILINE)
        for match in pattern.finditer(output):
            findings.append(
                self.normalize_finding(
                    source="clamav",
                    path=match.group(1).strip(),
                    rule=match.group(2).strip(),
                    risk="high",
                    details={"raw": match.group(0)},
                )
            )
        return findings
