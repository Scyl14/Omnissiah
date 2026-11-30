"""System tray application with notifications and Action Pending handling."""

import threading
import time
from pathlib import Path

import pystray
from PIL import Image, ImageDraw
from plyer import notification

from core.db.manager import DatabaseManager
from core.ai.agent import ScannerAgent
from core.config import DEFAULT_SCAN_PATHS
from core.tools.zimmerman_downloader import ZimmermanDownloader
from app.ui import ActionPendingWindow, HistoryWindow, WhitelistWindow


class TrayApp:
    def __init__(self):
        self.db = DatabaseManager()
        self.agent = ScannerAgent(self.db)
        self.icon = None
        self.running = True
        self.pending_window = None
        self.history_window = None
        self.whitelist_window = None

    def create_icon(self):
        img = Image.new("RGB", (64, 64), color=(30, 30, 30))
        draw = ImageDraw.Draw(img)
        draw.ellipse((8, 8, 56, 56), fill=(220, 50, 50))
        draw.text((22, 20), "A", fill="white")
        return img

    def notify(self, title: str, message: str):
        try:
            notification.notify(
                title=title,
                message=message,
                app_name="Agentic Host Scanner",
                timeout=8,
            )
        except Exception:
            pass

    def check_pending_actions(self):
        while self.running:
            pending = self.db.get_pending_actions()
            if pending:
                self.notify(
                    "Action Pending",
                    f"Ci sono {len(pending)} azioni in attesa di approvazione."
                )
            time.sleep(60)

    def run_manual_scan(self, icon, item):
        self.notify("Scan", "Avvio scan manuale...")
        threading.Thread(
            target=self._do_scan,
            args=(DEFAULT_SCAN_PATHS, False),
            daemon=True
        ).start()

    def run_full_aggressive(self, icon, item):
        if not self.agent.scanners["zimmerman"].is_available():
            self.notify("Full Aggressive Scan", "Prima attiva la feature scaricando i tool.")
            return
        self.notify("Full Aggressive Scan", "Avvio scan approfondito...")
        threading.Thread(
            target=self._do_scan,
            args=(DEFAULT_SCAN_PATHS, True),
            daemon=True
        ).start()

    def activate_full_scan(self, icon, item):
        downloader = ZimmermanDownloader()
        if downloader.is_downloaded():
            self.notify("Full Aggressive Scan", "Tool Zimmerman già scaricati.")
            return

        self.notify("Download", "Scaricamento tool Zimmerman in corso...")

        def do_download():
            success, msg = downloader.download_all(
                progress_callback=lambda m: self.notify("Download", m)
            )
            if success:
                self.notify("Completato", "Tool Zimmerman scaricati. Ora puoi eseguire il Full Aggressive Scan.")
            else:
                self.notify("Errore", msg)

        threading.Thread(target=do_download, daemon=True).start()

    def _do_scan(self, paths, full_aggressive):
        try:
            scan_id = self.agent.run_scan(paths, full_aggressive=full_aggressive)
            self.notify("Scan completato", f"Scan #{scan_id} terminato. Controlla lo storico.")
        except Exception as e:
            self.notify("Errore scan", str(e))

    def show_pending(self, icon, item):
        if self.pending_window is None or not self.pending_window.window.winfo_exists():
            self.pending_window = ActionPendingWindow(self.db)
        else:
            self.pending_window.window.lift()
            self.pending_window.refresh()

    def show_history(self, icon, item):
        if self.history_window is None or not self.history_window.window.winfo_exists():
            self.history_window = HistoryWindow(self.db)
        else:
            self.history_window.window.lift()
            self.history_window.refresh()

    def show_whitelist(self, icon, item):
        if self.whitelist_window is None or not self.whitelist_window.window.winfo_exists():
            self.whitelist_window = WhitelistWindow(self.db)
        else:
            self.whitelist_window.window.lift()
            self.whitelist_window.refresh()

    def quit_app(self, icon, item):
        self.running = False
        icon.stop()

    def run(self):
        menu = pystray.Menu(
            pystray.MenuItem("Scan manuale", self.run_manual_scan),
            pystray.MenuItem("Attiva Full Aggressive Scan", self.activate_full_scan),
            pystray.MenuItem("Full Aggressive Scan", self.run_full_aggressive),
            pystray.MenuItem("Action Pending", self.show_pending),
            pystray.MenuItem("Storico", self.show_history),
            pystray.MenuItem("Whitelist", self.show_whitelist),
            pystray.MenuItem("Esci", self.quit_app),
        )

        self.icon = pystray.Icon(
            "agentic_scanner",
            self.create_icon(),
            "Agentic Host Scanner",
            menu,
        )

        threading.Thread(target=self.check_pending_actions, daemon=True).start()

        self.icon.run()


def main():
    app = TrayApp()
    app.run()


if __name__ == "__main__":
    main()
