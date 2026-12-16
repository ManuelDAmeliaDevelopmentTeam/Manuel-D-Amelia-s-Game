"""Risoluzione percorsi compatibile sia con Python standard che con PyInstaller .exe."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def get_resource_root() -> Path:
    """Restituisce la directory radice delle risorse (supporta sys._MEIPASS)."""
    if hasattr(sys, "_MEIPASS"):
        return Path(getattr(sys, "_MEIPASS"))
    return Path(__file__).resolve().parent.parent


def get_override_root() -> Path:
    """Restituisce la directory degli override esterni (accanto all'.exe se compilato)."""
    if hasattr(sys, "_MEIPASS"):
        ext = Path(sys.executable).resolve().parent / "assets_override"
        if ext.exists():
            return ext
    return get_resource_root() / "assets_override"


def get_save_dir() -> Path:
    """Restituisce una directory scrivibile per i file di salvataggio."""
    if hasattr(sys, "_MEIPASS"):
        appdata = os.environ.get("APPDATA") or str(Path.home())
        save_dir = Path(appdata) / "ManuelDAmeliaGame"
        save_dir.mkdir(parents=True, exist_ok=True)
        return save_dir
    return Path(__file__).resolve().parent.parent
