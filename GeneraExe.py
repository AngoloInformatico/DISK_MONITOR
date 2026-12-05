"""GeneraExe.py — Compila DiskMonitor.exe nella cartella dist/ con icona ICON/icon.ico.

Esegue automaticamente:
1. Generazione/verifica di ICON/icon.ico e ICON/icon.png (+ copia nella cartella frontend/public).
2. Build di produzione del frontend React/Vite (frontend/dist).
3. Installazione automatica di PyInstaller nel virtualenv del backend se mancante.
4. Creazione dell'eseguibile standalone dist/DiskMonitor.exe con icona integrata.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CODEX_WORK_DIR = ROOT / "Codex_Work"
ICON_DIR = ROOT / "ICON"
ICON_ICO = ICON_DIR / "icon.ico"
ICON_PNG = ICON_DIR / "icon.png"
FRONTEND_DIR = ROOT / "frontend"
FRONTEND_DIST = FRONTEND_DIR / "dist"
BACKEND_DIR = ROOT / "backend"
DIST_DIR = ROOT / "dist"
BUILD_DIR = CODEX_WORK_DIR / "build"
VERSION_JSON = ROOT / "version.json"
LAUNCHER = ROOT / "desktop_launcher.py"


def get_python_executable() -> Path:
    venv_py = BACKEND_DIR / ".venv" / "Scripts" / "python.exe"
    if venv_py.is_file():
        return venv_py
    return Path(sys.executable)


def run_step(cmd: list[str], cwd: Path, label: str) -> None:
    print(f"\n==> {label}")
    print(f"    CMD: {' '.join(cmd)}")
    subprocess.run(cmd, cwd=str(cwd), check=True)


def ensure_icon(python_exe: Path) -> None:
    if not ICON_ICO.is_file() or not ICON_PNG.is_file():
        gen_script = CODEX_WORK_DIR / "generate_icon.py"
        if not gen_script.is_file():
            gen_script = ICON_DIR / "generate_icon.py"
        if gen_script.is_file():
            run_step([str(python_exe), str(gen_script)], ROOT, "Generazione ICON/icon.ico")
        else:
            raise FileNotFoundError(f"Icona mancante: {ICON_ICO}")

    pub_dir = FRONTEND_DIR / "public"
    pub_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ICON_ICO, pub_dir / "favicon.ico")
    shutil.copy2(ICON_PNG, pub_dir / "icon.png")
    print(f"[OK] Icone verificate e copiate in {pub_dir}")


def build_frontend() -> None:
    npm_cmd = shutil.which("npm.cmd") or shutil.which("npm")
    if not npm_cmd:
        raise RuntimeError("npm non trovato nel PATH. Installa Node.js per compilare il frontend.")
    if not (FRONTEND_DIR / "node_modules").is_dir():
        run_step([npm_cmd, "install"], FRONTEND_DIR, "Installazione dipendenze Frontend")
    run_step([npm_cmd, "run", "build"], FRONTEND_DIR, "Compilazione Frontend (Vite)")
    if not (FRONTEND_DIST / "index.html").is_file():
        raise RuntimeError(f"Build frontend non trovata in {FRONTEND_DIST}")


def ensure_pyinstaller(python_exe: Path) -> None:
    res = subprocess.run(
        [str(python_exe), "-m", "PyInstaller", "--version"],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        run_step(
            [str(python_exe), "-m", "pip", "install", "pyinstaller"],
            ROOT,
            "Installazione PyInstaller",
        )
    else:
        print(f"[OK] PyInstaller rilevato: {res.stdout.strip()}")


def stop_running_exe() -> None:
    """Close any running DiskMonitor.exe instance (even elevated) so PyInstaller can overwrite dist/DiskMonitor.exe."""
    import time
    import urllib.request

    local_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for port in (8055, 8056, 8057):
        try:
            req = urllib.request.Request(f"http://127.0.0.1:{port}/api/system/shutdown", method="POST")
            local_opener.open(req, timeout=1.5)
            time.sleep(1.5)
        except Exception:
            pass
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/F", "/IM", "DiskMonitor.exe"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        time.sleep(0.5)


def build_exe(python_exe: Path, version_file: Path) -> Path:
    stop_running_exe()
    CODEX_WORK_DIR.mkdir(parents=True, exist_ok=True)
    sep = ";" if os.name == "nt" else ":"
    cmd = [
        str(python_exe),
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--uac-admin",
        "--name",
        "DiskMonitor",
        "--icon",
        str(ICON_ICO),
        "--version-file",
        str(version_file),
        "--distpath",
        str(DIST_DIR),
        "--workpath",
        str(BUILD_DIR),
        "--specpath",
        str(CODEX_WORK_DIR),
        "--paths",
        str(BACKEND_DIR),
        "--add-data",
        f"{FRONTEND_DIST}{sep}frontend_dist",
        "--add-data",
        f"{ICON_ICO}{sep}ICON",
        "--add-data",
        f"{ICON_PNG}{sep}ICON",
        "--add-data",
        f"{VERSION_JSON}{sep}.",
        # Hidden imports for FastAPI / Uvicorn / Pydantic / Pillow
        "--hidden-import",
        "app.main",
        "--hidden-import",
        "uvicorn.logging",
        "--hidden-import",
        "uvicorn.loops",
        "--hidden-import",
        "uvicorn.loops.auto",
        "--hidden-import",
        "uvicorn.protocols",
        "--hidden-import",
        "uvicorn.protocols.http",
        "--hidden-import",
        "uvicorn.protocols.http.auto",
        "--hidden-import",
        "uvicorn.protocols.websockets",
        "--hidden-import",
        "uvicorn.protocols.websockets.auto",
        "--hidden-import",
        "uvicorn.lifespan",
        "--hidden-import",
        "uvicorn.lifespan.on",
        "--hidden-import",
        "PIL._tkinter_finder",
        "--hidden-import",
        "pystray",
        "--hidden-import",
        "pystray._win32",
        str(LAUNCHER),
    ]
    run_step(cmd, ROOT, "Compilazione DiskMonitor.exe con PyInstaller")
    exe_path = DIST_DIR / "DiskMonitor.exe"
    if not exe_path.is_file():
        raise RuntimeError(f"Compilazione terminata ma {exe_path} non trovato.")
    return exe_path


def main() -> None:
    import version_manager

    python_exe = get_python_executable()
    print(f"Python utilizzato: {python_exe}")

    app_version, bumped = version_manager.sync_version()
    status_lbl = "avanzata (sorgenti aggiornati)" if bumped else "invariata (sorgenti non modificati)"
    print(f"[VERSION] Disk Monitor v{app_version} — {status_lbl}")

    ensure_icon(python_exe)
    build_frontend()
    ensure_pyinstaller(python_exe)
    exe_path = build_exe(python_exe, version_manager.PYINSTALLER_VERSION_FILE)

    size_mb = exe_path.stat().st_size / (1024 * 1024)
    print("\n============================================================")
    print(f"  BUILD COMPLETATA CON SUCCESSO! (v{app_version})")
    print(f"  File generato: {exe_path}")
    print(f"  Dimensione:    {size_mb:.1f} MB")
    print("============================================================\n")


if __name__ == "__main__":
    main()
