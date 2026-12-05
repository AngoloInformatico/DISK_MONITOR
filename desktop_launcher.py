"""Single-Window + System Tray Desktop Launcher for DiskMonitor.exe.

Starts the embedded FastAPI + compiled React frontend on a free local port and:
- Hosts ICON/icon.ico in the Windows System Tray (pystray) with Open / Scan / Quit menu.
- Honors the user's configured startup_mode ('maximized', 'minimized', 'systray') from SQLite.
- When 'minimize_to_tray_on_close' is enabled, closing the WebApp window (X) keeps the server,
  scheduled tests, and Telegram notifications running silently in the System Tray!
- Clicking 'Chiudi App' inside the UI OR 'Esci (Arresta Server)' in the System Tray cleanly
  stops the embedded server and exits DiskMonitor.exe.
"""
from __future__ import annotations

import ctypes
import json
import logging
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

logger = logging.getLogger("disk_monitor.launcher")
_LOCAL_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _configure_logging() -> None:
    try:
        local_app = Path(os.getenv("LOCALAPPDATA", str(Path.home())))
        log_dir = local_app / "DiskMonitor" / "data"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = log_dir / "launcher.log"
        logging.basicConfig(
            filename=str(log_file),
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(message)s",
            encoding="utf-8",
            force=True,
        )
    except Exception:
        pass


def _resource_base() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent


