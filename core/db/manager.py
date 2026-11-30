"""Database manager for whitelist, scan history and actions."""

import sqlite3
import json
from pathlib import Path
from datetime import datetime
from typing import List, Optional, Dict, Any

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

    # --- Scans ---
    def create_scan(self, scan_type: str, paths: List[str]) -> int:
        with self._conn() as conn:
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO scans (started_at, scan_type, paths_scanned, status) VALUES (?, ?, ?, 'running')",
                (datetime.utcnow().isoformat(), scan_type, json.dumps(paths))
            )
            scan_id = cur.lastrowid
            # Keep only last 10 scans
            cur.execute("""
                DELETE FROM scans WHERE id NOT IN (
                    SELECT id FROM scans ORDER BY started_at DESC LIMIT 10
                )
            """)
            conn.commit()
            return scan_id

    def finish_scan(self, scan_id: int, files_scanned: int, detections: int, ai_summary: str = ""):
        with self._conn() as conn:
            conn.execute(
                "UPDATE scans SET finished_at=?, files_scanned=?, detections=?, ai_summary=?, status='completed' WHERE id=?",
                (datetime.utcnow().isoformat(), files_scanned, detections, ai_summary, scan_id)
            )
            conn.commit()

    def get_recent_scans(self, limit: int = 10) -> List[Dict[str, Any]]:
        with self._conn() as conn:
            conn.row_factory = sqlite3.Row
            cur = conn.execute(
                "SELECT * FROM scans ORDER BY started_at DESC LIMIT ?", (limit,)
            )
            return [dict(row) for row in cur.fetchall()]

    # --- Findings ---
    def save_findings(self, scan_id: int, findings: List[Dict[str, Any]]):
        if not findings:
            return
        with self._conn() as conn:
            for f in findings:
                conn.execute(
                    """INSERT INTO findings
                       (scan_id, source, path, hash_sha256, rule_or_signature, risk_level, details)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (
                        scan_id,
                        f.get("source", "unknown"),
                        f.get("path"),
                        f.get("hash_sha256"),
                        f.get("rule_or_signature"),
                        f.get("risk_level", "medium"),
                        json.dumps(f.get("details", {})),
                    ),
                )
            conn.commit()

    # --- Whitelist ---
    def is_whitelisted(self, path: str = None, sha256: str = None, rule: str = None) -> bool:
        with self._conn() as conn:
            cur = conn.execute(
                "SELECT 1 FROM whitelist WHERE (path=? OR ? IS NULL) AND (hash_sha256=? OR ? IS NULL) AND (rule_name=? OR ? IS NULL) LIMIT 1",
                (path, path, sha256, sha256, rule, rule)
            )
            return cur.fetchone() is not None

    def add_to_whitelist(self, path: str = None, sha256: str = None, rule: str = None, reason: str = ""):
        with self._conn() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO whitelist (path, hash_sha256, rule_name, reason) VALUES (?, ?, ?, ?)",
                (path, sha256, rule, reason)
            )
            conn.commit()

    # --- Actions ---
    def create_action(self, scan_id: int, action_type: str, command: str, description: str = "", finding_id: int = None) -> int:
        with self._conn() as conn:
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO actions (scan_id, finding_id, action_type, command, description, status) VALUES (?, ?, ?, ?, ?, 'pending')",
                (scan_id, finding_id, action_type, command, description)
            )
            conn.commit()
            return cur.lastrowid

    def get_pending_actions(self) -> List[Dict[str, Any]]:
        with self._conn() as conn:
            conn.row_factory = sqlite3.Row
            cur = conn.execute("SELECT * FROM actions WHERE status='pending' ORDER BY created_at DESC")
            return [dict(row) for row in cur.fetchall()]
