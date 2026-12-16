"""Genera l'installer Windows UAC completo: dist/ManuelDAmelia_Setup.exe."""

from __future__ import annotations

import subprocess
import sys
import zipfile
from pathlib import Path


def build_setup() -> int:
    root = Path(__file__).resolve().parent
    build_dir = root / "build"
    onedir_dist = build_dir / "onedir_dist"
    onedir_work = build_dir / "onedir_work"
    payload_zip = build_dir / "payload.zip"
    data_sep = ";" if sys.platform == "win32" else ":"
    icon_path = root / "assets" / "icon.ico"

    # 1. Compila il gioco in modalità --onedir (avvio istantaneo in Program Files con tutte le DLL e asset)
    cmd_game = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        "--windowed",
        "--name",
        "ManuelDAmelia",
        *(["--icon", str(icon_path)] if icon_path.exists() else []),
        "--distpath",
        str(onedir_dist),
        "--workpath",
        str(onedir_work),
        "--specpath",
        str(build_dir),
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
    print("[1/3] Compilazione pacchetto --onedir...")
    rc = subprocess.call(cmd_game, cwd=str(root))
    if rc != 0:
        return rc

    # 2. Comprimi l'intera cartella con tutte le dipendenze in build/payload.zip
    game_dir = onedir_dist / "ManuelDAmelia"
    print(f"[2/3] Compressione dipendenze in {payload_zip}...")
    with zipfile.ZipFile(payload_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for file_path in game_dir.rglob("*"):
            if file_path.is_file():
                zf.write(file_path, file_path.relative_to(game_dir))

    # 3. Compila installer_app.py con --uac-admin -> dist/ManuelDAmelia_Setup.exe
    cmd_setup = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--uac-admin",
        "--name",
        "ManuelDAmelia_Setup",
        *(["--icon", str(icon_path)] if icon_path.exists() else []),
        "--add-data",
        f"{payload_zip}{data_sep}.",
        str(root / "installer_app.py"),
    ]
    print("[3/3] Compilazione installer dist/ManuelDAmelia_Setup.exe (UAC Admin)...")
    return subprocess.call(cmd_setup, cwd=str(root))


if __name__ == "__main__":
    raise SystemExit(build_setup())
