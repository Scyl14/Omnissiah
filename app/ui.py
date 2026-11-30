"""Tkinter windows for Action Pending, Scan History, Whitelist and Watched Folders."""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
from typing import Callable, List, Dict, Any
from pathlib import Path

from core.db.manager import DatabaseManager
from core.actions.executor import ActionExecutor
from core.settings import Settings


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
        self.tree.heading("type", text="Type")
        self.tree.heading("command", text="Command")
        self.tree.heading("description", text="Description")
        self.tree.column("id", width=50)
        self.tree.column("type", width=100)
        self.tree.column("command", width=250)
        self.tree.column("description", width=250)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        btn_frame = tk.Frame(self.window)
        btn_frame.pack(pady=10)

        tk.Button(btn_frame, text="Approve Selected", command=self.approve).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Reject Selected", command=self.reject).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Refresh", command=self.refresh).pack(side=tk.LEFT, padx=5)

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
            messagebox.showwarning("Selection", "Select an action.")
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
            "Confirm",
            f"Do you really want to execute this action?\n\nType: {action['action_type']}\nCommand: {action['command']}"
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
            messagebox.showinfo("Executed", msg)
        else:
            messagebox.showerror("Error", msg)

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
        messagebox.showinfo("Rejected", f"Action {action['id']} rejected.")
        self.refresh()
        if self.on_update:
            self.on_update()


class HistoryWindow:
    def __init__(self, db: DatabaseManager):
        self.db = db
        self.window = tk.Toplevel()
        self.window.title("Scan History (last 10)")
        self.window.geometry("850x450")
        self.window.attributes("-topmost", True)

        self.tree = ttk.Treeview(
            self.window,
            columns=("status", "id", "started", "type", "detections", "summary"),
            show="headings",
        )
        self.tree.heading("status", text="Status")
        self.tree.heading("id", text="ID")
        self.tree.heading("started", text="Started")
        self.tree.heading("type", text="Type")
        self.tree.heading("detections", text="Detections")
        self.tree.heading("summary", text="AI Summary")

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

        tk.Button(self.window, text="Refresh", command=self.refresh).pack(pady=5)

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
        self.tree.heading("path", text="Path")
        self.tree.heading("hash", text="SHA256")
        self.tree.heading("rule", text="Rule")
        self.tree.heading("reason", text="Reason")
        self.tree.column("id", width=40)
        self.tree.column("path", width=250)
        self.tree.column("hash", width=120)
        self.tree.column("rule", width=120)
        self.tree.column("reason", width=180)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        btn_frame = tk.Frame(self.window)
        btn_frame.pack(pady=8)

        tk.Button(btn_frame, text="Add Path", command=self.add_path).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Add Rule", command=self.add_rule).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Remove Selected", command=self.remove).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Refresh", command=self.refresh).pack(side=tk.LEFT, padx=5)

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
        path = simpledialog.askstring("Whitelist", "Path to add:")
        if path:
            reason = simpledialog.askstring("Reason", "Reason (optional):") or ""
            self.db.add_to_whitelist(path=path, reason=reason)
            self.refresh()

    def add_rule(self):
        rule = simpledialog.askstring("Whitelist", "Rule name to ignore:")
        if rule:
            reason = simpledialog.askstring("Reason", "Reason (optional):") or ""
            self.db.add_to_whitelist(rule=rule, reason=reason)
            self.refresh()

    def remove(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Selection", "Select an entry.")
            return
        item_id = int(self.tree.item(sel[0])["values"][0])
        with self.db._conn() as conn:
            conn.execute("DELETE FROM whitelist WHERE id=?", (item_id,))
            conn.commit()
        self.refresh()


class WatchedFoldersWindow:
    """Manage extra folders monitored for downloads."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.window = tk.Toplevel()
        self.window.title("Watched Folders")
        self.window.geometry("600x350")
        self.window.attributes("-topmost", True)

        tk.Label(
            self.window,
            text="Downloads is always watched. Add extra folders below.",
            font=("Segoe UI", 9),
        ).pack(pady=8)

        self.listbox = tk.Listbox(self.window, height=10)
        self.listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        btn_frame = tk.Frame(self.window)
        btn_frame.pack(pady=8)

        tk.Button(btn_frame, text="Add Folder", command=self.add_folder).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Remove Selected", command=self.remove_folder).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Close", command=self.window.destroy).pack(side=tk.LEFT, padx=5)

        self.refresh()

    def refresh(self):
        self.listbox.delete(0, tk.END)
        for folder in self.settings.watched_folders:
            self.listbox.insert(tk.END, folder)

    def add_folder(self):
        path = filedialog.askdirectory(title="Select folder to watch")
        if path:
            self.settings.add_watched_folder(path)
            self.refresh()
            messagebox.showinfo("Added", f"Folder added. Restart the app to apply changes.\n{path}")

    def remove_folder(self):
        sel = self.listbox.curselection()
        if not sel:
            messagebox.showwarning("Selection", "Select a folder.")
            return
        path = self.listbox.get(sel[0])
        self.settings.remove_watched_folder(path)
        self.refresh()
