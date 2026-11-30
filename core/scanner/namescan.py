"""Built-in filename scanner. Does not depend on ClamAV, YARA, or OSQuery."""

import os
from pathlib import Path
from typing import List, Dict, Any

from core.config import SKIP_DIR_NAMES
from .base import BaseScanner


# Known offensive-tool file names. Matched case-insensitively.
EXACT_NAMES = {
    "safetykatz.exe": ("high", "SafetyKatz credential dumper"),
    "rubeus.exe": ("high", "Rubeus Kerberos attack tool"),
    "mimikatz.exe": ("high", "Mimikatz credential dumper"),
    "mimidrv.sys": ("high", "Mimikatz driver"),
    "nanodump.exe": ("high", "NanoDump LSASS dumper"),
    "lsassy.exe": ("high", "lsassy credential dumper"),
    "secretsdump.exe": ("high", "secretsdump"),
    "lazagne.exe": ("high", "LaZagne credential harvester"),
    "sharphound.exe": ("high", "SharpHound collector"),
    "seatbelt.exe": ("high", "Seatbelt situational-awareness tool"),
    "winpeas.exe": ("high", "WinPEAS"),
    "winpeas.bat": ("high", "WinPEAS"),
    "linpeas.sh": ("high", "LinPEAS"),
    "psexec.exe": ("medium", "PsExec"),
    "procdump.exe": ("medium", "ProcDump"),
    "procdump64.exe": ("medium", "ProcDump"),
}

NAME_FRAGMENTS = (
    "mimikatz",
    "safetykatz",
    "rubeus",
    "nanodump",
    "lsassy",
    "secretsdump",
    "kerberoast",
)

INTERESTING_SUFFIXES = {".exe", ".dll", ".sys", ".ps1", ".bat", ".py", ".bin"}


class NameScanner(BaseScanner):
    """Walk the filesystem and flag known hacktool file names."""

    def is_available(self) -> bool:
        return True

    def scan(self, paths: List[str]) -> List[Dict[str, Any]]:
        self.last_status = "ok"
        self.last_error = ""
        findings = []
        seen = set()

        for root in paths:
            root_path = Path(root)
            if not root_path.exists():
                continue
            if root_path.is_file():
                self._consider(root_path, findings, seen)
                continue
            for current, dirnames, filenames in os.walk(root_path, followlinks=False, onerror=lambda _e: None):
                dirnames[:] = [name for name in dirnames if name.lower() not in SKIP_DIR_NAMES]
                for filename in filenames:
                    self._consider(Path(current) / filename, findings, seen)
                    if len(findings) >= 200:
                        self.last_status = "capped"
                        return findings
        return findings

    def _consider(self, path: Path, findings: List[Dict[str, Any]], seen: set):
        key = str(path).lower()
        if key in seen:
            return
        name = path.name.lower()
        risk = None
        rule = None
        if name in EXACT_NAMES:
            risk, rule = EXACT_NAMES[name]
        elif path.suffix.lower() in INTERESTING_SUFFIXES:
            for fragment in NAME_FRAGMENTS:
                if fragment in name:
                    risk = "high"
                    rule = f"filename contains {fragment}"
                    break
        if not risk:
            return
        seen.add(key)
        findings.append(
            self.normalize_finding(
                source="filename",
                path=str(path),
                rule=rule,
                risk=risk,
                details={"filename": path.name},
            )
        )
