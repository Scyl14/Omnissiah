"""System tray application with notifications and Action Pending handling."""

import os
import threading
import time
from pathlib import Path

import pystray
from PIL import Image, ImageDraw
from plyer import notification

from core.db.manager import DatabaseManager
from core.ai.agent import ScannerAgent
from core.config import DEFAULT_SCAN_PATHS
from core.settings import Settings
from core.tools.zimmerman_downloader import ZimmermanDownloader
from core.watcher.download_watcher import DownloadWatcher
from app.desktop_pet import DesktopPet

# UI modules require tkinter; import lazily
try:
    from app.ui import ActionPendingWindow, HistoryWindow, WhitelistWindow, WatchedFoldersWindow
    UI_AVAILABLE = True
except Exception:
    UI_AVAILABLE = False


class TrayApp:
    def __init__(self):
        self.db = DatabaseManager()
        self.agent = ScannerAgent(self.db)
        self.settings = Settings()
        self.icon = None
        self.running = True
        self.pending_window = None
        self.history_window = None
        self.whitelist_window = None
        self.watched_window = None
        self.watcher = None
        self.pet = DesktopPet(self.settings) if os.name == "nt" else None

    def create_icon(self):
        img = Image.new("RGB", (64, 64), color=(30, 30, 30))
        draw = ImageDraw.Draw(img)
        draw.ellipse((8, 8, 56, 56), fill=(220, 50, 50))
        draw.text((22, 20), "O", fill="white")
        return img

    def notify(self, title: str, message: str):
        try:
            notification.notify(
                title=title,
                message=message,
                app_name="Omnissiah",
                timeout=8,
            )
        except Exception:
            pass
        if self.pet and self.settings.enable_desktop_pet:
            self.pet.show_message(f"{title}: {message}")

    def _get_watched_folders(self):
        folders = [str(Path.home() / "Downloads")]
        folders.extend(self.settings.watched_folders)
        seen = set()
        result = []
        for f in folders:
            p = Path(f)
            if p.exists() and p.is_dir() and str(p) not in seen:
                seen.add(str(p))
                result.append(str(p))
        return result

    def start_watcher(self):
        folders = self._get_watched_folders()
        if not folders:
            return

        def on_download(path: str):
            self.notify("Download detected", f"Scanning new file: {Path(path).name}")
            threading.Thread(
                target=self._do_scan,
                args=([path], False),
                daemon=True,
            ).start()

        self.watcher = DownloadWatcher(folders, on_download)
        self.watcher.start()

    def check_pending_actions(self):
        while self.running:
            pending = self.db.get_pending_actions()
            if pending:
                self.notify(
                    "Action Pending",
                    f"There are {len(pending)} actions waiting for approval."
                )
            time.sleep(60)

    def run_manual_scan(self, icon, item):
        self.notify("Scan", "Starting manual scan...")
        threading.Thread(
            target=self._do_scan,
            args=(DEFAULT_SCAN_PATHS, False),
            daemon=True
        ).start()

    def run_full_aggressive(self, icon, item):
        if not self.agent.scanners["zimmerman"].is_available():
            self.notify("Full Aggressive Scan", "Activate the feature first by downloading the tools.")
            return
        self.notify("Full Aggressive Scan", "Starting aggressive scan...")
        threading.Thread(
            target=self._do_scan,
            args=(DEFAULT_SCAN_PATHS, True),
            daemon=True
        ).start()

    def activate_full_scan(self, icon, item):
        downloader = ZimmermanDownloader()
        if downloader.is_downloaded():
            self.notify("Full Aggressive Scan", "Zimmerman tools already downloaded.")
            return

        self.notify("Download", "Downloading Zimmerman tools...")

        def do_download():
            success, msg = downloader.download_all(
                progress_callback=lambda m: self.notify("Download", m)
            )
            if success:
                self.notify("Completed", "Zimmerman tools downloaded. Full Aggressive Scan is now available.")
            else:
                self.notify("Error", msg)

        threading.Thread(target=do_download, daemon=True).start()

    def _do_scan(self, paths, full_aggressive):
        try:
            scan_id = self.agent.run_scan(paths, full_aggressive=full_aggressive)
            self.notify("Scan completed", f"Scan #{scan_id} finished. Check history.")
        except Exception as e:
            self.notify("Scan error", str(e))

    def toggle_pet(self, icon, item):
        current = self.settings.enable_desktop_pet
        self.settings.set("enable_desktop_pet", not current)
        if not current and self.pet:
            self.pet.start()
        elif self.pet:
            self.pet.stop()

    def _require_ui(self):
        if not UI_AVAILABLE:
            self.notify("UI unavailable", "tkinter is required for windows. Install full Python.")
            return False
        return True

    def show_pending(self, icon, item):
        if not self._require_ui():
            return
        if self.pending_window is None or not self.pending_window.window.winfo_exists():
            self.pending_window = ActionPendingWindow(self.db)
        else:
            self.pending_window.window.lift()
            self.pending_window.refresh()

    def show_history(self, icon, item):
        if not self._require_ui():
            return
        if self.history_window is None or not self.history_window.window.winfo_exists():
            self.history_window = HistoryWindow(self.db)
        else:
            self.history_window.window.lift()
            self.history_window.refresh()

    def show_whitelist(self, icon, item):
        if not self._require_ui():
            return
        if self.whitelist_window is None or not self.whitelist_window.window.winfo_exists():
            self.whitelist_window = WhitelistWindow(self.db)
        else:
            self.whitelist_window.window.lift()
            self.whitelist_window.refresh()

    def show_watched_folders(self, icon, item):
        if not self._require_ui():
            return
        if self.watched_window is None or not self.watched_window.window.winfo_exists():
            self.watched_window = WatchedFoldersWindow(self.settings)
        else:
            self.watched_window.window.lift()
            self.watched_window.refresh()

    def quit_app(self, icon, item):
        self.running = False
        if self.watcher:
            self.watcher.stop()
        if self.pet:
            self.pet.stop()
        icon.stop()

    def run(self):
        menu_items = [
            pystray.MenuItem("Manual Scan", self.run_manual_scan),
            pystray.MenuItem("Activate Full Aggressive Scan", self.activate_full_scan),
            pystray.MenuItem("Full Aggressive Scan", self.run_full_aggressive),
            pystray.MenuItem("Action Pending", self.show_pending),
            pystray.MenuItem("History", self.show_history),
            pystray.MenuItem("Whitelist", self.show_whitelist),
            pystray.MenuItem("Watched Folders", self.show_watched_folders),
        ]

        if os.name == "nt":
            menu_items.append(pystray.MenuItem("Desktop Pet", self.toggle_pet, checked=lambda i: self.settings.enable_desktop_pet))

        menu_items.append(pystray.MenuItem("Quit", self.quit_app))

        menu = pystray.Menu(*menu_items)

        self.icon = pystray.Icon(
            "omnissiah",
            self.create_icon(),
            "Omnissiah",
            menu,
        )

        threading.Thread(target=self.check_pending_actions, daemon=True).start()
        self.start_watcher()

        if self.pet and self.settings.enable_desktop_pet:
            self.pet.start()

        self.icon.run()


def main():
    app = TrayApp()
    app.run()


if __name__ == "__main__":
    main()
