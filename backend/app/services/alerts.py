"""Proactive Alerting & Notification Service (SMTP, Telegram, Discord)."""
from __future__ import annotations

import smtplib
from email.message import EmailMessage
from typing import List, Tuple

import httpx

from ..database import db
from ..models import AlertSettings, DriveInfo
from .advisor import get_temp_limits


async def send_notifications(
    settings: AlertSettings,
    title: str,
    message: str,
    severity: str = "warning",
) -> List[str]:
    """Dispatch an alert to all configured channels and return list of channels sent."""
    sent: List[str] = []

    if settings.browser_push_enabled:
        sent.append("browser")

    # Telegram Bot API
    if settings.telegram_enabled and settings.telegram_bot_token and settings.telegram_chat_id:
        emoji = "🔴" if severity == "critical" else ("🟠" if severity == "danger" else "🟡")
        text = f"{emoji} *Disk Monitor — {title}*\n\n{message}"
        url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.post(
                    url,
                    json={"chat_id": settings.telegram_chat_id, "text": text, "parse_mode": "Markdown"},
                )
                if resp.status_code == 200:
                    sent.append("telegram")
        except Exception:
            pass

    # Discord Webhook
    if settings.discord_enabled and settings.discord_webhook_url:
        color = 0xEF4444 if severity == "critical" else (0xF97316 if severity == "danger" else 0xEAB308)
        payload = {
            "embeds": [
                {
                    "title": f"Disk Monitor — {title}",
                    "description": message,
                    "color": color,
                }
            ]
        }
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.post(settings.discord_webhook_url, json=payload)
                if resp.status_code in (200, 204):
                    sent.append("discord")
        except Exception:
            pass

    # Email SMTP
    if settings.smtp_enabled and settings.smtp_host and settings.smtp_to:
        try:
            msg = EmailMessage()
            msg["Subject"] = f"[Disk Monitor - {severity.upper()}] {title}"
            msg["From"] = settings.smtp_user or "disk-monitor@localhost"
            msg["To"] = settings.smtp_to
            msg.set_content(message)
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as server:
                if settings.smtp_tls:
                    server.starttls()
                if settings.smtp_user and settings.smtp_password:
                    server.login(settings.smtp_user, settings.smtp_password)
                server.send_message(msg)
            sent.append("email")
        except Exception:
            pass

    return sent


async def evaluate_alerts_for_drives(drives: List[DriveInfo]) -> List[Tuple[str, str]]:
    """Inspect scanned drives against alert thresholds and emit alerts if triggered."""
    settings = db.get_alert_settings()
    if not settings.enabled:
        return []

    recent = db.get_alert_logs(limit=25)
    recent_keys = {(a.drive_id, a.title) for a in recent if not a.acknowledged}
    triggered: List[Tuple[str, str]] = []

    for d in drives:
        warn_c, crit_c = get_temp_limits(d.drive_type, settings)
        alerts_to_fire: List[Tuple[str, str, str]] = []

        if not d.smart_passed:
            alerts_to_fire.append(
                (
                    "critical",
                    f"S.M.A.R.T. Fallito su {d.model}",
                    f"Il disco {d.model} ({d.device_path}) ha fallito lo stato S.M.A.R.T. Eseguire backup immediato e sostituire l'unità.",
                )
            )
        if d.temperature_c is not None and d.temperature_c >= crit_c:
            alerts_to_fire.append(
                (
                    "critical",
                    f"Temperatura critica ({d.temperature_c}°C) su {d.model}",
                    f"Il disco {d.model} ({d.device_path}) ha raggiunto {d.temperature_c}°C (soglia critica {crit_c}°C).",
                )
            )
        elif d.temperature_c is not None and d.temperature_c >= warn_c:
            alerts_to_fire.append(
                (
                    "warning",
                    f"Temperatura elevata ({d.temperature_c}°C) su {d.model}",
                    f"Il disco {d.model} ({d.device_path}) è a {d.temperature_c}°C (soglia avviso {warn_c}°C).",
                )
            )
        if settings.alert_on_bad_sectors and (d.pending_sectors > 0 or d.offline_uncorrectable > 0):
            alerts_to_fire.append(
                (
                    "danger" if d.offline_uncorrectable == 0 else "critical",
                    f"Settori danneggiati rilevati su {d.model}",
                    f"Rilevati {d.pending_sectors} settori pendenti e {d.offline_uncorrectable} non correggibili su {d.device_path}.",
                )
            )

        for sev, title, body in alerts_to_fire:
            if (d.id, title) in recent_keys:
                continue
            channels = await send_notifications(settings, title, body, severity=sev)
            db.add_alert_log(d.id, d.model, sev, title, body, channels)
            recent_keys.add((d.id, title))
            triggered.append((d.id, title))

    return triggered
