"""Background Scanner & Automatic Test Scheduler."""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from typing import List, Optional

from ..database import db
from ..models import DriveInfo, ScheduledJob
from .alerts import evaluate_alerts_for_drives, send_notifications
from .hardware import scan_real_hardware
from .mock_data import generate_mock_drives, generate_mock_history
from .test_runner import test_runner


def compute_next_run(frequency: str, hour: int, minute: int, day_of_week: Optional[int], day_of_month: Optional[int]) -> str:
    now = datetime.utcnow()
    candidate = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if frequency == "daily":
        if candidate <= now:
            candidate += timedelta(days=1)
    elif frequency == "weekly":
        target_dow = day_of_week if day_of_week is not None else 6
        days_ahead = (target_dow - now.weekday()) % 7
        candidate = candidate + timedelta(days=days_ahead)
        if candidate <= now:
            candidate += timedelta(days=7)
    else:  # monthly
        dom = max(1, min(28, day_of_month or 1))
        candidate = candidate.replace(day=dom)
        if candidate <= now:
            if now.month == 12:
                candidate = candidate.replace(year=now.year + 1, month=1)
            else:
                candidate = candidate.replace(month=now.month + 1)
    return candidate.isoformat() + "Z"


def perform_scan(record_history: bool = True) -> List[DriveInfo]:
    """Scan local drives (Demo or Real hardware), persist snapshots, and merge remote node drives."""
    settings = db.get_alert_settings()
    demo_mode = db.get_demo_mode()

    if demo_mode:
        local_drives = generate_mock_drives(settings)
        for d in local_drives:
            if not db.has_history(d.id):
                db.bulk_insert_history(d.id, generate_mock_history(d, days=30))
            db.upsert_drive_snapshot(d, record_history=record_history)
    else:
        local_drives = scan_real_hardware(settings)
        current_local_ids = {d.id for d in local_drives}
        with db.connect() as conn:
            existing_rows = conn.execute(
                "SELECT drive_id FROM drive_snapshots WHERE node_id = 'local'"
            ).fetchall()
            for r in existing_rows:
                if r["drive_id"] not in current_local_ids:
                    conn.execute("DELETE FROM drive_snapshots WHERE drive_id = ?", (r["drive_id"],))
        for d in local_drives:
            db.upsert_drive_snapshot(d, record_history=record_history)

    # Refresh saved SSH nodes (e.g., ZimaOS) automatically on scan
    for ssh_node in db.list_ssh_nodes():
        creds = db.get_ssh_node_credentials(ssh_node.id)
        if not creds:
            continue
        try:
            from .ssh_scanner import scan_ssh_node

            ssh_drives = scan_ssh_node(
                node_id=creds["id"],
                node_name=creds["name"],
                host=creds["host"],
                port=int(creds["port"]),
                username=creds["username"],
                password=creds["password"] or "",
                settings=settings,
            )
            with db.connect() as conn:
                conn.execute("DELETE FROM drive_snapshots WHERE node_id = ?", (ssh_node.id,))
            for sd in ssh_drives:
                db.upsert_drive_snapshot(sd, record_history=record_history)
            db.update_ssh_node_result(ssh_node.id, "online", len(ssh_drives), None)
        except Exception as exc:
            db.update_ssh_node_result(ssh_node.id, "error", 0, str(exc))

    # Merge any remote/SSH node drives currently cached in SQLite
    remote_drives = [d for d in db.get_cached_drives() if d.node_id != "local"]
    return local_drives + remote_drives


class BackgroundScheduler:
    def __init__(self) -> None:
        self._task: Optional[asyncio.Task] = None
        self._running = False

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._loop())

    async def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    async def _loop(self) -> None:
        last_scan_ts = 0.0
        while self._running:
            try:
                now_ts = asyncio.get_event_loop().time()
                interval = db.get_scan_interval()
                if now_ts - last_scan_ts >= interval:
                    drives = await asyncio.to_thread(perform_scan, True)
                    await evaluate_alerts_for_drives(drives)
                    last_scan_ts = now_ts

                # Check scheduled test jobs
                await self._check_scheduled_jobs()
            except asyncio.CancelledError:
                break
            except Exception:
                pass
            await asyncio.sleep(30)

    async def _check_scheduled_jobs(self) -> None:
        now = datetime.utcnow()
        jobs: List[ScheduledJob] = db.list_scheduled_jobs()
        for job in jobs:
            if not job.enabled or not job.next_run_at:
                continue
            try:
                due = datetime.fromisoformat(job.next_run_at.replace("Z", ""))
            except ValueError:
                continue
            if now >= due:
                drives = await asyncio.to_thread(perform_scan, False)
                targets = drives if job.drive_id == "ALL" else [d for d in drives if d.id == job.drive_id]
                for d in targets:
                    started = await test_runner.start_test(d, job.test_type)
                    if job.notify_telegram:
                        asyncio.create_task(self._watch_and_notify_test(job.name, started.job_id))
                next_run = compute_next_run(job.frequency, job.hour, job.minute, job.day_of_week, job.day_of_month)
                db.mark_scheduled_job_run(job.id, now.isoformat() + "Z", next_run)

    async def _watch_and_notify_test(self, schedule_name: str, test_job_id: str) -> None:
        """Wait for a scheduled test to finish and send its result automatically to Telegram."""
        for _ in range(720):  # up to 2 hours polling every 10s
            await asyncio.sleep(10)
            st = test_runner.get_job(test_job_id)
            if not st:
                return
            if st.status != "running":
                settings = db.get_alert_settings()
                sev = "info" if st.status == "completed" else "critical"
                clean_model = st.drive_model.replace("*", "").replace("_", " ")
                msg = (
                    f"Pianificazione: {schedule_name}\n"
                    f"Disco: {clean_model} ({st.device_path})\n"
                    f"Tipo Test: {st.test_type.value.upper()}\n"
                    f"Esito: {st.status.upper()}\n"
                    f"Dettagli: {st.summary or 'Completato'}"
                )
                channels = await send_notifications(
                    settings,
                    title=f"Esito Test Pianificato — {clean_model}",
                    message=msg,
                    severity=sev,
                )
                db.add_alert_log(
                    drive_id=st.drive_id,
                    drive_model=st.drive_model,
                    severity=sev,
                    title=f"Test Pianificato ({st.test_type.value}) — {st.status}",
                    message=st.summary or "Test terminato",
                    channels_sent=channels,
                )
                return


scheduler = BackgroundScheduler()
