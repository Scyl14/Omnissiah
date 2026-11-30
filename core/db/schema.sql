-- Agentic Host Scanner - Local SQLite Schema
-- Keeps last 10 scans, whitelist, and action pending history

PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

-- Settings
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
);

-- Whitelist (consulted by the AI before final verdict)
CREATE TABLE IF NOT EXISTS whitelist (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    path TEXT,
    hash_sha256 TEXT,
    rule_name TEXT,
    reason TEXT,
    added_at TEXT DEFAULT (datetime('now')),
    UNIQUE(path, hash_sha256, rule_name)
);

-- Scan history (only last 10 kept)
CREATE TABLE IF NOT EXISTS scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    scan_type TEXT NOT NULL,          -- 'normal', 'full_aggressive', 'manual'
    paths_scanned TEXT,               -- JSON array
    files_scanned INTEGER DEFAULT 0,
    detections INTEGER DEFAULT 0,
    ai_summary TEXT,
    status TEXT DEFAULT 'running'     -- 'running', 'completed', 'failed'
);

-- Individual findings linked to a scan
CREATE TABLE IF NOT EXISTS findings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scan_id INTEGER NOT NULL,
    source TEXT NOT NULL,             -- 'clamav', 'yara', 'osquery', 'zimmerman'
    path TEXT,
    hash_sha256 TEXT,
    rule_or_signature TEXT,
    risk_level TEXT,                  -- 'low', 'medium', 'high', 'critical'
    details TEXT,                     -- JSON
    FOREIGN KEY(scan_id) REFERENCES scans(id) ON DELETE CASCADE
);

-- Action Pending proposals from the AI
CREATE TABLE IF NOT EXISTS actions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scan_id INTEGER,
    finding_id INTEGER,
    action_type TEXT NOT NULL,        -- 'delete', 'quarantine', 'kill_process', 'custom'
    command TEXT NOT NULL,            -- exact command or description
    description TEXT,
    status TEXT DEFAULT 'pending',    -- 'pending', 'approved', 'rejected', 'executed', 'failed'
    created_at TEXT DEFAULT (datetime('now')),
    resolved_at TEXT,
    FOREIGN KEY(scan_id) REFERENCES scans(id) ON DELETE CASCADE,
    FOREIGN KEY(finding_id) REFERENCES findings(id) ON DELETE SET NULL
);

-- Index for performance
CREATE INDEX IF NOT EXISTS idx_scans_started ON scans(started_at DESC);
CREATE INDEX IF NOT EXISTS idx_findings_scan ON findings(scan_id);
CREATE INDEX IF NOT EXISTS idx_actions_status ON actions(status);
