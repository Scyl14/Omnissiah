"""Eric Zimmerman tools wrapper (Windows, Full Aggressive Scan only)."""

import subprocess
import csv
import json
from pathlib import Path
from typing import List, Dict, Any
from tempfile import TemporaryDirectory

from .base import BaseScanner


class ZimmermanScanner(BaseScanner):
    """On-demand only. Tools are downloaded when user enables Full Aggressive Scan."""

    TOOLS = {
        "PECmd": {
            "exe": "PECmd.exe",
            "args": ["-d", "{prefetch}", "--csv", "{out}", "--csvf", "prefetch.csv"],
            "source": "prefetch",
        },
        "AmcacheParser": {
            "exe": "AmcacheParser.exe",
            "args": ["-f", "{amcache}", "--csv", "{out}", "--csvf", "amcache.csv"],
            "source": "amcache",
        },
        "AppCompatCacheParser": {
            "exe": "AppCompatCacheParser.exe",
            "args": ["--csv", "{out}", "--csvf", "shimcache.csv"],
            "source": "shimcache",
        },
        "SBECmd": {
            "exe": "SBECmd.exe",
            "args": ["-d", "{usrclass}", "--csv", "{out}", "--csvf", "shellbags.csv"],
            "source": "shellbags",
        },
        "JLECmd": {
            "exe": "JLECmd.exe",
            "args": ["-d", "{jumplists}", "--csv", "{out}", "--csvf", "jumplists.csv"],
            "source": "jumplists",
        },
    }

    def is_available(self) -> bool:
        tools_dir = self.tools_dir / "zimmerman"
        return tools_dir.exists() and any(tools_dir.glob("*.exe"))

    def _run_tool(self, name: str, config: dict, out_dir: Path) -> List[Dict[str, Any]]:
        exe = self.tools_dir / "zimmerman" / config["exe"]
        if not exe.exists():
            return []

        # Default system paths (Windows)
        system_root = Path(os.environ.get("SystemRoot", "C:\\Windows"))
        user_profile = Path.home()

        placeholders = {
            "prefetch": str(system_root / "Prefetch"),
            "amcache": str(system_root / "appcompat" / "Programs" / "Amcache.hve"),
            "usrclass": str(user_profile / "AppData" / "Local" / "Microsoft" / "Windows" / "UsrClass.dat"),
            "jumplists": str(user_profile / "AppData" / "Roaming" / "Microsoft" / "Windows" / "Recent" / "AutomaticDestinations"),
            "out": str(out_dir),
        }

        args = [str(exe)]
        for arg in config["args"]:
            args.append(arg.format(**placeholders))

        try:
            subprocess.run(args, capture_output=True, timeout=120, check=False)
        except Exception:
            return []

        # Parse CSV if present
        csv_file = out_dir / f"{config['source']}.csv"
        if not csv_file.exists():
            # Some tools use different names
            csvs = list(out_dir.glob("*.csv"))
            if not csvs:
                return []
            csv_file = csvs[0]

        findings = []
        try:
            with open(csv_file, "r", encoding="utf-8", errors="ignore") as f:
                reader = csv.DictReader(f)
                for i, row in enumerate(reader):
                    if i > 50:  # limit to avoid huge results
                        break
                    path = row.get("FullPath") or row.get("Path") or row.get("Executable") or ""
                    if not path:
                        continue
                    findings.append(self.normalize_finding(
                        source=f"zimmerman_{config['source']}",
                        path=path,
                        rule=config["source"],
                        risk="medium",
                        details={"raw": {k: v for k, v in list(row.items())[:8]}}
                    ))
        except Exception:
            pass

        return findings

    def scan(self, paths: List[str] = None) -> List[Dict[str, Any]]:
        if not self.is_available():
            return []

        findings = []
        with TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            for name, config in self.TOOLS.items():
                findings.extend(self._run_tool(name, config, out_dir))

        return findings
