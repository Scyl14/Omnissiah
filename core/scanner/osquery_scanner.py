"""OSQuery scanner. Runs the official Windows packs from osquery/osquery."""

import json
import shutil
import subprocess
from typing import Any, Dict, List

from core.tools.rules_sync import OSQUERY_DIR
from .base import BaseScanner


PACKS = (
    ("windows-attacks.conf", "high"),
    ("windows-hardening.conf", "medium"),
)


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
        cmd = [self._get_binary(), "--json", query]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        if result.returncode != 0:
            raise RuntimeError((result.stderr or result.stdout or "osquery failed").strip()[:300])
        data = json.loads(result.stdout or "[]")
        return data if isinstance(data, list) else []

    def _load_pack(self, name: str) -> Dict[str, Any]:
        path = OSQUERY_DIR / name
        if not path.exists():
            return {}
        return json.loads(path.read_text(encoding="utf-8"))

    def scan(self, paths: List[str] = None) -> List[Dict[str, Any]]:
        self.last_status = "ok"
        self.last_error = ""
        if not self.is_available():
            self.last_status = "missing"
            return []

        findings = []
        ran = 0
        failed = 0
        for pack_name, risk in PACKS:
            pack = self._load_pack(pack_name)
            queries = pack.get("queries") or {}
            if not queries:
                continue
            for query_name, spec in queries.items():
                if len(findings) >= 80:
                    self.last_status = "capped"
                    return findings
                platform = str(spec.get("platform") or "windows").lower()
                if "windows" not in platform and "all" not in platform:
                    continue
                query = spec.get("query")
                if not query:
                    continue
                ran += 1
                try:
                    rows = self.run_query(query)
                except Exception:
                    failed += 1
                    continue
                for row in rows[:15]:
                    findings.append(
                        self.normalize_finding(
                            source="osquery",
                            path=self._row_path(row, query_name),
                            rule=query_name,
                            risk=risk,
                            details={
                                "pack": pack_name,
                                "description": spec.get("description", ""),
                                "row": {key: row[key] for key in list(row)[:8]},
                            },
                        )
                    )
        if ran == 0:
            self.last_status = "no_packs"
            self.last_error = "Official osquery packs were not downloaded"
        elif failed and not findings:
            self.last_status = "error"
            self.last_error = f"{failed} osquery queries failed"
        return findings

    def _row_path(self, row: Dict[str, Any], fallback: str) -> str:
        for key in ("path", "module_path", "name", "key", "display_name"):
            value = row.get(key)
            if value:
                return str(value)
        return fallback
