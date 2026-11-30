"""Windows-only desktop pet (servoskull). Transparent, borderless, always on top."""

import os
import random
import threading
import time
from pathlib import Path
from typing import Optional

# Only available on Windows
if os.name != "nt":
    class DesktopPet:
        def __init__(self, *args, **kwargs):
            pass
        def start(self):
            pass
        def stop(self):
            pass
        def show_message(self, text: str):
            pass
else:
    import tkinter as tk
    from PIL import Image, ImageTk

    class DesktopPet:
        def __init__(self, settings):
            self.settings = settings
            self.root: Optional[tk.Tk] = None
            self.running = False
            self.thread: Optional[threading.Thread] = None
            # Placeholder: in real build load actual frames
            self.size = 180

        def start(self):
            if not self.settings.enable_desktop_pet:
                return
            if self.running:
                return
            self.running = True
            self.thread = threading.Thread(target=self._run, daemon=True)
            self.thread.start()

        def stop(self):
            self.running = False
            if self.root:
                try:
                    self.root.quit()
                    self.root.destroy()
                except Exception:
                    pass

        def show_message(self, text: str):
            # TODO: draw speech bubble next to the pet
            # For now just print / could use a second transparent window
            print(f"[Pet] {text}")

        def _run(self):
            self.root = tk.Tk()
            self.root.overrideredirect(True)          # no title bar / borders
            self.root.attributes("-topmost", True)
            self.root.attributes("-transparentcolor", "black")
            self.root.configure(bg="black")

            # Position
            screen_w = self.root.winfo_screenwidth()
            screen_h = self.root.winfo_screenheight()
            x = random.randint(50, screen_w - self.size - 50)
            y = random.randint(50, screen_h - self.size - 50)
            self.root.geometry(f"{self.size}x{self.size}+{x}+{y}")

            # Canvas with black background (will be transparent)
            canvas = tk.Canvas(
                self.root,
                width=self.size,
                height=self.size,
                bg="black",
                highlightthickness=0,
            )
            canvas.pack()

            # TODO: load and animate real frames of the servoskull
            # For now draw a simple placeholder circle so the window exists
            canvas.create_oval(20, 20, 160, 160, fill="#3a3a3a", outline="")

            def move_loop():
                if not self.running or not self.settings.pet_movement:
                    return
                try:
                    nx = random.randint(50, screen_w - self.size - 50)
                    ny = random.randint(50, screen_h - self.size - 50)
                    self.root.geometry(f"{self.size}x{self.size}+{nx}+{ny}")
                except Exception:
                    pass
                self.root.after(90000, move_loop)  # move every ~90s

            self.root.after(2000, move_loop)
            self.root.mainloop()
