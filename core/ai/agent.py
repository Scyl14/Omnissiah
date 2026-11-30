"""AI agent that orchestrates scanners and decides actions."""

import json
from typing import List, Dict, Any
from pathlib import Path

from core.db.manager import DatabaseManager
from core.scanner.clamav import ClamAVScanner
from core.scanner.yara_scanner import YaraScanner
from core.scanner.osquery_scanner import OSQueryScanner
from core.scanner.zimmerman import ZimmermanScanner
from core.config import TOOLS_DIR, DEFAULT_OLLAMA_MODEL


class ScannerAgent:
    def __init__(self, db: DatabaseManager):
        self.db = db
        self.scanners = {
            "clamav": ClamAVScanner(TOOLS_DIR),
            "yara": YaraScanner(TOOLS_DIR),
            "osquery": OSQueryScanner(TOOLS_DIR),
            "zimmerman": ZimmermanScanner(TOOLS_DIR),
        }

    def run_scan(self, paths: List[str], full_aggressive: bool = False) -> int:
        """Run a scan and return the scan_id."""
        scan_type = "full_aggressive" if full_aggressive else "normal"
        scan_id = self.db.create_scan(scan_type, paths)

        all_findings = []

        # Always run core scanners
        for name in ["clamav", "yara", "osquery"]:
            scanner = self.scanners[name]
            if scanner.is_available():
                findings = scanner.scan(paths)
                all_findings.extend(findings)

        # Zimmerman only if full aggressive and available
        if full_aggressive and self.scanners["zimmerman"].is_available():
            findings = self.scanners["zimmerman"].scan(paths)
            all_findings.extend(findings)

        # Filter whitelist
        filtered = self._filter_whitelist(all_findings)

        # TODO: send filtered findings to local LLM for triage and action proposals
        ai_summary = self._analyze_with_llm(filtered)

        # Persist findings and proposed actions
        self._save_findings(scan_id, filtered)
        self.db.finish_scan(scan_id, files_scanned=0, detections=len(filtered), ai_summary=ai_summary)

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

    def _analyze_with_llm(self, findings: List[Dict[str, Any]]) -> str:
        """Placeholder for Ollama call."""
        if not findings:
            return "Nessuna minaccia rilevata."
        # TODO: call Ollama with structured prompt + findings
        return f"Rilevati {len(findings)} elementi sospetti. Analisi AI in corso."

    def _save_findings(self, scan_id: int, findings: List[Dict[str, Any]]):
        # TODO: insert into findings table
        pass
