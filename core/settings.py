"""Simple JSON settings for the application."""

import json
from pathlib import Path

SETTINGS_PATH = Path.home() / ".agentic-host-scanner" / "settings.json"

DEFAULTS = {
    "auto_approve": False,
    "default_model": "qwen2.5:1.5b",
    "scan_interval_hours": 24,
}


class Settings:
    def __init__(self):
        self.path = SETTINGS_PATH
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.data = self._load()

    def _load(self) -> dict:
        if self.path.exists():
            try:
                return {**DEFAULTS, **json.loads(self.path.read_text(encoding="utf-8"))}
            except Exception:
                return DEFAULTS.copy()
        return DEFAULTS.copy()

    def save(self):
        self.path.write_text(json.dumps(self.data, indent=2), encoding="utf-8")

    def get(self, key: str, default=None):
        return self.data.get(key, default)

    def set(self, key: str, value):
        self.data[key] = value
        self.save()

    @property
    def auto_approve(self) -> bool:
        return bool(self.data.get("auto_approve", False))
