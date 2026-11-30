"""On-demand downloader for Eric Zimmerman tools (Windows only)."""

import os
import zipfile
import requests
from pathlib import Path
from typing import Tuple

from core.config import TOOLS_DIR


# Official download page: https://ericzimmerman.github.io/#!index.md
# These are direct links to the latest known stable builds (update as needed)
ZIMMERMAN_TOOLS = {
    "PECmd": "https://download.ericzimmermanstools.com/PECmd.zip",
    "AmcacheParser": "https://download.ericzimmermanstools.com/AmcacheParser.zip",
    "AppCompatCacheParser": "https://download.ericzimmermanstools.com/AppCompatCacheParser.zip",
    "SBECmd": "https://download.ericzimmermanstools.com/SBECmd.zip",
    "JLECmd": "https://download.ericzimmermanstools.com/JLECmd.zip",
}


class ZimmermanDownloader:
    def __init__(self):
        self.dest = TOOLS_DIR / "zimmerman"
        self.dest.mkdir(parents=True, exist_ok=True)

    def is_downloaded(self) -> bool:
        return self.dest.exists() and any(self.dest.glob("*.exe"))

    def download_all(self, progress_callback=None) -> Tuple[bool, str]:
        """Download and extract all Zimmerman tools. Returns (success, message)."""
        if os.name != "nt":
            return False, "Zimmerman tools are Windows-only."

        try:
            for name, url in ZIMMERMAN_TOOLS.items():
                if progress_callback:
                    progress_callback(f"Downloading {name}...")

                zip_path = self.dest / f"{name}.zip"
                resp = requests.get(url, timeout=120, stream=True)
                resp.raise_for_status()

                with open(zip_path, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=8192):
                        f.write(chunk)

                # Extract
                with zipfile.ZipFile(zip_path, "r") as zf:
                    zf.extractall(self.dest)

                zip_path.unlink(missing_ok=True)

            return True, f"Zimmerman tools downloaded to {self.dest}"

        except Exception as e:
            return False, f"Download failed: {e}"
