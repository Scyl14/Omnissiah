"""OSQuery scanner wrapper for system telemetry."""

import json
import shutil
import subprocess
from typing import List, Dict, Any

from .base import BaseScanner


class OSQueryScanner(BaseScanner):
    def is_available(self) -> bool:
        if shutil.which("osqueryi"):
            return True
        return self.find_tool("osqueryi.exe", "osqueryi") is not None

    def _get_binary(self) -> str:
        found = self.find_tool("osqueryi.exe", "osqueryi")
        if found:
            return str(found)
        if shutil.which("osqueryi"):
            return "osqueryi"
        return "osqueryi"

    def run_query(self, query: str) -> List[Dict[str, Any]]:
        binary = self._get_binary()
        cmd = [binary, "--json", query]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
            if result.returncode != 0:
                self.last_error = (result.stderr or result.stdout or "osquery failed").strip()[:300]
                return []
            data = json.loads(result.stdout or "[]")
            return data if isinstance(data, list) else []
        except Exception as exc:
            self.last_error = str(exc)
            return []

    def scan(self, paths: List[str] = None) -> List[Dict[str, Any]]:
        self.last_status = "ok"
        self.last_error = ""
        if not self.is_available():
            self.last_status = "missing"
            return []

        findings = []
        rows = self.run_query(
            """
            SELECT name, path, cmdline
            FROM processes
            WHERE LOWER(name) LIKE '%mimikatz%'
               OR LOWER(name) LIKE '%safetykatz%'
               OR LOWER(name) LIKE '%rubeus%'
               OR LOWER(name) LIKE '%nanodump%'
               OR LOWER(path) LIKE '%\\temp\\%'
               OR LOWER(path) LIKE '%\\downloads\\%'
               OR path LIKE '%/tmp/%'
               OR path LIKE '%/Downloads/%'
            LIMIT 40;
            """
        )
        if self.last_error and not rows:
            self.last_status = "error"
        for row in rows:
            name = (row.get("name") or "").lower()
            high = any(token in name for token in ("mimikatz", "safetykatz", "rubeus", "nanodump"))
            findings.append(
                self.normalize_finding(
                    source="osquery",
                    path=row.get("path") or row.get("name") or "",
                    rule="known_hacktool_process" if high else "suspicious_process_location",
                    risk="high" if high else "medium",
                    details=row,
                )
            )
        return findings
