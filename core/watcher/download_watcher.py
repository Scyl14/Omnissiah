"""Watch folders for new downloads and trigger targeted scans."""

import time
import threading
from pathlib import Path
from typing import Callable, List

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileCreatedEvent


TEMP_EXTENSIONS = {
    ".crdownload", ".part", ".tmp", ".download", ".partial",
    ".!ut", ".opdownload", ".aria2", ".filepart",
}


class DownloadHandler(FileSystemEventHandler):
    def __init__(self, on_download: Callable[[str], None], wait_seconds: int = 20):
        self.on_download = on_download
        self.wait_seconds = wait_seconds
        self._pending = {}

    def on_created(self, event):
        if event.is_directory:
            return
        path = Path(event.src_path)
        if path.suffix.lower() in TEMP_EXTENSIONS:
            return
        # Schedule delayed check
        threading.Timer(self.wait_seconds, self._check_and_scan, args=(str(path),)).start()

    def _check_and_scan(self, path: str):
        p = Path(path)
        if not p.exists() or not p.is_file():
            return
        # Simple stability check: size should not change in the next 3 seconds
        try:
            size1 = p.stat().st_size
            time.sleep(3)
            size2 = p.stat().st_size
            if size1 == size2 and size1 > 0:
                self.on_download(str(p))
        except Exception:
            pass


class DownloadWatcher:
    def __init__(self, folders: List[str], on_download: Callable[[str], None]):
        self.folders = folders
        self.on_download = on_download
        self.observer = Observer()
        self.handler = DownloadHandler(on_download)

    def start(self):
        for folder in self.folders:
            p = Path(folder)
            if p.exists() and p.is_dir():
                self.observer.schedule(self.handler, str(p), recursive=False)
        self.observer.start()

    def stop(self):
        self.observer.stop()
        self.observer.join(timeout=5)
