"""Installer GUI per Windows: installa Manuel D'Amelia e tutte le dipendenze in C:\\Program Files\\Manuel D'Amelia."""

from __future__ import annotations

import argparse
import ctypes
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
import urllib.request
import winreg
import zipfile
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

APP_NAME = "Manuel D'Amelia: Salva Sardina a Predappio"
APP_VERSION = "2.0.0"
PUBLISHER = "Manuel D'Amelia Crew"
DEFAULT_INSTALL_DIR = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Manuel D'Amelia"
VCREDIST_URL = "https://aka.ms/vs/17/release/vc_redist.x64.exe"
UNINSTALL_REG_KEY = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\ManuelDAmelia"


def get_payload_zip() -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent / "build"))
    return base / "payload.zip"


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def _create_shortcut(lnk_path: Path, target_exe: Path, work_dir: Path, desc: str) -> None:
    ps_script = (
        f'$ws = New-Object -ComObject WScript.Shell; '
        f'$sc = $ws.CreateShortcut("{lnk_path}"); '
        f'$sc.TargetPath = "{target_exe}"; '
        f'$sc.WorkingDirectory = "{work_dir}"; '
        f'$sc.Description = "{desc}"; '
        f'$sc.IconLocation = "{target_exe},0"; '
        f'$sc.Save()'
    )
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
        check=False,
        creationflags=creationflags,
    )


def _write_uninstaller(install_dir: Path) -> Path:
    uninst = install_dir / "Uninstall.bat"
    script = (
        "@echo off\n"
        "echo Disinstallazione di Manuel D'Amelia in corso...\n"
        'del /f /q "%USERPROFILE%\\Desktop\\Manuel D\'Amelia.lnk" 2>nul\n'
        'del /f /q "%PUBLIC%\\Desktop\\Manuel D\'Amelia.lnk" 2>nul\n'
        'rmdir /s /q "%ProgramData%\\Microsoft\\Windows\\Start Menu\\Programs\\Manuel D\'Amelia" 2>nul\n'
        f'reg delete "HKLM\\{UNINSTALL_REG_KEY}" /f 2>nul\n'
        'start "" /b cmd /c "timeout /t 2 >nul & rmdir /s /q \\"%~dp0\\""\n'
        "echo Disinstallazione completata!\n"
    )
    uninst.write_text(script, encoding="utf-8")
    return uninst


def _register_uninstall(install_dir: Path, exe_path: Path, uninst_path: Path) -> None:
    try:
        with winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, UNINSTALL_REG_KEY) as key:
            winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, APP_NAME)
            winreg.SetValueEx(key, "DisplayVersion", 0, winreg.REG_SZ, APP_VERSION)
            winreg.SetValueEx(key, "Publisher", 0, winreg.REG_SZ, PUBLISHER)
            winreg.SetValueEx(key, "InstallLocation", 0, winreg.REG_SZ, str(install_dir))
            winreg.SetValueEx(key, "DisplayIcon", 0, winreg.REG_SZ, str(exe_path))
            winreg.SetValueEx(key, "UninstallString", 0, winreg.REG_SZ, f'cmd /c "{uninst_path}"')
            winreg.SetValueEx(key, "NoModify", 0, winreg.REG_DWORD, 1)
            winreg.SetValueEx(key, "NoRepair", 0, winreg.REG_DWORD, 1)
    except OSError:
        pass


