"""YARA scanner wrapper.

Rules come from Neo23x0/signature-base, synced into the user data directory.
The old one-rule hacktool file is not used when that ruleset is present.
"""

import shutil
import subprocess
from pathlib import Path
from typing import List, Dict, Any, Optional

from core.tools.rules_sync import SIGNATURE_BASE_DIR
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

    def _rules_dir(self) -> Path:
        return SIGNATURE_BASE_DIR / "yara"

    def _build_index(self, rules_dir: Path) -> Optional[Path]:
        skip = set()
        listing = rules_dir / "external-variable-rules.txt"
        if listing.exists():
            for line in listing.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = line.strip()
                if line and not line.startswith("#"):
                    skip.add(Path(line).name.lower())

        chosen = []
        for path in sorted(rules_dir.glob("*.yar")):
            if path.name.startswith("_"):
                continue
            if path.name.lower() in skip:
                continue
            chosen.append(path)
        if not chosen:
            return None

        index = rules_dir / "_omnissiah_index.yar"
        body = "\n".join(f'include "{path.name}"' for path in chosen)
        index.write_text(body + "\n", encoding="utf-8")
        return index

    def scan(self, paths: List[str]) -> List[Dict[str, Any]]:
        self.last_status = "ok"
        self.last_error = ""
        if not self.is_available():
            self.last_status = "missing"
            return []

        rules_dir = self._rules_dir()
        if not rules_dir.exists():
            self.last_status = "no_rules"
            self.last_error = "signature-base YARA rules are not installed"
            return []

        index = self._build_index(rules_dir)
        if index is None:
            self.last_status = "no_rules"
            self.last_error = "No usable YARA files in signature-base"
            return []

        binary = self._get_binary()
        findings = []
        for path in paths:
            if not Path(path).exists():
                continue
            cmd = [binary, "-w", "-r", str(index), path]
            try:
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=7200)
                findings.extend(self._parse_output(result.stdout))
                if result.returncode not in (0, 1) and not findings:
                    self.last_status = "error"
                    self.last_error = (result.stderr or "YARA failed")[:500]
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
                    details={"ruleset": "Neo23x0/signature-base"},
                )
            )
        return findings
