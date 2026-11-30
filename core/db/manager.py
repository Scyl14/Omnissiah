"""Database manager for whitelist, scan history and actions."""

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

DB_PATH = Path.home() / ".omnissiah" / "scanner.db"


class DatabaseManager:
    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        schema = Path(__file__).parent / "schema.sql"
        with sqlite3.connect(self.db_path) as conn:
            conn.executescript(schema.read_text(encoding="utf-8"))
            conn.commit()

    def _conn(self):
        return sqlite3.connect(self.db_path)

    def create_scan(self, scan_type: str, paths: List[str]) -> int:
        with self._conn() as conn:
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO scans (started_at, scan_type, paths_scanned, status) VALUES (?, ?, ?, 'running')",
                (datetime.utcnow().isoformat(), scan_type, json.dumps(paths)),
            )
            scan_id = cur.lastrowid
            cur.execute(
                """
                DELETE FROM scans WHERE id NOT IN (
                    SELECT id FROM scans ORDER BY started_at DESC LIMIT 10
                )
                """
            )
            conn.commit()
            return scan_id

    def finish_scan(self, scan_id: int, files_scanned: int, detections: int, ai_summary: str = ""):
        with self._conn() as conn:
            conn.execute(
                "UPDATE scans SET finished_at=?, files_scanned=?, detections=?, ai_summary=?, status='completed' WHERE id=?",
                (datetime.utcnow().isoformat(), files_scanned, detections, ai_summary, scan_id),
            )
            conn.commit()

    def get_recent_scans(self, limit: int = 10) -> List[Dict[str, Any]]:
        with self._conn() as conn:
            conn.row_factory = sqlite3.Row
            cur = conn.execute("SELECT * FROM scans ORDER BY started_at DESC LIMIT ?", (limit,))
            return [dict(row) for row in cur.fetchall()]

    def save_findings(self, scan_id: int, findings: List[Dict[str, Any]]):
        if not findings:
            return
        with self._conn() as conn:
            for finding in findings:
                conn.execute(
                    """INSERT INTO findings
                       (scan_id, source, path, hash_sha256, rule_or_signature, risk_level, details)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (
                        scan_id,
                        finding.get("source", "unknown"),
                        finding.get("path"),
                        finding.get("hash_sha256"),
                        finding.get("rule_or_signature"),
                        finding.get("risk_level", "medium"),
                        json.dumps(finding.get("details", {})),
                    ),
                )
            conn.commit()

    def is_whitelisted(self, path: str = None, sha256: str = None, rule: str = None) -> bool:
        clauses = []
        params = []
        if path:
            clauses.append("path = ?")
            params.append(path)
        if sha256:
            clauses.append("hash_sha256 = ?")
            params.append(sha256)
        if rule:
            clauses.append("rule_name = ?")
            params.append(rule)
        if not clauses:
            return False
        query = "SELECT 1 FROM whitelist WHERE " + " OR ".join(clauses) + " LIMIT 1"
        with self._conn() as conn:
            return conn.execute(query, params).fetchone() is not None

    def add_to_whitelist(self, path: str = None, sha256: str = None, rule: str = None, reason: str = ""):
        with self._conn() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO whitelist (path, hash_sha256, rule_name, reason) VALUES (?, ?, ?, ?)",
                (path, sha256, rule, reason),
            )
            conn.commit()

    def create_action(self, scan_id: int, action_type: str, command: str, description: str = "", finding_id: int = None) -> int:
        with self._conn() as conn:
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO actions (scan_id, finding_id, action_type, command, description, status) VALUES (?, ?, ?, ?, ?, 'pending')",
                (scan_id, finding_id, action_type, command, description),
            )
            conn.commit()
            return cur.lastrowid

    def get_pending_actions(self) -> List[Dict[str, Any]]:
        with self._conn() as conn:
            conn.row_factory = sqlite3.Row
            cur = conn.execute("SELECT * FROM actions WHERE status='pending' ORDER BY created_at DESC")
            return [dict(row) for row in cur.fetchall()]
