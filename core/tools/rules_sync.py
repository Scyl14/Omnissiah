"""Download third-party detection content from upstream projects.

YARA: Neo23x0/signature-base (Florian Roth, Detection Rule License 1.1).
OSQuery: official packs shipped in osquery/osquery.
The files stay in the user's data directory. They are not copied into this repo.
"""

import subprocess
from pathlib import Path

import requests

from core.config import APP_DIR

SIGNATURE_BASE_GIT = "https://github.com/Neo23x0/signature-base.git"
OSQUERY_PACKS = {
    "windows-attacks.conf": "https://raw.githubusercontent.com/osquery/osquery/master/packs/windows-attacks.conf",
    "windows-hardening.conf": "https://raw.githubusercontent.com/osquery/osquery/master/packs/windows-hardening.conf",
}

RULES_DIR = APP_DIR / "rules"
SIGNATURE_BASE_DIR = RULES_DIR / "signature-base"
OSQUERY_DIR = RULES_DIR / "osquery"


def ensure_detection_content() -> str:
    """Fetch rules if they are not already present. Returns a short status string."""
    notes = []
    notes.append(_ensure_signature_base())
    notes.append(_ensure_osquery_packs())
    return ", ".join(notes)


def _ensure_signature_base() -> str:
    yara_dir = SIGNATURE_BASE_DIR / "yara"
    if yara_dir.exists() and any(yara_dir.glob("*.yar")):
        return "yara=present"
    RULES_DIR.mkdir(parents=True, exist_ok=True)
    if SIGNATURE_BASE_DIR.exists():
        subprocess.run(["git", "-C", str(SIGNATURE_BASE_DIR), "pull", "--ff-only"], check=False, timeout=180)
    else:
        subprocess.run(
            ["git", "clone", "--depth", "1", SIGNATURE_BASE_GIT, str(SIGNATURE_BASE_DIR)],
            check=True,
            timeout=300,
        )
    if not any(yara_dir.glob("*.yar")):
        raise RuntimeError("signature-base clone did not contain YARA rules")
    return "yara=downloaded"


def _ensure_osquery_packs() -> str:
    OSQUERY_DIR.mkdir(parents=True, exist_ok=True)
    downloaded = 0
    for name, url in OSQUERY_PACKS.items():
        destination = OSQUERY_DIR / name
        if destination.exists() and destination.stat().st_size > 0:
            continue
        response = requests.get(url, timeout=60)
        response.raise_for_status()
        destination.write_text(response.text, encoding="utf-8")
        downloaded += 1
    if downloaded:
        return "osquery=downloaded"
    return "osquery=present"
