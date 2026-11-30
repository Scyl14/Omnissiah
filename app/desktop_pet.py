"""Windows-only desktop pet (servoskull). Transparent, borderless, always on top."""

import os
import random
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
    from PIL import Image, ImageTk

    class DesktopPet:
        def __init__(self, settings):
            self.settings = settings
            self.root: Optional[tk.Tk] = None
            self.running = False
            self.thread: Optional[threading.Thread] = None
            self.size = 200
            self.frames: List[ImageTk.PhotoImage] = []
            self.frame_index = 0
            self.canvas = None
            self.image_id = None
            # Look for frames in assets/pet/
            self.assets_dir = Path(__file__).parent.parent / "assets" / "pet"

        def _load_frames(self):
            if not self.assets_dir.exists():
                return
            paths = sorted(self.assets_dir.glob("frame_*.png")) + sorted(self.assets_dir.glob("frame_*.jpg"))
            for p in paths[:8]:
                try:
                    img = Image.open(p).convert("RGBA").resize((self.size, self.size), Image.NEAREST)
                    # Make pure black transparent
                    datas = img.getdata()
                    new_data = []
                    for item in datas:
                        if item[0] < 15 and item[1] < 15 and item[2] < 15:
                            new_data.append((0, 0, 0, 0))
                        else:
                            new_data.append(item)
                    img.putdata(new_data)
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
            # Speech bubble can be added later as a second transparent window
            print(f"[Pet] {text}")

        def _animate(self):
            if not self.running or not self.frames or not self.canvas:
                return
            self.frame_index = (self.frame_index + 1) % len(self.frames)
            if self.image_id:
                self.canvas.itemconfig(self.image_id, image=self.frames[self.frame_index])
            self.root.after(180, self._animate)

        def _run(self):
            self.root = tk.Tk()
            self.root.overrideredirect(True)
            self.root.attributes("-topmost", True)
            self.root.attributes("-transparentcolor", "black")
            self.root.configure(bg="black")

            screen_w = self.root.winfo_screenwidth()
            screen_h = self.root.winfo_screenheight()
            x = random.randint(50, max(60, screen_w - self.size - 50))
            y = random.randint(50, max(60, screen_h - self.size - 50))
            self.root.geometry(f"{self.size}x{self.size}+{x}+{y}")

            self.canvas = tk.Canvas(
                self.root,
                width=self.size,
                height=self.size,
                bg="black",
                highlightthickness=0,
            )
            self.canvas.pack()

            self._load_frames()
            if self.frames:
                self.image_id = self.canvas.create_image(self.size // 2, self.size // 2, image=self.frames[0])
                self.root.after(180, self._animate)
            else:
                # Fallback placeholder
                self.canvas.create_oval(30, 30, 170, 170, fill="#3a3a3a", outline="")

            def move_loop():
                if not self.running or not self.settings.pet_movement:
                    return
                try:
                    nx = random.randint(50, max(60, screen_w - self.size - 50))
                    ny = random.randint(50, max(60, screen_h - self.size - 50))
                    self.root.geometry(f"{self.size}x{self.size}+{nx}+{ny}")
                except Exception:
                    pass
                self.root.after(90000, move_loop)

            self.root.after(3000, move_loop)
            self.root.mainloop()
