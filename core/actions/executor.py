"""Executor for approved eradication actions."""

import os
import shutil
import subprocess
from pathlib import Path
from typing import Tuple


class ActionExecutor:
    def __init__(self, quarantine_dir: Path = None):
        self.quarantine_dir = quarantine_dir or (Path.home() / ".agentic-host-scanner" / "quarantine")
        self.quarantine_dir.mkdir(parents=True, exist_ok=True)

    def execute(self, action_type: str, command: str, target: str = None) -> Tuple[bool, str]:
        """Execute an approved action. Returns (success, message)."""
        action_type = (action_type or "").lower()

        try:
            if action_type == "delete":
                return self._delete(target or command)
            elif action_type == "quarantine":
                return self._quarantine(target or command)
            elif action_type == "kill_process":
                return self._kill_process(target or command)
            else:
                # Fallback: try to run as shell command (with caution)
                return self._run_command(command)
        except Exception as e:
            return False, f"Errore: {e}"

    def _delete(self, path: str) -> Tuple[bool, str]:
        p = Path(path)
        if not p.exists():
            return False, "File non trovato"
        if p.is_file():
            p.unlink()
            return True, f"File eliminato: {path}"
        elif p.is_dir():
            shutil.rmtree(p)
            return True, f"Cartella eliminata: {path}"
        return False, "Tipo non supportato"

    def _quarantine(self, path: str) -> Tuple[bool, str]:
        p = Path(path)
        if not p.exists():
            return False, "File non trovato"
        dest = self.quarantine_dir / p.name
        # Avoid overwrite
        counter = 1
        while dest.exists():
            dest = self.quarantine_dir / f"{p.stem}_{counter}{p.suffix}"
            counter += 1
        shutil.move(str(p), str(dest))
        return True, f"File messo in quarantena: {dest}"

    def _kill_process(self, identifier: str) -> Tuple[bool, str]:
        # identifier can be PID or process name
        try:
            pid = int(identifier)
            os.kill(pid, 9)  # SIGKILL
            return True, f"Processo {pid} terminato"
        except ValueError:
            # Try by name (platform dependent)
            if os.name == "nt":
                subprocess.run(["taskkill", "/F", "/IM", identifier], check=False)
            else:
                subprocess.run(["pkill", "-9", identifier], check=False)
            return True, f"Tentativo di terminare processo: {identifier}"

    def _run_command(self, command: str) -> Tuple[bool, str]:
        # Very basic — only for simple cases. In production this should be more restricted.
        result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=30)
        if result.returncode == 0:
            return True, f"Comando eseguito: {command}"
        return False, f"Comando fallito: {result.stderr or result.stdout}"
