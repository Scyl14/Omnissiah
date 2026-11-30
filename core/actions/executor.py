"""Executor for approved eradication actions."""

import os
import shutil
import subprocess
from pathlib import Path
from typing import Tuple


class ActionExecutor:
    def __init__(self, quarantine_dir: Path = None):
        self.quarantine_dir = quarantine_dir or (Path.home() / ".omnissiah" / "quarantine")
        self.quarantine_dir.mkdir(parents=True, exist_ok=True)

    def execute(self, action_type: str, command: str, target: str = None) -> Tuple[bool, str]:
        action_type = (action_type or "").lower()
        try:
            if action_type == "delete":
                return self._delete(target or command)
            if action_type == "quarantine":
                return self._quarantine(target or command)
            if action_type == "kill_process":
                return self._kill_process(target or command)
            return self._run_command(command)
        except Exception as exc:
            return False, f"Error: {exc}"

    def _delete(self, path: str) -> Tuple[bool, str]:
        target = Path(path)
        if not target.exists():
            return False, "File not found"
        if target.is_file():
            target.unlink()
            return True, f"Deleted file: {path}"
        if target.is_dir():
            shutil.rmtree(target)
            return True, f"Deleted directory: {path}"
        return False, "Unsupported path type"

    def _quarantine(self, path: str) -> Tuple[bool, str]:
        target = Path(path)
        if not target.exists():
            return False, "File not found"
        dest = self.quarantine_dir / target.name
        counter = 1
        while dest.exists():
            dest = self.quarantine_dir / f"{target.stem}_{counter}{target.suffix}"
            counter += 1
        shutil.move(str(target), str(dest))
        return True, f"Quarantined: {dest}"

    def _kill_process(self, identifier: str) -> Tuple[bool, str]:
        try:
            pid = int(identifier)
            os.kill(pid, 9)
            return True, f"Killed process {pid}"
        except ValueError:
            if os.name == "nt":
                subprocess.run(["taskkill", "/F", "/IM", identifier], check=False)
            else:
                subprocess.run(["pkill", "-9", identifier], check=False)
            return True, f"Tried to kill process: {identifier}"

    def _run_command(self, command: str) -> Tuple[bool, str]:
        result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=30)
        if result.returncode == 0:
            return True, f"Command finished: {command}"
        return False, f"Command failed: {result.stderr or result.stdout}"
