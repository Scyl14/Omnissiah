"""YARA scanner wrapper."""

import shutil
import subprocess
import re
from pathlib import Path
from typing import List, Dict, Any

from .base import BaseScanner


class YaraScanner(BaseScanner):
    def is_available(self) -> bool:
        return shutil.which("yara") is not None or (self.tools_dir / "yara" / "yara.exe").exists()

    def _get_binary(self) -> str:
        if shutil.which("yara"):
            return "yara"
        win_path = self.tools_dir / "yara" / "yara.exe"
        if win_path.exists():
            return str(win_path)
        return "yara"

    def _rules_path(self) -> Path:
        # Default rules directory inside tools or app data
        rules = self.tools_dir / "yara" / "rules"
        if rules.exists():
            return rules
        # Fallback: look for any .yar files
        return self.tools_dir / "yara"

    def scan(self, paths: List[str]) -> List[Dict[str, Any]]:
        findings = []
        binary = self._get_binary()
        rules_dir = self._rules_path()

        if not rules_dir.exists():
            return findings

        # Collect rule files
        rule_files = list(rules_dir.glob("*.yar")) + list(rules_dir.glob("*.yara"))
        if not rule_files:
            return findings

        for path in paths:
            if not Path(path).exists():
                continue

            for rule_file in rule_files:
                cmd = [binary, "-r", str(rule_file), path]
                try:
                    result = subprocess.run(
                        cmd,
                        capture_output=True,
                        text=True,
                        timeout=120,
                    )
                    output = result.stdout
                    findings.extend(self._parse_output(output))
                except Exception:
                    continue

        return findings

    def _parse_output(self, output: str) -> List[Dict[str, Any]]:
        findings = []
        # Typical YARA output: RuleName path/to/file
        for line in output.splitlines():
            line = line.strip()
            if not line or line.startswith("warning"):
                continue
            parts = line.split(None, 1)
            if len(parts) == 2:
                rule_name, file_path = parts
                findings.append(
                    self.normalize_finding(
                        source="yara",
                        path=file_path.strip(),
                        rule=rule_name.strip(),
                        risk="medium",
                        details={"raw": line},
                    )
                )
        return findings