def _load_app_version() -> str:
    vf = _resource_base() / "version.json"
    if vf.is_file():
        try:
            data = json.loads(vf.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("version"):
                return str(data["version"])
        except Exception:
            pass
    return "0.1.6"


def _setup_environment() -> tuple[Path, Path]:
    base = _resource_base()

    frontend_dist = base / "frontend_dist"
    if not frontend_dist.is_dir():
        frontend_dist = base / "frontend" / "dist"
    os.environ["DISK_MONITOR_FRONTEND_DIR"] = str(frontend_dist)

    if getattr(sys, "frozen", False):
        local_app = Path(os.getenv("LOCALAPPDATA", str(Path.home())))
        data_dir = local_app / "DiskMonitor" / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        os.environ["DISK_MONITOR_DATA_DIR"] = str(data_dir)
    else:
        backend_dir = base / "backend"
        if str(backend_dir) not in sys.path:
            sys.path.insert(0, str(backend_dir))

    icon_ico = base / "ICON" / "icon.ico"
    icon_png = base / "ICON" / "icon.png"
    return icon_ico, icon_png


def _find_free_port(preferred: int = 8055) -> int:
    for port in (preferred, preferred + 1, preferred + 2, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return int(s.getsockname()[1])
            except OSError:
                continue
    return 8055


def _find_chromium_browser() -> str | None:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        shutil.which("msedge"),
        shutil.which("chrome"),
    ]
    for c in candidates:
        if c and Path(c).is_file():
            return c
    return None


def _find_smartctl_exe() -> str | None:
    found = shutil.which("smartctl")
    if found:
        return found
    for candidate in (
        r"C:\Program Files\smartmontools\bin\smartctl.exe",
        r"C:\Program Files (x86)\smartmontools\bin\smartctl.exe",
        str(Path(os.getenv("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Links" / "smartctl.exe"),
    ):
        if candidate and Path(candidate).is_file():
            return candidate
    return None


def _ensure_smartmontools_first_run(api_base_url: str) -> None:
    """Install smartmontools silently via winget on first run if smartctl is missing."""
    if sys.platform != "win32":
        return
    try:
        local_app = Path(os.getenv("LOCALAPPDATA", str(Path.home())))
        data_dir = local_app / "DiskMonitor" / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        marker_file = data_dir / "smartmontools_setup.json"

        existing_bin = _find_smartctl_exe()
        if existing_bin:
            if not marker_file.is_file():
                marker_file.write_text(
                    json.dumps({"status": "already_present", "path": existing_bin}, indent=2),
                    encoding="utf-8",
                )
            return

        attempts = 0
        if marker_file.is_file():
            try:
                prev = json.loads(marker_file.read_text(encoding="utf-8"))
                if prev.get("status") in ("installed", "already_present"):
                    return
                attempts = int(prev.get("attempts") or 0)
                if attempts >= 2:
                    return
            except Exception:
                pass

        winget_bin = shutil.which("winget")
        if not winget_bin:
            logger.info("winget non trovato: salto installazione automatica di smartmontools.")
            marker_file.write_text(
                json.dumps({"status": "winget_missing", "attempts": attempts + 1}, indent=2),
                encoding="utf-8",
            )
            return

        logger.info("Primo utilizzo: installazione automatica silenziosa di smartmontools tramite winget...")
        creationflags = 0x08000000  # CREATE_NO_WINDOW
        proc = subprocess.run(
            [
                winget_bin,
                "install",
                "--id",
                "smartmontools.smartmontools",
                "-e",
                "--silent",
                "--accept-package-agreements",
                "--accept-source-agreements",
                "--disable-interactivity",
            ],
            capture_output=True,
            text=True,
            timeout=180,
            shell=False,
            creationflags=creationflags,
        )
        installed_bin = _find_smartctl_exe()
        if installed_bin:
            logger.info("smartmontools installato con successo: %s", installed_bin)
            marker_file.write_text(
                json.dumps({"status": "installed", "path": installed_bin, "attempts": attempts + 1}, indent=2),
                encoding="utf-8",
            )
            # Trigger a fresh scan so full S.M.A.R.T. attributes appear right away
            try:
                req = urllib.request.Request(f"{api_base_url}/api/drives/scan", method="POST")
                _LOCAL_OPENER.open(req, timeout=30)
            except Exception:
                pass
        else:
            logger.warning(
                "Installazione smartmontools non completata (rc=%s): %s",
                proc.returncode,
                (proc.stderr or proc.stdout or "").strip()[:300],
            )
            marker_file.write_text(
                json.dumps({"status": "failed", "returncode": proc.returncode, "attempts": attempts + 1}, indent=2),
                encoding="utf-8",
            )
    except Exception:
        logger.exception("Errore durante l'installazione automatica di smartmontools")


def _wait_for_server(url: str, timeout: float = 15.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with _LOCAL_OPENER.open(f"{url}/api/health", timeout=1.5) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.2)
    return False


def _find_app_hwnds(title_keywords: tuple[str, ...]) -> list[int]:
    if sys.platform != "win32":
        return []
    user32 = ctypes.windll.user32
    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    found: list[int] = []

    def _enum_cb(hwnd: int, _lparam: int) -> bool:
        if user32.IsWindowVisible(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                low = buf.value.lower()
                if any(k in low for k in title_keywords):
                    found.append(hwnd)
        return True

    user32.EnumWindows(WNDENUMPROC(_enum_cb), 0)
    return found


def _apply_icon(hwnd: int, icon_ico: Path) -> None:
    if sys.platform != "win32" or not icon_ico.is_file():
        return
    try:
        user32 = ctypes.windll.user32
        IMAGE_ICON = 1
        LR_LOADFROMFILE = 0x0010
        LR_DEFAULTSIZE = 0x0040
        WM_SETICON = 0x0080
        ICON_SMALL = 0
        ICON_BIG = 1

        hicon_big = user32.LoadImageW(0, str(icon_ico), IMAGE_ICON, 48, 48, LR_LOADFROMFILE)
        hicon_small = user32.LoadImageW(0, str(icon_ico), IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
        if not hicon_big:
            hicon_big = user32.LoadImageW(0, str(icon_ico), IMAGE_ICON, 0, 0, LR_LOADFROMFILE | LR_DEFAULTSIZE)
        if not hicon_small:
            hicon_small = hicon_big

        user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, hicon_big)
        user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, hicon_small)
    except Exception:
        pass


def main() -> None:
    _configure_logging()
    app_version = _load_app_version()
    logger.info("Avvio DiskMonitor v%s (frozen=%s)", app_version, getattr(sys, "frozen", False))
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("DiskMonitor.StorageDiagnostics.1")
        except Exception:
            pass

    icon_ico, icon_png = _setup_environment()
    port = _find_free_port(8055)
    url = f"http://127.0.0.1:{port}"

    import uvicorn
    from app.database import db
    from app.main import app as fastapi_app, register_shutdown_callback

    desktop_cfg = db.get_desktop_settings()

    config = uvicorn.Config(
        fastapi_app,
        host="127.0.0.1",
        port=port,
        log_level="warning",
        log_config=None,
    )
    server = uvicorn.Server(config)

    stop_event = threading.Event()
    tracked_hwnds: list[int] = []
    tray_holder: list[object] = []
    browser_exe = _find_chromium_browser()

    def open_frontend_window(mode: str = "maximized") -> int | None:
        """Open (or focus existing) Disk Monitor frontend window in the requested mode."""
        if sys.platform == "win32":
            user32 = ctypes.windll.user32
            SW_MAXIMIZE = 3
            SW_MINIMIZE = 6
            # If already open, restore & bring to front
            for h in list(tracked_hwnds):
                if user32.IsWindow(h):
                    user32.ShowWindow(h, SW_MINIMIZE if mode == "minimized" else SW_MAXIMIZE)
                    user32.SetForegroundWindow(h)
                    return h

        if not browser_exe:
            webbrowser.open(url)
            return None

        local_app = Path(os.getenv("LOCALAPPDATA", str(Path.home())))
        profile_dir = local_app / "DiskMonitor" / "app_profile"
        profile_dir.mkdir(parents=True, exist_ok=True)
        existing_hwnds = set(_find_app_hwnds(("disk monitor", "127.0.0.1")))

        cmd = [
            browser_exe,
            f"--app={url}",
            f"--user-data-dir={profile_dir}",
            "--new-window",
            "--no-first-run",
            "--no-default-browser-check",
        ]
        if mode == "maximized":
            cmd.append("--start-maximized")
        subprocess.Popen(cmd, shell=False)

        deadline = time.time() + 15.0
        target_hwnd: int | None = None
        while time.time() < deadline and not stop_event.is_set():
            current = _find_app_hwnds(("disk monitor", "127.0.0.1"))
            new_ones = [h for h in current if h not in existing_hwnds]
            if new_ones:
                target_hwnd = new_ones[0]
                break
            time.sleep(0.25)

        if target_hwnd is not None and sys.platform == "win32":
            tracked_hwnds.append(target_hwnd)
            user32 = ctypes.windll.user32
            sw_flag = 6 if mode == "minimized" else 3
            user32.ShowWindow(target_hwnd, sw_flag)
            _apply_icon(target_hwnd, icon_ico)
            time.sleep(1.0)
            if user32.IsWindow(target_hwnd):
                user32.ShowWindow(target_hwnd, sw_flag)
                _apply_icon(target_hwnd, icon_ico)
        return target_hwnd

    def request_shutdown() -> None:
        server.should_exit = True
        stop_event.set()
        if sys.platform == "win32":
            user32 = ctypes.windll.user32
            WM_CLOSE = 0x0010
            for hwnd in list(tracked_hwnds):
                try:
                    if user32.IsWindow(hwnd):
                        user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
                except Exception:
                    pass
        for t in tray_holder:
            try:
                t.stop()  # type: ignore[attr-defined]
            except Exception:
                pass

    register_shutdown_callback(request_shutdown)

    server_thread = threading.Thread(target=server.run, daemon=True)
    server_thread.start()

    if not _wait_for_server(url, timeout=30.0):
        logger.error("Timeout in attesa del server locale su %s", url)
        sys.exit(1)
    logger.info("Server locale attivo su %s (startup_mode=%s)", url, desktop_cfg.startup_mode)

    # First-run background check: silently install smartmontools via winget if missing
    threading.Thread(target=_ensure_smartmontools_first_run, args=(url,), daemon=True).start()

    # Start System Tray icon in background thread
    def _run_tray() -> None:
        try:
            import pystray
            from PIL import Image

            img_path = icon_png if icon_png.is_file() else icon_ico
            tray_img = Image.open(img_path).resize((64, 64), Image.Resampling.LANCZOS)

            def on_open(_icon, _item) -> None:
                threading.Thread(target=open_frontend_window, args=("maximized",), daemon=True).start()

            def on_scan(_icon, _item) -> None:
                def _do_scan() -> None:
                    try:
                        req = urllib.request.Request(f"{url}/api/drives/scan", method="POST")
                        _LOCAL_OPENER.open(req, timeout=20)
                    except Exception:
                        pass

                threading.Thread(target=_do_scan, daemon=True).start()

            def on_quit(_icon, _item) -> None:
                request_shutdown()

            menu = pystray.Menu(
                pystray.MenuItem(f"Apri Disk Monitor v{app_version}", on_open, default=True),
                pystray.MenuItem("Avvia Scansione Dischi", on_scan),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Esci (Arresta Server)", on_quit),
            )
            icon = pystray.Icon("DiskMonitor", tray_img, f"Disk Monitor v{app_version} — Attivo in Background", menu)
            tray_holder.append(icon)
            logger.info("Avvio icona System Tray...")
            icon.run()
        except Exception:
            logger.exception("Errore nell'avvio della System Tray")

    tray_thread = threading.Thread(target=_run_tray, daemon=True)
    tray_thread.start()

    # Launch frontend according to user's startup_mode ('maximized' | 'minimized' | 'systray')
    if desktop_cfg.startup_mode != "systray":
        open_frontend_window(desktop_cfg.startup_mode)

    # Main lifecycle loop
    while not stop_event.is_set():
        if sys.platform == "win32" and tracked_hwnds:
            user32 = ctypes.windll.user32
            alive = [h for h in tracked_hwnds if user32.IsWindow(h)]
            tracked_hwnds[:] = alive
            if not alive:
                # Window was closed by user -> check live setting: keep in systray or exit?
                live_cfg = db.get_desktop_settings()
                if not live_cfg.minimize_to_tray_on_close:
                    request_shutdown()
                    break
        time.sleep(0.5)

    server.should_exit = True
    server_thread.join(timeout=3.0)
    os._exit(0)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        logger.exception("Errore fatale durante l'avvio di DiskMonitor")
        raise
