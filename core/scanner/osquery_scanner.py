"""OSQuery scanner wrapper for system telemetry."""

import shutil
import json
import subprocess
from pathlib import Path
from typing import List, Dict, Any

from .base import BaseScanner


class OSQueryScanner(BaseScanner):
    def is_available(self) -> bool:
        return shutil.which("osqueryi") is not None or (self.tools_dir / "osquery" / "osqueryi.exe").exists()

    def _get_binary(self) -> str:
        if shutil.which("osqueryi"):
            return "osqueryi"
        win_path = self.tools_dir / "osquery" / "osqueryi.exe"
        if win_path.exists():
            return str(win_path)
        return "osqueryi"

    def run_query(self, query: str) -> List[Dict[str, Any]]:
        """Run a single OSQuery SQL query and return results as list of dicts."""
        binary = self._get_binary()
        cmd = [binary, "--json", query]

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=60,
            )
            if result.returncode != 0:
                return []
            data = json.loads(result.stdout or "[]")
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def scan(self, paths: List[str] = None) -> List[Dict[str, Any]]:
        findings = []

        # 1. Processes running from suspicious locations
        suspicious_procs = self.run_query("""
            SELECT name, path, cmdline, parent
            FROM processes
            WHERE path LIKE '%\\Temp\\%' OR path LIKE '%\\Downloads\\%'
               OR path LIKE '%/tmp/%' OR path LIKE '%/Downloads/%'
            LIMIT 20;
        """)
        for p in suspicious_procs:
            findings.append(
                self.normalize_finding(
                    source="osquery",
                    path=p.get("path", ""),
                    rule="suspicious_process_location",
                    risk="medium",
                    details=p,
                )
            )

        # 2. Startup items (Windows) / persistence
        startup = self.run_query("SELECT * FROM startup_items LIMIT 30;")
        for item in startup:
            findings.append(
                self.normalize_finding(
                    source="osquery",
                    path=item.get("path", item.get("name", "")),
                    rule="startup_item",
                    risk="low",
                    details=item,
                )
            )

        # 3. Recent files in Downloads (last 7 days) — lightweight context
        recent = self.run_query("""
            SELECT path, mtime
            FROM file
            WHERE (path LIKE '%Downloads%' OR path LIKE '%\\Downloads\\%')
              AND mtime > (strftime('%s','now') - 86400 * 7)
            LIMIT 30;
        """)
        for f in recent:
            findings.append(
                self.normalize_finding(
                    source="osquery",
                    path=f.get("path", ""),
                    rule="recent_download",
                    risk="info",
                    details=f,
                )
            )

        return findings
