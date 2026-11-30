"""AI agent that orchestrates scanners and decides actions."""

import json
import os
import requests
from typing import List, Dict, Any
from pathlib import Path

from core.db.manager import DatabaseManager
from core.scanner.clamav import ClamAVScanner
from core.scanner.yara_scanner import YaraScanner
from core.scanner.osquery_scanner import OSQueryScanner
from core.scanner.zimmerman import ZimmermanScanner
from core.config import TOOLS_DIR, DEFAULT_OLLAMA_MODEL, EXCLUDE_PATHS
from core.ai.prompts import TRIAGE_PROMPT
from core.settings import Settings
from core.actions.executor import ActionExecutor


OLLAMA_URL = "http://127.0.0.1:11434/api/generate"


class ScannerAgent:
    def __init__(self, db: DatabaseManager, model: str = DEFAULT_OLLAMA_MODEL):
        self.db = db
        self.model = model
        self.settings = Settings()
        self.executor = ActionExecutor()
        self.scanners = {
            "clamav": ClamAVScanner(TOOLS_DIR),
            "yara": YaraScanner(TOOLS_DIR),
            "osquery": OSQueryScanner(TOOLS_DIR),
            "zimmerman": ZimmermanScanner(TOOLS_DIR),
        }

    def _set_low_priority(self):
        """Lower process priority so the scan does not freeze the system."""
        try:
            if os.name == "nt":
                import ctypes
                ctypes.windll.kernel32.SetPriorityClass(
                    ctypes.windll.kernel32.GetCurrentProcess(), 0x00004000  # BELOW_NORMAL
                )
            else:
                os.nice(10)
        except Exception:
            pass

    def _filter_paths(self, paths: List[str]) -> List[str]:
        """Remove excluded system paths."""
        result = []
        for p in paths:
            skip = False
            for ex in EXCLUDE_PATHS:
                if p.startswith(ex) or ex in p:
                    skip = True
                    break
            if not skip:
                result.append(p)
        return result or paths

    def run_scan(self, paths: List[str], full_aggressive: bool = False) -> int:
        """Run a scan and return the scan_id."""
        self._set_low_priority()
        paths = self._filter_paths(paths)

        scan_type = "full_aggressive" if full_aggressive else "full_system"
        scan_id = self.db.create_scan(scan_type, paths)

        all_findings = []

        for name in ["clamav", "yara", "osquery"]:
            scanner = self.scanners[name]
            if scanner.is_available():
                findings = scanner.scan(paths)
                all_findings.extend(findings)

        if full_aggressive and self.scanners["zimmerman"].is_available():
            findings = self.scanners["zimmerman"].scan(paths)
            all_findings.extend(findings)

        filtered = self._filter_whitelist(all_findings)

        status, summary, actions = self._analyze_with_llm(filtered)

        self._save_findings(scan_id, filtered)

        if status == "malicious":
            if self.settings.auto_approve:
                self._auto_execute_actions(actions)
            else:
                self._save_actions(scan_id, actions)

        files_scanned = max(len(paths), len(all_findings))
        self.db.finish_scan(scan_id, files_scanned=files_scanned, detections=len(filtered), ai_summary=summary)

        return scan_id

    def _filter_whitelist(self, findings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        result = []
        for f in findings:
            if not self.db.is_whitelisted(
                path=f.get("path"),
                sha256=f.get("hash_sha256"),
                rule=f.get("rule_or_signature")
            ):
                result.append(f)
        return result

    def _analyze_with_llm(self, findings: List[Dict[str, Any]]) -> tuple[str, str, List[Dict[str, Any]]]:
        if not findings:
            return "no_threats", "No threats Found", []

        prompt = TRIAGE_PROMPT.format(findings=json.dumps(findings, indent=2, ensure_ascii=False))

        try:
            resp = requests.post(
                OLLAMA_URL,
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "format": "json",
                },
                timeout=180,
            )
            resp.raise_for_status()
            data = resp.json()
            raw = data.get("response", "{}")
            parsed = json.loads(raw)

            status = parsed.get("status", "no_threats")
            summary = parsed.get("summary", "No threats Found")
            actions = parsed.get("actions", []) if status == "malicious" else []

            if status == "no_threats":
                summary = "No threats Found"

            return status, summary, actions

        except Exception as e:
            return "error", f"AI analysis error: {e}", []

    def _save_findings(self, scan_id: int, findings: List[Dict[str, Any]]):
        self.db.save_findings(scan_id, findings)

    def _save_actions(self, scan_id: int, actions: List[Dict[str, Any]]):
        for act in actions:
            action_type = act.get("action_type")
            if not action_type or action_type == "ignore":
                continue
            self.db.create_action(
                scan_id=scan_id,
                action_type=action_type,
                command=act.get("command", ""),
                description=act.get("description", ""),
            )

    def _auto_execute_actions(self, actions: List[Dict[str, Any]]):
        for act in actions:
            action_type = act.get("action_type")
            if not action_type or action_type == "ignore":
                continue
            self.executor.execute(
                action_type=action_type,
                command=act.get("command", ""),
                target=act.get("command", ""),
            )
