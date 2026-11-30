"""Simple Tkinter windows for Action Pending, Scan History and Whitelist."""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from typing import Callable, List, Dict, Any

from core.db.manager import DatabaseManager
from core.actions.executor import ActionExecutor


class ActionPendingWindow:
    def __init__(self, db: DatabaseManager, on_update: Callable = None):
        self.db = db
        self.executor = ActionExecutor()
        self.on_update = on_update
        self.window = tk.Toplevel()
        self.window.title("Action Pending")
        self.window.geometry("700x400")
        self.window.attributes("-topmost", True)

        self.tree = ttk.Treeview(
            self.window,
            columns=("id", "type", "command", "description"),
            show="headings",
        )
        self.tree.heading("id", text="ID")
        self.tree.heading("type", text="Tipo")
        self.tree.heading("command", text="Comando")
        self.tree.heading("description", text="Descrizione")
        self.tree.column("id", width=50)
        self.tree.column("type", width=100)
        self.tree.column("command", width=250)
        self.tree.column("description", width=250)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        btn_frame = tk.Frame(self.window)
        btn_frame.pack(pady=10)

        tk.Button(btn_frame, text="Approva selezionata", command=self.approve).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Rifiuta selezionata", command=self.reject).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Aggiorna", command=self.refresh).pack(side=tk.LEFT, padx=5)

        self.refresh()

    def refresh(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        actions = self.db.get_pending_actions()
        for a in actions:
            self.tree.insert(
                "",
                tk.END,
                values=(
                    a["id"],
                    a["action_type"],
                    a["command"][:80],
                    a["description"][:80] if a["description"] else "",
                ),
            )

    def _selected_action(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Selezione", "Seleziona un'azione.")
            return None
        values = self.tree.item(sel[0])["values"]
        return {
            "id": int(values[0]),
            "action_type": values[1],
            "command": values[2],
            "description": values[3],
        }

    def approve(self):
        action = self._selected_action()
        if action is None:
            return

        confirm = messagebox.askyesno(
            "Conferma",
            f"Vuoi davvero eseguire questa azione?\n\nTipo: {action['action_type']}\nComando: {action['command']}"
        )
        if not confirm:
            return

        success, msg = self.executor.execute(
            action_type=action["action_type"],
            command=action["command"],
            target=action["command"],
        )

        new_status = "executed" if success else "failed"
        with self.db._conn() as conn:
            conn.execute(
                "UPDATE actions SET status=?, resolved_at=datetime('now') WHERE id=?",
                (new_status, action["id"]),
            )
            conn.commit()

        if success:
            messagebox.showinfo("Eseguita", msg)
        else:
            messagebox.showerror("Errore", msg)

        self.refresh()
        if self.on_update:
            self.on_update()

    def reject(self):
        action = self._selected_action()
        if action is None:
            return
        with self.db._conn() as conn:
            conn.execute(
                "UPDATE actions SET status='rejected', resolved_at=datetime('now') WHERE id=?",
                (action["id"],),
            )
            conn.commit()
        messagebox.showinfo("Rifiutata", f"Azione {action['id']} rifiutata.")
        self.refresh()
        if self.on_update:
            self.on_update()


class HistoryWindow:
    def __init__(self, db: DatabaseManager):
        self.db = db
        self.window = tk.Toplevel()
        self.window.title("Storico Scan (ultimi 10)")
        self.window.geometry("850x450")
        self.window.attributes("-topmost", True)

        self.tree = ttk.Treeview(
            self.window,
            columns=("status", "id", "started", "type", "detections", "summary"),
            show="headings",
        )
        self.tree.heading("status", text="Stato")
        self.tree.heading("id", text="ID")
        self.tree.heading("started", text="Inizio")
        self.tree.heading("type", text="Tipo")
        self.tree.heading("detections", text="Rilevamenti")
        self.tree.heading("summary", text="Riassunto AI")

        self.tree.column("status", width=110)
        self.tree.column("id", width=40)
        self.tree.column("started", width=140)
        self.tree.column("type", width=110)
        self.tree.column("detections", width=90)
        self.tree.column("summary", width=320)

        self.tree.tag_configure("no_threats", background="#e8f5e9")
        self.tree.tag_configure("suspicious", background="#fff8e1")
        self.tree.tag_configure("malicious", background="#ffebee")

        self.tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        tk.Button(self.window, text="Aggiorna", command=self.refresh).pack(pady=5)

        self.refresh()

    def _detect_status(self, summary: str) -> str:
        if not summary:
            return "no_threats"
        s = summary.lower()
        if "no threats found" in s:
            return "no_threats"
        if "suspicious" in s:
            return "suspicious"
        if "malicious" in s:
            return "malicious"
        return "no_threats"

    def refresh(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        scans = self.db.get_recent_scans(10)
        for s in scans:
            summary = s["ai_summary"] or ""
            status = self._detect_status(summary)

            status_label = {
                "no_threats": "No threats",
                "suspicious": "Suspicious",
                "malicious": "Malicious",
            }.get(status, "Unknown")

            self.tree.insert(
                "",
                tk.END,
                values=(
                    status_label,
                    s["id"],
                    s["started_at"][:19].replace("T", " "),
                    s["scan_type"],
                    s["detections"],
                    summary[:90],
                ),
                tags=(status,),
            )


class WhitelistWindow:
    def __init__(self, db: DatabaseManager):
        self.db = db
        self.window = tk.Toplevel()
        self.window.title("Whitelist")
        self.window.geometry("750x420")
        self.window.attributes("-topmost", True)

        self.tree = ttk.Treeview(
            self.window,
            columns=("id", "path", "hash", "rule", "reason"),
            show="headings",
        )
        self.tree.heading("id", text="ID")
        self.tree.heading("path", text="Percorso")
        self.tree.heading("hash", text="SHA256")
        self.tree.heading("rule", text="Regola")
        self.tree.heading("reason", text="Motivo")
        self.tree.column("id", width=40)
        self.tree.column("path", width=250)
        self.tree.column("hash", width=120)
        self.tree.column("rule", width=120)
        self.tree.column("reason", width=180)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        btn_frame = tk.Frame(self.window)
        btn_frame.pack(pady=8)

        tk.Button(btn_frame, text="Aggiungi percorso", command=self.add_path).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Aggiungi regola", command=self.add_rule).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Rimuovi selezionato", command=self.remove).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Aggiorna", command=self.refresh).pack(side=tk.LEFT, padx=5)

        self.refresh()

    def refresh(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        with self.db._conn() as conn:
            conn.row_factory = __import__("sqlite3").Row
            cur = conn.execute("SELECT * FROM whitelist ORDER BY id DESC")
            for row in cur.fetchall():
                self.tree.insert(
                    "",
                    tk.END,
                    values=(
                        row["id"],
                        row["path"] or "",
                        (row["hash_sha256"] or "")[:16] + "..." if row["hash_sha256"] else "",
                        row["rule_name"] or "",
                        row["reason"] or "",
                    ),
                )

    def add_path(self):
        path = simpledialog.askstring("Whitelist", "Percorso da aggiungere:")
        if path:
            reason = simpledialog.askstring("Motivo", "Motivo (opzionale):") or ""
            self.db.add_to_whitelist(path=path, reason=reason)
            self.refresh()

    def add_rule(self):
        rule = simpledialog.askstring("Whitelist", "Nome regola da ignorare:")
        if rule:
            reason = simpledialog.askstring("Motivo", "Motivo (opzionale):") or ""
            self.db.add_to_whitelist(rule=rule, reason=reason)
            self.refresh()

    def remove(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Selezione", "Seleziona una voce.")
            return
        item_id = int(self.tree.item(sel[0])["values"][0])
        with self.db._conn() as conn:
            conn.execute("DELETE FROM whitelist WHERE id=?", (item_id,))
            conn.commit()
        self.refresh()
