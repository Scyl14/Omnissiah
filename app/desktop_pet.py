"""Windows-only desktop pet (servoskull). Transparent, borderless, always on top. Static in corner with speech balloon."""

import os
import threading
from pathlib import Path
from typing import Optional, List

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
    from PIL import Image, ImageTk, ImageDraw, ImageFont

    class DesktopPet:
        def __init__(self, settings):
            self.settings = settings
            self.root: Optional[tk.Tk] = None
            self.running = False
            self.thread: Optional[threading.Thread] = None
            self.pet_size = 220
            self.frames: List[ImageTk.PhotoImage] = []
            self.frame_index = 0
            self.canvas = None
            self.image_id = None
            self.balloon_id = None
            self.assets_dir = Path(__file__).parent.parent / "assets" / "pet"
            self._balloon_after = None

        def _load_frames(self):
            if not self.assets_dir.exists():
                return
            paths = sorted(self.assets_dir.glob("frame_*.png"))
            for p in paths[:40]:
                try:
                    img = Image.open(p).convert("RGBA").resize((self.pet_size, self.pet_size), Image.NEAREST)
                    self.frames.append(ImageTk.PhotoImage(img))
                except Exception:
                    continue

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
            if not self.root or not self.running:
                return
            # Schedule on the Tk thread
            self.root.after(0, lambda: self._show_balloon(text))

        def _show_balloon(self, text: str):
            if not self.canvas:
                return
            # Remove previous balloon
            if self.balloon_id:
                self.canvas.delete(self.balloon_id)
                self.balloon_id = None
            if self._balloon_after:
                self.root.after_cancel(self._balloon_after)

            # Simple balloon as text above the skull
            self.balloon_id = self.canvas.create_text(
                self.pet_size // 2,
                30,
                text=text[:80],
                fill="white",
                font=("Consolas", 9),
                width=self.pet_size - 20,
                justify="center",
            )
            # Auto-hide after 6 seconds
            self._balloon_after = self.root.after(6000, self._hide_balloon)

        def _hide_balloon(self):
            if self.balloon_id and self.canvas:
                self.canvas.delete(self.balloon_id)
                self.balloon_id = None

        def _animate(self):
            if not self.running or not self.frames or not self.canvas:
                return
            self.frame_index = (self.frame_index + 1) % len(self.frames)
            if self.image_id:
                self.canvas.itemconfig(self.image_id, image=self.frames[self.frame_index])
            self.root.after(120, self._animate)

        def _run(self):
            self.root = tk.Tk()
            self.root.overrideredirect(True)
            self.root.attributes("-topmost", True)
            self.root.attributes("-transparentcolor", "black")
            self.root.configure(bg="black")

            screen_w = self.root.winfo_screenwidth()
            screen_h = self.root.winfo_screenheight()
            # Fixed bottom-right corner
            x = screen_w - self.pet_size - 30
            y = screen_h - self.pet_size - 80
            self.root.geometry(f"{self.pet_size}x{self.pet_size}+{x}+{y}")

            self.canvas = tk.Canvas(
                self.root,
                width=self.pet_size,
                height=self.pet_size,
                bg="black",
                highlightthickness=0,
            )
            self.canvas.pack()

            self._load_frames()
            if self.frames:
                self.image_id = self.canvas.create_image(
                    self.pet_size // 2, self.pet_size // 2 + 20, image=self.frames[0]
                )
                self.root.after(120, self._animate)
            else:
                self.canvas.create_oval(40, 40, 180, 180, fill="#3a3a3a", outline="")

            self.root.mainloop()
