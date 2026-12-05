"""API routes for Application Settings (Demo vs Live), Alert Channels, and Alert Logs."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import List

from fastapi import APIRouter, HTTPException

from ..database import db
from ..models import AlertLogEntry, AlertSettings, AppSettingsUpdate, DesktopSettings
from ..services.alerts import send_notifications
from ..services.scheduler import perform_scan

router = APIRouter(prefix="/api/settings", tags=["settings"])


def _apply_windows_autostart(enabled: bool) -> tuple[bool, str]:
    """Enable or disable Windows 11 startup using Task Scheduler (/RL HIGHEST for UAC apps)."""
    if sys.platform != "win32":
        return False, "Avvio automatico Windows disponibile solo su sistemi Windows."

    task_name = "DiskMonitorAutoStart"
    creationflags = 0x08000000  # CREATE_NO_WINDOW

    if not enabled:
        subprocess.run(
            ["schtasks", "/Delete", "/TN", task_name, "/F"],
            capture_output=True,
            text=True,
            creationflags=creationflags,
        )
        try:
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0,
                winreg.KEY_SET_VALUE,
            ) as key:
                try:
                    winreg.DeleteValue(key, "DiskMonitor")
                except FileNotFoundError:
                    pass
        except Exception:
            pass
        return True, "Avvio automatico con Windows 11 disattivato."

    # Determine executable target (frozen DiskMonitor.exe or dist/DiskMonitor.exe)
    if getattr(sys, "frozen", False):
        exe_path = Path(sys.executable)
    else:
        candidate = Path(__file__).resolve().parent.parent.parent.parent / "dist" / "DiskMonitor.exe"
        exe_path = candidate if candidate.is_file() else Path(sys.executable)

    # Prefer Task Scheduler with /RL HIGHEST so Windows 11 starts elevated DiskMonitor.exe silently at logon
    proc = subprocess.run(
        [
            "schtasks",
            "/Create",
            "/SC",
            "ONLOGON",
            "/RL",
            "HIGHEST",
            "/TN",
            task_name,
            "/TR",
            f'"{exe_path}"',
            "/F",
        ],
        capture_output=True,
        text=True,
        creationflags=creationflags,
    )
    if proc.returncode == 0:
        return True, f"Avvio automatico con Windows 11 attivato (Task Scheduler: {exe_path.name})."

    # Fallback to HKCU Run registry key if not elevated
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_SET_VALUE,
        ) as key:
            winreg.SetValueEx(key, "DiskMonitor", 0, winreg.REG_SZ, f'"{exe_path}"')
        return True, "Avvio automatico registrato nel profilo utente Windows."
    except Exception as exc:
        return False, f"Impossibile configurare l'avvio automatico: {exc}"


@router.get("/desktop")
async def get_desktop_settings():
    return {
        "desktop": db.get_desktop_settings().model_dump(),
        "scan_interval_seconds": db.get_scan_interval(),
        "is_windows": sys.platform == "win32",
    }


@router.put("/desktop")
async def save_desktop_settings(payload: DesktopSettings):
    if payload.startup_mode not in ("maximized", "minimized", "systray"):
        raise HTTPException(status_code=400, detail="Modalità di avvio non valida")
    ok, msg = _apply_windows_autostart(payload.autostart_windows)
    saved = db.save_desktop_settings(payload)
    return {"ok": ok, "message": msg, "desktop": saved.model_dump()}


@router.get("")
async def get_app_settings():
    return {
        "demo_mode": db.get_demo_mode(),
        "scan_interval_seconds": db.get_scan_interval(),
        "alerts": db.get_alert_settings().model_dump(),
    }


@router.patch("")
async def update_app_settings(payload: AppSettingsUpdate):
    if payload.demo_mode is not None:
        db.set_demo_mode(payload.demo_mode)
        # Clear local cached snapshots so mode switch reflects immediately
        with db.connect() as conn:
            conn.execute("DELETE FROM drive_snapshots WHERE node_id = 'local'")
        perform_scan(record_history=False)
    if payload.scan_interval_seconds is not None:
        db.set_scan_interval(payload.scan_interval_seconds)
    return {
        "demo_mode": db.get_demo_mode(),
        "scan_interval_seconds": db.get_scan_interval(),
    }


@router.get("/alerts", response_model=AlertSettings)
async def get_alert_settings():
    return db.get_alert_settings()


@router.put("/alerts", response_model=AlertSettings)
async def save_alert_settings(settings: AlertSettings):
    return db.save_alert_settings(settings)


@router.post("/alerts/test")
async def send_test_alert():
    settings = db.get_alert_settings()
    drives = db.get_cached_drives()
    crit = sum(1 for d in drives if d.advisor and d.advisor.level.value == "CRITICO")
    warn = sum(1 for d in drives if d.advisor and d.advisor.level.value in ("ATTENZIONE", "PERICOLO"))
    channels = await send_notifications(
        settings,
        title="Test Notifica Disk Monitor",
        message=(
            f"Connessione attiva e funzionante!\n"
            f"Dischi monitorati: {len(drives)} | Critici: {crit} | In attenzione/pericolo: {warn}"
        ),
        severity="warning",
    )
    entry = db.add_alert_log(
        drive_id="system",
        drive_model="Sistema Disk Monitor",
        severity="info",
        title="Test Notifica Inviato",
        message=f"Canali attivi raggiunti: {', '.join(channels) if channels else 'Solo log locale'}",
        channels_sent=channels,
    )
    return {"ok": True, "channels_sent": channels, "entry": entry.model_dump()}


@router.post("/alerts/report")
async def send_full_drives_report():
    """Send a complete real-time status report of all monitored HDD/SSD/NVMe drives to configured channels."""
    settings = db.get_alert_settings()
    drives = db.get_cached_drives()
    if not drives:
        drives = perform_scan(record_history=False)

    emoji_map = {
        "OTTIMO": "🟢",
        "ATTENZIONE": "🟡",
        "PERICOLO": "🟠",
        "CRITICO": "🔴",
        "SCONOSCIUTO": "⚪",
    }

    lines = [f"Riepilogo completo di {len(drives)} dispositivi rilevati:\n"]
    worst_sev = "info"
    for d in drives:
        lvl = d.advisor.level.value if d.advisor else "SCONOSCIUTO"
        if lvl == "CRITICO":
            worst_sev = "critical"
        elif lvl == "PERICOLO" and worst_sev != "critical":
            worst_sev = "danger"
        elif lvl == "ATTENZIONE" and worst_sev == "info":
            worst_sev = "warning"

        em = emoji_map.get(lvl, "⚪")
        health_txt = f"{d.health_percent}%" if d.smart_available else "S.M.A.R.T. N/D"
        temp_txt = f"{d.temperature_c}°C" if d.temperature_c is not None else "N/D"
        cap_gb = round(d.capacity_bytes / (1024**3), 1) if d.capacity_bytes else 0
        used_gb = round(d.used_bytes / (1024**3), 1) if d.used_bytes else 0
        # Avoid Markdown special chars breaking Telegram formatting
        clean_model = f"{d.vendor} {d.model}".replace("*", "").replace("_", " ").replace("`", "")
        clean_node = d.node_name.replace("*", "").replace("_", " ")
        line = f"{em} {clean_model} ({d.device_path})\n   Nodo: {clean_node} | Salute: {health_txt} ({lvl}) | Temp: {temp_txt} | Spazio: {used_gb}/{cap_gb} GB"
        if d.advisor and d.advisor.issues and d.advisor.issues[0].code != "ALL_CLEAR":
            issue_txt = d.advisor.issues[0].title.replace("*", "").replace("_", " ")
            line += f"\n   Avviso: {issue_txt}"
        lines.append(line)

    body = "\n\n".join(lines)
    # Telegram message limit is 4096 chars
    if len(body) > 3800:
        body = body[:3780] + "\n\n...(report troncato)"

    channels = await send_notifications(
        settings,
        title="Report Stato Dischi HDD / SSD / NVMe",
        message=body,
        severity=worst_sev,
    )
    entry = db.add_alert_log(
        drive_id="system",
        drive_model="Report Completo Dischi",
        severity=worst_sev,
        title="Report Dischi Inviato",
        message=f"Inviato stato di {len(drives)} dischi su: {', '.join(channels) if channels else 'Solo log locale'}",
        channels_sent=channels,
    )
    return {"ok": True, "channels_sent": channels, "drives_count": len(drives), "entry": entry.model_dump()}


@router.get("/alerts/logs", response_model=List[AlertLogEntry])
async def get_alert_logs():
    return db.get_alert_logs(limit=50)


@router.post("/alerts/logs/{alert_id}/ack")
async def acknowledge_alert(alert_id: int):
    if not db.acknowledge_alert(alert_id):
        raise HTTPException(status_code=404, detail="Avviso non trovato")
    return {"ok": True}


@router.delete("/alerts/logs")
async def clear_alert_logs():
    deleted = db.clear_alert_logs()
    return {"ok": True, "deleted": deleted}
