"""YARA scanner wrapper."""

import shutil
import subprocess
from pathlib import Path
from typing import List, Dict, Any

from .base import BaseScanner


class YaraScanner(BaseScanner):
    def is_available(self) -> bool:
        if shutil.which("yara"):
            return True
        return self.find_tool("yara.exe", "yara64.exe", "yara") is not None

    def _get_binary(self) -> str:
        found = self.find_tool("yara.exe", "yara64.exe", "yara")
        if found:
            return str(found)
        if shutil.which("yara"):
            return "yara"
        return "yara"

    def _rule_files(self) -> List[Path]:
        roots = [
            Path(__file__).resolve().parents[2] / "rules",
            self.tools_dir / "yara" / "rules",
        ]
        for directory in self.search_dirs():
            roots.append(directory / "yara" / "rules")
        files = []
        seen = set()
        for root in roots:
            if not root.exists():
                continue
            for path in list(root.glob("*.yar")) + list(root.glob("*.yara")):
                key = str(path).lower()
                if key not in seen:
                    seen.add(key)
                    files.append(path)
        return files

    def scan(self, paths: List[str]) -> List[Dict[str, Any]]:
        self.last_status = "ok"
        self.last_error = ""
        findings = []
        if not self.is_available():
            self.last_status = "missing"
            return findings

        rule_files = self._rule_files()
        if not rule_files:
            self.last_status = "no_rules"
            self.last_error = "No YARA rules found"
            return findings

        binary = self._get_binary()
        for path in paths:
            if not Path(path).exists():
                continue
            for rule_file in rule_files:
                cmd = [binary, "-r", str(rule_file), path]
                try:
                    result = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
                    findings.extend(self._parse_output(result.stdout))
                except subprocess.TimeoutExpired:
                    self.last_status = "timeout"
                    self.last_error = f"YARA timed out on {path}"
                except Exception as exc:
                    self.last_status = "error"
                    self.last_error = str(exc)
        return findings

    def _parse_output(self, output: str) -> List[Dict[str, Any]]:
        findings = []
        for line in output.splitlines():
            line = line.strip()
            if not line or line.lower().startswith("warning"):
                continue
            parts = line.split(None, 1)
            if len(parts) != 2:
                continue
            rule_name, file_path = parts
            findings.append(
                self.normalize_finding(
                    source="yara",
                    path=file_path.strip(),
                    rule=rule_name.strip(),
                    risk="high",
                    details={"raw": line},
                )
            )
        return findings
