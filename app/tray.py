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


class TrayApp:
    def __init__(self):
        self.db = DatabaseManager()
        self.agent = ScannerAgent(self.db)
        self.icon = None
        self.running = True

    def create_icon(self):
        # Simple generated icon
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
            pass  # Fallback silently if notifications are not available

    def check_pending_actions(self):
        """Periodically check for new Action Pending and notify."""
        while self.running:
            pending = self.db.get_pending_actions()
            if pending:
                self.notify(
                    "Action Pending",
                    f"Ci sono {len(pending)} azioni in attesa di approvazione."
                )
            time.sleep(60)  # Check every minute

    def run_manual_scan(self, icon, item):
        self.notify("Scan", "Avvio scan manuale...")
        threading.Thread(
            target=self._do_scan,
            args=(DEFAULT_SCAN_PATHS, False),
            daemon=True
        ).start()

    def run_full_aggressive(self, icon, item):
        if not self.agent.scanners["zimmerman"].is_available():
            self.notify("Full Aggressive Scan", "Feature non ancora attivata. Vai nelle impostazioni.")
            return
        self.notify("Full Aggressive Scan", "Avvio scan approfondito...")
        threading.Thread(
            target=self._do_scan,
            args=(DEFAULT_SCAN_PATHS, True),
            daemon=True
        ).start()

    def _do_scan(self, paths, full_aggressive):
        try:
            scan_id = self.agent.run_scan(paths, full_aggressive=full_aggressive)
            self.notify("Scan completato", f"Scan #{scan_id} terminato. Controlla lo storico.")
        except Exception as e:
            self.notify("Errore scan", str(e))

    def show_history(self, icon, item):
        scans = self.db.get_recent_scans(10)
        # TODO: open a proper window. For now just notify the count.
        self.notify("Storico", f"Ultimi {len(scans)} scan disponibili.")

    def quit_app(self, icon, item):
        self.running = False
        icon.stop()

    def run(self):
        menu = pystray.Menu(
            pystray.MenuItem("Scan manuale", self.run_manual_scan),
            pystray.MenuItem("Full Aggressive Scan", self.run_full_aggressive),
            pystray.MenuItem("Storico", self.show_history),
            pystray.MenuItem("Esci", self.quit_app),
        )

        self.icon = pystray.Icon(
            "agentic_scanner",
            self.create_icon(),
            "Agentic Host Scanner",
            menu,
        )

        # Start background checker for pending actions
        threading.Thread(target=self.check_pending_actions, daemon=True).start()

        self.icon.run()


def main():
    app = TrayApp()
    app.run()


if __name__ == "__main__":
    main()
