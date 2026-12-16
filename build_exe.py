"""Script per compilare Manuel D'Amelia: La Grande Reaction in un .exe standalone."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def build() -> int:
    root = Path(__file__).resolve().parent
    data_sep = ";" if sys.platform == "win32" else ":"
    icon_path = root / "assets" / "icon.ico"
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--name",
        "ManuelDAmelia",
        *(["--icon", str(icon_path)] if icon_path.exists() else []),
        "--add-data",
        f"{root / 'data'}{data_sep}data",
        "--add-data",
        f"{root / 'assets'}{data_sep}assets",
        "--hidden-import",
        "pygame",
        "--hidden-import",
        "PIL",
        "--hidden-import",
        "numpy",
        str(root / "main.py"),
    ]
    print("Esecuzione PyInstaller:", " ".join(cmd))
    return subprocess.call(cmd, cwd=str(root))


if __name__ == "__main__":
    raise SystemExit(build())
