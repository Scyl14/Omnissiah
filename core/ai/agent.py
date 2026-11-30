"""AI agent that orchestrates scanners and decides actions."""

import json
import os
from pathlib import Path

import requests

from core.actions.executor import ActionExecutor
from core.ai.prompts import TRIAGE_PROMPT
from core.config import DEFAULT_OLLAMA_MODEL, LOGS_DIR, TOOLS_DIR
from core.db.manager import DatabaseManager
from core.scanner.clamav import ClamAVScanner
from core.scanner.osquery_scanner import OSQueryScanner
from core.scanner.yara_scanner import YaraScanner
from core.scanner.zimmerman import ZimmermanScanner
from core.settings import Settings
from core.tools.rules_sync import ensure_detection_content


OLLAMA_URL = "http://127.0.0.1:11434/api/generate"


class ScannerAgent:
    def __init__(self, db: DatabaseManager, model: str = DEFAULT_OLLAMA_MODEL):
        self.db = db
        self.model = model
        self.settings = Settings()
        self.executor = ActionExecutor()
        self.last_summary = ""
        self.scanners = {
            "clamav": ClamAVScanner(TOOLS_DIR),
            "yara": YaraScanner(TOOLS_DIR),
            "osquery": OSQueryScanner(TOOLS_DIR),
            "zimmerman": ZimmermanScanner(TOOLS_DIR),
        }

    def _set_low_priority(self):
        try:
            if os.name == "nt":
                import ctypes
                ctypes.windll.kernel32.SetPriorityClass(
                    ctypes.windll.kernel32.GetCurrentProcess(), 0x00004000
                )
            else:
                os.nice(10)
        except Exception:
            pass

    def run_scan(self, paths, full_aggressive: bool = False) -> int:
        self._set_low_priority()
        scan_type = "full_aggressive" if full_aggressive else "full_system"
        scan_id = self.db.create_scan(scan_type, paths)

        try:
            content_note = ensure_detection_content()
        except Exception as exc:
            content_note = f"rules_sync=error:{exc}"

        all_findings = []
        engine_notes = [content_note]
        order = ["clamav", "yara", "osquery"]
        if full_aggressive:
            order.append("zimmerman")

        for name in order:
            scanner = self.scanners[name]
            if not scanner.is_available():
                engine_notes.append(f"{name}=missing")
                continue
            try:
                findings = scanner.scan(paths)
            except Exception as exc:
                engine_notes.append(f"{name}=error")
                scanner.last_status = "error"
                scanner.last_error = str(exc)
                continue
            all_findings.extend(findings)
            status = getattr(scanner, "last_status", "ok")
            if status not in ("ok", "capped", "not_run"):
                detail = getattr(scanner, "last_error", "") or status
                engine_notes.append(f"{name}={status}:{detail[:80]}")
            else:
                engine_notes.append(f"{name}=ok:{len(findings)}")

        filtered = self._filter_whitelist(self._dedupe(all_findings))
        status, summary, actions = self._decide(filtered)
        if engine_notes:
            summary = f"{summary} | engines: {', '.join(engine_notes)}"

        self._save_findings(scan_id, filtered)
        if status == "malicious":
            if self.settings.auto_approve:
                self._auto_execute_actions(actions)
            else:
                self._save_actions(scan_id, actions)

        self.last_summary = summary
        self._write_log(scan_id, paths, summary, filtered)
        self.db.finish_scan(
            scan_id,
            files_scanned=len(filtered),
            detections=len(filtered),
            ai_summary=summary,
        )
        return scan_id

    def _dedupe(self, findings):
        unique = []
        seen = set()
        for finding in findings:
            key = (
                (finding.get("path") or "").lower(),
                (finding.get("rule_or_signature") or "").lower(),
                finding.get("source"),
            )
            if key in seen:
                continue
            seen.add(key)
            unique.append(finding)
        return unique

    def _filter_whitelist(self, findings):
        result = []
        for finding in findings:
            if self.db.is_whitelisted(
                path=finding.get("path"),
                sha256=finding.get("hash_sha256"),
                rule=finding.get("rule_or_signature"),
            ):
                continue
            result.append(finding)
        return result

    def _decide(self, findings):
        if not findings:
            return "no_threats", "No threats Found", []

        high = [item for item in findings if item.get("risk_level") == "high"]
        medium = [item for item in findings if item.get("risk_level") == "medium"]
        llm_status, llm_summary, llm_actions = self._analyze_with_llm(findings[:40])

        if high:
            actions = llm_actions or self._actions_for(high)
            if llm_status == "malicious" and llm_summary and llm_summary != "No threats Found":
                summary = llm_summary
            else:
                names = ", ".join(Path(item.get("path") or "").name for item in high[:8])
                summary = f"Malicious Activity: {names}"
            return "malicious", summary, actions

        if medium:
            if llm_status in ("suspicious", "malicious") and llm_summary:
                return llm_status, llm_summary, llm_actions if llm_status == "malicious" else []
            names = ", ".join(Path(item.get("path") or "").name for item in medium[:8])
            return "suspicious", f"Suspicious Behaviour: {names}", []

        if llm_status == "no_threats":
            return "no_threats", "No threats Found", []
        return llm_status, llm_summary, llm_actions

    def _actions_for(self, findings):
        actions = []
        for finding in findings[:20]:
            target = finding.get("path") or ""
            if not target:
                continue
            actions.append({
                "action_type": "quarantine",
                "command": target,
                "target": target,
                "description": f"{finding.get('rule_or_signature')} ({finding.get('source')})",
            })
        return actions

    def _analyze_with_llm(self, findings):
        prompt = TRIAGE_PROMPT.format(findings=json.dumps(findings, indent=2, ensure_ascii=False))
        try:
            response = requests.post(
                OLLAMA_URL,
                json={"model": self.model, "prompt": prompt, "stream": False, "format": "json"},
                timeout=180,
            )
            response.raise_for_status()
            parsed = json.loads(response.json().get("response") or "{}")
            status = parsed.get("status", "no_threats")
            summary = parsed.get("summary") or "No threats Found"
            actions = parsed.get("actions", []) if status == "malicious" else []
            if status == "no_threats":
                summary = "No threats Found"
            return status, summary, actions
        except Exception as exc:
            return "error", f"AI analysis error: {exc}", []

    def _save_findings(self, scan_id, findings):
        self.db.save_findings(scan_id, findings)

    def _save_actions(self, scan_id, actions):
        for action in actions:
            action_type = action.get("action_type")
            if not action_type or action_type == "ignore":
                continue
            self.db.create_action(
                scan_id=scan_id,
                action_type=action_type,
                command=action.get("command", ""),
                description=action.get("description", ""),
            )

    def _auto_execute_actions(self, actions):
        for action in actions:
            action_type = action.get("action_type")
            if not action_type or action_type == "ignore":
                continue
            self.executor.execute(
                action_type=action_type,
                command=action.get("command", ""),
                target=action.get("target") or action.get("command", ""),
            )

    def _write_log(self, scan_id, paths, summary, findings):
        try:
            log_path = LOGS_DIR / "last_scan.log"
            lines = [
                f"scan_id={scan_id}",
                f"paths={paths}",
                f"tools_dir={TOOLS_DIR}",
                f"summary={summary}",
                f"findings={len(findings)}",
            ]
            for finding in findings[:50]:
                lines.append(
                    f"- {finding.get('risk_level')} {finding.get('source')} {finding.get('path')} ({finding.get('rule_or_signature')})"
                )
            log_path.write_text("\n".join(lines), encoding="utf-8")
        except Exception:
            pass