def ensure_vcredist(log_fn=None) -> None:
    """Scarica e installa Microsoft VC++ Redistributable x64 se mancante su Windows."""
    sys32 = Path(os.environ.get("WINDIR", r"C:\Windows")) / "System32"
    if (sys32 / "vcruntime140.dll").exists() and (sys32 / "vcruntime140_1.dll").exists():
        if log_fn:
            log_fn("Runtime Microsoft Visual C++ gia' presente.")
        return

    if log_fn:
        log_fn("Download Microsoft Visual C++ Redistributable x64...")
    tmp_exe = Path(tempfile.gettempdir()) / "vc_redist_manuel.x64.exe"
    try:
        urllib.request.urlretrieve(VCREDIST_URL, str(tmp_exe))
        if log_fn:
            log_fn("Installazione Runtime Visual C++ in corso...")
        subprocess.run(
            [str(tmp_exe), "/install", "/quiet", "/norestart"],
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except Exception as exc:
        if log_fn:
            log_fn(f"Nota: download VC++ saltato ({exc}); uso librerie integrate.")
    finally:
        if tmp_exe.exists():
            tmp_exe.unlink(missing_ok=True)


def install_game(
    payload_zip: Path,
    target_dir: Path,
    create_desktop: bool = True,
    create_start_menu: bool = True,
    install_vcredist: bool = True,
    progress_fn=None,
    log_fn=None,
) -> Path:
    """Estrae gioco + tutte le dipendenze in target_dir e crea collegamenti/registro."""
    if not payload_zip.exists():
        raise FileNotFoundError(f"Archivio di installazione non trovato: {payload_zip}")

    if install_vcredist:
        if progress_fn:
            progress_fn(8)
        ensure_vcredist(log_fn=log_fn)

    if log_fn:
        log_fn(f"Preparazione cartella: {target_dir}")
    target_dir.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(payload_zip, "r") as zf:
        members = zf.infolist()
        total = max(1, len(members))
        for idx, member in enumerate(members, start=1):
            zf.extract(member, target_dir)
            if progress_fn and (idx % 12 == 0 or idx == total):
                pct = 15 + int((idx / total) * 75)
                progress_fn(pct)
                if log_fn and idx % 60 == 0:
                    log_fn(f"Estrazione file {idx}/{total}...")

    exe_path = target_dir / "ManuelDAmelia.exe"
    if not exe_path.exists():
        raise FileNotFoundError(f"Eseguibile non trovato dopo l'estrazione: {exe_path}")

    if progress_fn:
        progress_fn(93)

    uninst_path = _write_uninstaller(target_dir)
    _register_uninstall(target_dir, exe_path, uninst_path)

    if create_desktop:
        if log_fn:
            log_fn("Creazione collegamento sul Desktop...")
        desk = Path(os.environ.get("PUBLIC", r"C:\Users\Public")) / "Desktop"
        if not desk.exists():
            desk = Path.home() / "Desktop"
        _create_shortcut(desk / "Manuel D'Amelia.lnk", exe_path, target_dir, APP_NAME)

    if create_start_menu:
        if log_fn:
            log_fn("Creazione collegamento nel Menu Start...")
        sm_dir = Path(os.environ.get("ProgramData", r"C:\ProgramData")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Manuel D'Amelia"
        sm_dir.mkdir(parents=True, exist_ok=True)
        _create_shortcut(sm_dir / "Manuel D'Amelia.lnk", exe_path, target_dir, APP_NAME)

    if progress_fn:
        progress_fn(100)
    if log_fn:
        log_fn("Installazione completata con successo!")
    return exe_path


class InstallerGUI:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title(f"Installazione — {APP_NAME}")
        self.root.geometry("620x450")
        self.root.resizable(False, False)
        self.root.configure(bg="#14182e")

        self.dir_var = tk.StringVar(value=str(DEFAULT_INSTALL_DIR))
        self.desktop_var = tk.BooleanVar(value=True)
        self.startmenu_var = tk.BooleanVar(value=True)
        self.vcredist_var = tk.BooleanVar(value=True)
        self.launch_var = tk.BooleanVar(value=True)
        self.status_var = tk.StringVar(value="Pronto per installare tutte le dipendenze e il gioco.")

        self._build_ui()

    def _build_ui(self) -> None:
        tk.Label(
            self.root,
            text="MANUEL D'AMELIA",
            font=("Segoe UI", 22, "bold"),
            fg="#ffd54f",
            bg="#14182e",
        ).pack(pady=(18, 2))
        tk.Label(
            self.root,
            text="Salva Sardina a Predappio  •  Programma di Installazione Windows",
            font=("Segoe UI", 10, "bold"),
            fg="#ff8ab4",
            bg="#14182e",
        ).pack(pady=(0, 14))

        frame = tk.Frame(self.root, bg="#1d2342", padx=18, pady=14, highlightbackground="#3a4a82", highlightthickness=1)
        frame.pack(fill="x", padx=24)

        tk.Label(frame, text="Cartella di installazione:", font=("Segoe UI", 10, "bold"), fg="#e8efff", bg="#1d2342").pack(anchor="w")
        row = tk.Frame(frame, bg="#1d2342")
        row.pack(fill="x", pady=(4, 10))
        tk.Entry(row, textvariable=self.dir_var, font=("Segoe UI", 10), bg="#0f1326", fg="#ffffff", insertbackground="#ffffff", relief="flat").pack(side="left", fill="x", expand=True, ipady=5, padx=(0, 8))
        tk.Button(row, text="Sfoglia...", command=self._browse, bg="#2c407a", fg="#ffffff", relief="flat", padx=12, pady=4).pack(side="right")

        for text, var in [
            ("Verifica e scarica Runtime Microsoft VC++ (se mancante)", self.vcredist_var),
            ("Crea collegamento sul Desktop", self.desktop_var),
            ("Crea collegamento nel Menu Start", self.startmenu_var),
            ("Avvia Manuel D'Amelia al termine", self.launch_var),
        ]:
            tk.Checkbutton(
                frame,
                text=text,
                variable=var,
                font=("Segoe UI", 10),
                fg="#dce7ff",
                bg="#1d2342",
                selectcolor="#0f1326",
                activebackground="#1d2342",
                activeforeground="#ffd54f",
            ).pack(anchor="w", pady=2)

        self.progress = ttk.Progressbar(self.root, orient="horizontal", length=572, mode="determinate", maximum=100)
        self.progress.pack(pady=(18, 6))

        tk.Label(self.root, textvariable=self.status_var, font=("Segoe UI", 9), fg="#69f0ae", bg="#14182e").pack(pady=(0, 12))

        btns = tk.Frame(self.root, bg="#14182e")
        btns.pack(pady=4)
        self.install_btn = tk.Button(
            btns,
            text="INSTALLA ORA",
            command=self._start_install,
            font=("Segoe UI", 11, "bold"),
            bg="#2e7d32",
            fg="#ffffff",
            relief="flat",
            padx=26,
            pady=8,
        )
        self.install_btn.pack(side="left", padx=8)
        tk.Button(
            btns,
            text="ANNULLA",
            command=self.root.destroy,
            font=("Segoe UI", 11, "bold"),
            bg="#44202a",
            fg="#ffffff",
            relief="flat",
            padx=20,
            pady=8,
        ).pack(side="left", padx=8)

    def _browse(self) -> None:
        chosen = filedialog.askdirectory(initialdir=self.dir_var.get())
        if chosen:
            self.dir_var.set(str(Path(chosen) / "Manuel D'Amelia"))

    def _start_install(self) -> None:
        self.install_btn.config(state="disabled")
        threading.Thread(target=self._worker, daemon=True).start()

    def _worker(self) -> None:
        try:
            exe_path = install_game(
                payload_zip=get_payload_zip(),
                target_dir=Path(self.dir_var.get()),
                create_desktop=self.desktop_var.get(),
                create_start_menu=self.startmenu_var.get(),
                install_vcredist=self.vcredist_var.get(),
                progress_fn=lambda v: self.root.after(0, lambda val=v: self.progress.configure(value=val)),
                log_fn=lambda m: self.root.after(0, lambda msg=m: self.status_var.set(msg)),
            )
            self.root.after(0, lambda: self._on_success(exe_path))
        except Exception as exc:
            self.root.after(0, lambda e=exc: self._on_error(e))

    def _on_success(self, exe_path: Path) -> None:
        messagebox.showinfo("Installazione Completata", f"Manuel D'Amelia installato con successo in:\n{exe_path.parent}")
        if self.launch_var.get():
            subprocess.Popen([str(exe_path)], cwd=str(exe_path.parent))
        self.root.destroy()

    def _on_error(self, exc: Exception) -> None:
        self.install_btn.config(state="normal")
        messagebox.showerror("Errore Installazione", f"Impossibile completare l'installazione:\n{exc}")

    def run(self) -> None:
        self.root.mainloop()


def main() -> None:
    parser = argparse.ArgumentParser(description="Manuel D'Amelia Setup")
    parser.add_argument("--silent", action="store_true", help="Installa automaticamente senza GUI")
    parser.add_argument("--dir", default=str(DEFAULT_INSTALL_DIR), help="Directory di destinazione")
    args = parser.parse_args()

    if args.silent:
        install_game(
            payload_zip=get_payload_zip(),
            target_dir=Path(args.dir),
            create_desktop=True,
            create_start_menu=True,
            install_vcredist=True,
            log_fn=print,
        )
        return

    InstallerGUI().run()


if __name__ == "__main__":
    main()
