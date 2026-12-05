"""SQLite persistence layer for Disk Monitor."""
from __future__ import annotations

import json
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from .config import DB_PATH, DEFAULT_DEMO_MODE, SCAN_INTERVAL_SECONDS
from .models import (
    AlertLogEntry,
    AlertSettings,
    DesktopSettings,
    DriveInfo,
    HistoryPoint,
    RemoteNode,
    RemoteNodeCreate,
    ScheduledJob,
    ScheduledJobCreate,
    SshNode,
    SshNodeCreate,
    TestJobStatus,
    TestType,
)


class Database:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=15)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS app_config (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS drive_snapshots (
                    drive_id TEXT PRIMARY KEY,
                    node_id TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    temp_min_c INTEGER,
                    temp_max_c INTEGER,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS drive_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    drive_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    temperature_c INTEGER,
                    health_percent INTEGER NOT NULL,
                    wear_percent INTEGER,
                    reallocated_sectors INTEGER DEFAULT 0,
                    pending_sectors INTEGER DEFAULT 0
                );
                CREATE INDEX IF NOT EXISTS idx_history_drive_ts
                    ON drive_history (drive_id, timestamp);

                CREATE TABLE IF NOT EXISTS test_logs (
                    job_id TEXT PRIMARY KEY,
                    drive_id TEXT NOT NULL,
                    device_path TEXT NOT NULL,
                    drive_model TEXT NOT NULL,
                    test_type TEXT NOT NULL,
                    status TEXT NOT NULL,
                    progress_percent INTEGER NOT NULL,
                    started_at TEXT NOT NULL,
                    finished_at TEXT,
                    summary TEXT,
                    metrics_json TEXT DEFAULT '{}',
                    logs_json TEXT DEFAULT '[]'
                );

                CREATE TABLE IF NOT EXISTS alert_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    drive_id TEXT NOT NULL,
                    drive_model TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    title TEXT NOT NULL,
                    message TEXT NOT NULL,
                    channels_json TEXT DEFAULT '[]',
                    acknowledged INTEGER DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS scheduled_jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    drive_id TEXT NOT NULL,
                    test_type TEXT NOT NULL,
                    frequency TEXT NOT NULL,
                    day_of_week INTEGER,
                    day_of_month INTEGER,
                    hour INTEGER NOT NULL,
                    minute INTEGER NOT NULL,
                    enabled INTEGER DEFAULT 1,
                    notify_telegram INTEGER DEFAULT 1,
                    last_run_at TEXT,
                    next_run_at TEXT
                );

                CREATE TABLE IF NOT EXISTS remote_nodes (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    hostname TEXT NOT NULL,
                    os_type TEXT NOT NULL,
                    description TEXT DEFAULT '',
                    api_key TEXT NOT NULL,
                    status TEXT DEFAULT 'offline',
                    last_seen_at TEXT,
                    drive_count INTEGER DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS ssh_nodes (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    host TEXT NOT NULL,
                    port INTEGER DEFAULT 22,
                    username TEXT NOT NULL,
                    password TEXT DEFAULT '',
                    status TEXT DEFAULT 'idle',
                    last_error TEXT,
                    last_scan_at TEXT,
                    drive_count INTEGER DEFAULT 0
                );
                """
            )
            # Initialize default settings if missing
            if self._get_raw(conn, "demo_mode") is None:
                self._set_raw(conn, "demo_mode", "true" if DEFAULT_DEMO_MODE else "false")
            if self._get_raw(conn, "scan_interval_seconds") is None:
                self._set_raw(conn, "scan_interval_seconds", str(SCAN_INTERVAL_SECONDS))
            if self._get_raw(conn, "alert_settings") is None:
                self._set_raw(conn, "alert_settings", AlertSettings().model_dump_json())
            if self._get_raw(conn, "desktop_settings") is None:
                self._set_raw(conn, "desktop_settings", DesktopSettings().model_dump_json())

            # Safe schema migration for existing DBs missing notify_telegram column
            cols = [r["name"] for r in conn.execute("PRAGMA table_info(scheduled_jobs)").fetchall()]
            if "notify_telegram" not in cols:
                conn.execute("ALTER TABLE scheduled_jobs ADD COLUMN notify_telegram INTEGER DEFAULT 1")

            # Seed default scheduled jobs if table empty
            row = conn.execute("SELECT COUNT(*) AS cnt FROM scheduled_jobs").fetchone()
            if row and row["cnt"] == 0:
                now = datetime.utcnow()
                next_short = (now + timedelta(days=2)).replace(hour=2, minute=0, second=0, microsecond=0).isoformat() + "Z"
                next_long = (now + timedelta(days=12)).replace(hour=3, minute=30, second=0, microsecond=0).isoformat() + "Z"
                conn.execute(
                    """
                    INSERT INTO scheduled_jobs (name, drive_id, test_type, frequency, day_of_week, day_of_month, hour, minute, enabled, next_run_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    ("Test Rapido Settimanale (Tutti i Dischi)", "ALL", "short", "weekly", 6, None, 2, 0, 1, next_short),
                )
                conn.execute(
                    """
                    INSERT INTO scheduled_jobs (name, drive_id, test_type, frequency, day_of_week, day_of_month, hour, minute, enabled, next_run_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    ("Test Approfondito Mensile Notturno", "ALL", "long", "monthly", None, 1, 3, 30, 1, next_long),
                )

    @staticmethod
    def _get_raw(conn: sqlite3.Connection, key: str) -> Optional[str]:
        row = conn.execute("SELECT value FROM app_config WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else None

    @staticmethod
    def _set_raw(conn: sqlite3.Connection, key: str, value: str) -> None:
        conn.execute(
            "INSERT INTO app_config (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )

    # --- App Settings ---
    def get_demo_mode(self) -> bool:
        with self.connect() as conn:
            val = self._get_raw(conn, "demo_mode")
            return val == "true"

    def set_demo_mode(self, enabled: bool) -> None:
        with self.connect() as conn:
            self._set_raw(conn, "demo_mode", "true" if enabled else "false")

    def get_scan_interval(self) -> int:
        with self.connect() as conn:
            val = self._get_raw(conn, "scan_interval_seconds")
            return int(val) if val else SCAN_INTERVAL_SECONDS

    def set_scan_interval(self, seconds: int) -> None:
        with self.connect() as conn:
            self._set_raw(conn, "scan_interval_seconds", str(max(30, seconds)))

    def get_alert_settings(self) -> AlertSettings:
        with self.connect() as conn:
            raw = self._get_raw(conn, "alert_settings")
            if not raw:
                return AlertSettings()
            return AlertSettings.model_validate_json(raw)

    def save_alert_settings(self, settings: AlertSettings) -> AlertSettings:
        with self.connect() as conn:
            self._set_raw(conn, "alert_settings", settings.model_dump_json())
        return settings

    def get_desktop_settings(self) -> DesktopSettings:
        with self.connect() as conn:
            raw = self._get_raw(conn, "desktop_settings")
            if not raw:
                return DesktopSettings()
            return DesktopSettings.model_validate_json(raw)

    def save_desktop_settings(self, settings: DesktopSettings) -> DesktopSettings:
        with self.connect() as conn:
            self._set_raw(conn, "desktop_settings", settings.model_dump_json())
        return settings

    # --- Drives & History ---
    def upsert_drive_snapshot(self, drive: DriveInfo, record_history: bool = True) -> DriveInfo:
        now = datetime.utcnow().isoformat() + "Z"
        with self.connect() as conn:
            existing = conn.execute(
                "SELECT temp_min_c, temp_max_c FROM drive_snapshots WHERE drive_id = ?",
                (drive.id,),
            ).fetchone()
            t_min = drive.temp_min_c
            t_max = drive.temp_max_c
            if existing:
                if existing["temp_min_c"] is not None:
                    t_min = min(existing["temp_min_c"], t_min) if t_min is not None else existing["temp_min_c"]
                if existing["temp_max_c"] is not None:
                    t_max = max(existing["temp_max_c"], t_max) if t_max is not None else existing["temp_max_c"]
            if drive.temperature_c is not None:
                t_min = min(t_min, drive.temperature_c) if t_min is not None else drive.temperature_c
                t_max = max(t_max, drive.temperature_c) if t_max is not None else drive.temperature_c

            drive.temp_min_c = t_min
            drive.temp_max_c = t_max
            conn.execute(
                """
                INSERT INTO drive_snapshots (drive_id, node_id, payload_json, temp_min_c, temp_max_c, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(drive_id) DO UPDATE SET
                    node_id = excluded.node_id,
                    payload_json = excluded.payload_json,
                    temp_min_c = excluded.temp_min_c,
                    temp_max_c = excluded.temp_max_c,
                    updated_at = excluded.updated_at
                """,
                (drive.id, drive.node_id, drive.model_dump_json(), t_min, t_max, now),
            )
            if record_history:
                conn.execute(
                    """
                    INSERT INTO drive_history (drive_id, timestamp, temperature_c, health_percent, wear_percent, reallocated_sectors, pending_sectors)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        drive.id,
                        now,
                        drive.temperature_c,
                        drive.health_percent,
                        drive.wear_percent,
                        drive.reallocated_sectors,
                        drive.pending_sectors,
                    ),
                )
        return drive

    def get_cached_drives(self, node_id: Optional[str] = None) -> List[DriveInfo]:
        with self.connect() as conn:
            if node_id:
                rows = conn.execute(
                    "SELECT payload_json FROM drive_snapshots WHERE node_id = ?",
                    (node_id,),
                ).fetchall()
            else:
                rows = conn.execute("SELECT payload_json FROM drive_snapshots").fetchall()
            return [DriveInfo.model_validate_json(r["payload_json"]) for r in rows]

    def get_drive_history(self, drive_id: str, days: int = 7) -> List[HistoryPoint]:
        cutoff = (datetime.utcnow() - timedelta(days=days)).isoformat() + "Z"
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT timestamp, temperature_c, health_percent, wear_percent, reallocated_sectors, pending_sectors
                FROM drive_history
                WHERE drive_id = ? AND timestamp >= ?
                ORDER BY timestamp ASC
                """,
                (drive_id, cutoff),
            ).fetchall()
            return [
                HistoryPoint(
                    timestamp=r["timestamp"],
                    temperature_c=r["temperature_c"],
                    health_percent=r["health_percent"],
                    wear_percent=r["wear_percent"],
                    reallocated_sectors=r["reallocated_sectors"],
                    pending_sectors=r["pending_sectors"],
                )
                for r in rows
            ]

    def has_history(self, drive_id: str) -> bool:
        with self.connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM drive_history WHERE drive_id = ?", (drive_id,)).fetchone()
            return bool(row and row["cnt"] >= 5)

    def bulk_insert_history(self, drive_id: str, points: List[HistoryPoint]) -> None:
        with self.connect() as conn:
            conn.executemany(
                """
                INSERT INTO drive_history (drive_id, timestamp, temperature_c, health_percent, wear_percent, reallocated_sectors, pending_sectors)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        drive_id,
                        p.timestamp,
                        p.temperature_c,
                        p.health_percent,
                        p.wear_percent,
                        p.reallocated_sectors,
                        p.pending_sectors,
                    )
                    for p in points
                ],
            )

    # --- Tests ---
    def save_test_job(self, job: TestJobStatus) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO test_logs (job_id, drive_id, device_path, drive_model, test_type, status, progress_percent, started_at, finished_at, summary, metrics_json, logs_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(job_id) DO UPDATE SET
                    status = excluded.status,
                    progress_percent = excluded.progress_percent,
                    finished_at = excluded.finished_at,
                    summary = excluded.summary,
                    metrics_json = excluded.metrics_json,
                    logs_json = excluded.logs_json
                """,
                (
                    job.job_id,
                    job.drive_id,
                    job.device_path,
                    job.drive_model,
                    job.test_type.value,
                    job.status,
                    job.progress_percent,
                    job.started_at,
                    job.finished_at,
                    job.summary,
                    json.dumps(job.metrics),
                    json.dumps(job.logs),
                ),
            )

    def get_test_history(self, drive_id: Optional[str] = None, limit: int = 30) -> List[TestJobStatus]:
        with self.connect() as conn:
            if drive_id:
                rows = conn.execute(
                    "SELECT * FROM test_logs WHERE drive_id = ? ORDER BY started_at DESC LIMIT ?",
                    (drive_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM test_logs ORDER BY started_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            return [
                TestJobStatus(
                    job_id=r["job_id"],
                    drive_id=r["drive_id"],
                    device_path=r["device_path"],
                    drive_model=r["drive_model"],
                    test_type=TestType(r["test_type"]),
                    status=r["status"],
                    progress_percent=r["progress_percent"],
                    started_at=r["started_at"],
                    finished_at=r["finished_at"],
                    summary=r["summary"],
                    metrics=json.loads(r["metrics_json"] or "{}"),
                    logs=json.loads(r["logs_json"] or "[]"),
                )
                for r in rows
            ]

    def clear_test_history(self, drive_id: Optional[str] = None) -> int:
        with self.connect() as conn:
            if drive_id:
                cur = conn.execute("DELETE FROM test_logs WHERE drive_id = ?", (drive_id,))
            else:
                cur = conn.execute("DELETE FROM test_logs")
            return cur.rowcount

    def get_last_completed_defrags(self) -> Dict[str, str]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT drive_id, MAX(COALESCE(finished_at, started_at)) AS last_ts
                FROM test_logs
                WHERE test_type = 'defrag' AND status = 'completed'
                GROUP BY drive_id
                """
            ).fetchall()
            return {r["drive_id"]: r["last_ts"] for r in rows if r["last_ts"]}

    # --- Alerts ---
    def add_alert_log(
        self,
        drive_id: str,
        drive_model: str,
        severity: str,
        title: str,
        message: str,
        channels_sent: List[str],
    ) -> AlertLogEntry:
        now = datetime.utcnow().isoformat() + "Z"
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO alert_logs (timestamp, drive_id, drive_model, severity, title, message, channels_json, acknowledged)
                VALUES (?, ?, ?, ?, ?, ?, ?, 0)
                """,
                (now, drive_id, drive_model, severity, title, message, json.dumps(channels_sent)),
            )
            return AlertLogEntry(
                id=int(cur.lastrowid),
                timestamp=now,
                drive_id=drive_id,
                drive_model=drive_model,
                severity=severity,
                title=title,
                message=message,
                channels_sent=channels_sent,
                acknowledged=False,
            )

    def get_alert_logs(self, limit: int = 50) -> List[AlertLogEntry]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM alert_logs ORDER BY timestamp DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [
                AlertLogEntry(
                    id=r["id"],
                    timestamp=r["timestamp"],
                    drive_id=r["drive_id"],
                    drive_model=r["drive_model"],
                    severity=r["severity"],
                    title=r["title"],
                    message=r["message"],
                    channels_sent=json.loads(r["channels_json"] or "[]"),
                    acknowledged=bool(r["acknowledged"]),
                )
                for r in rows
            ]

    def acknowledge_alert(self, alert_id: int) -> bool:
        with self.connect() as conn:
            cur = conn.execute("UPDATE alert_logs SET acknowledged = 1 WHERE id = ?", (alert_id,))
            return cur.rowcount > 0

    def clear_alert_logs(self) -> int:
        with self.connect() as conn:
            cur = conn.execute("DELETE FROM alert_logs")
            return cur.rowcount

    # --- Scheduled Jobs ---
    def list_scheduled_jobs(self) -> List[ScheduledJob]:
        with self.connect() as conn:
            rows = conn.execute("SELECT * FROM scheduled_jobs ORDER BY id ASC").fetchall()
            return [
                ScheduledJob(
                    id=r["id"],
                    name=r["name"],
                    drive_id=r["drive_id"],
                    test_type=TestType(r["test_type"]),
                    frequency=r["frequency"],
                    day_of_week=r["day_of_week"],
                    day_of_month=r["day_of_month"],
                    hour=r["hour"],
                    minute=r["minute"],
                    enabled=bool(r["enabled"]),
                    notify_telegram=bool(r["notify_telegram"]) if "notify_telegram" in r.keys() else True,
                    last_run_at=r["last_run_at"],
                    next_run_at=r["next_run_at"],
                )
                for r in rows
            ]

    def create_scheduled_job(self, job: ScheduledJobCreate, next_run_at: str) -> ScheduledJob:
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO scheduled_jobs (name, drive_id, test_type, frequency, day_of_week, day_of_month, hour, minute, enabled, notify_telegram, next_run_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job.name,
                    job.drive_id,
                    job.test_type.value,
                    job.frequency,
                    job.day_of_week,
                    job.day_of_month,
                    job.hour,
                    job.minute,
                    1 if job.enabled else 0,
                    1 if job.notify_telegram else 0,
                    next_run_at,
                ),
            )
            data = job.model_dump()
            data["next_run_at"] = next_run_at
            return ScheduledJob(id=int(cur.lastrowid), **data)

    def update_scheduled_job(self, job_id: int, job: ScheduledJobCreate, next_run_at: str) -> Optional[ScheduledJob]:
        with self.connect() as conn:
            cur = conn.execute(
                """
                UPDATE scheduled_jobs
                SET name = ?, drive_id = ?, test_type = ?, frequency = ?,
                    day_of_week = ?, day_of_month = ?, hour = ?, minute = ?,
                    enabled = ?, notify_telegram = ?, next_run_at = ?
                WHERE id = ?
                """,
                (
                    job.name,
                    job.drive_id,
                    job.test_type.value,
                    job.frequency,
                    job.day_of_week,
                    job.day_of_month,
                    job.hour,
                    job.minute,
                    1 if job.enabled else 0,
                    1 if job.notify_telegram else 0,
                    next_run_at,
                    job_id,
                ),
            )
            if cur.rowcount == 0:
                return None
            r = conn.execute("SELECT last_run_at FROM scheduled_jobs WHERE id = ?", (job_id,)).fetchone()
            data = job.model_dump()
            data["next_run_at"] = next_run_at
            return ScheduledJob(id=job_id, last_run_at=r["last_run_at"] if r else None, **data)

    def toggle_scheduled_job(self, job_id: int, enabled: bool) -> bool:
        with self.connect() as conn:
            cur = conn.execute(
                "UPDATE scheduled_jobs SET enabled = ? WHERE id = ?",
                (1 if enabled else 0, job_id),
            )
            return cur.rowcount > 0

    def toggle_scheduled_job_notify(self, job_id: int, notify_telegram: bool) -> bool:
        with self.connect() as conn:
            cur = conn.execute(
                "UPDATE scheduled_jobs SET notify_telegram = ? WHERE id = ?",
                (1 if notify_telegram else 0, job_id),
            )
            return cur.rowcount > 0

    def delete_scheduled_job(self, job_id: int) -> bool:
        with self.connect() as conn:
            cur = conn.execute("DELETE FROM scheduled_jobs WHERE id = ?", (job_id,))
            return cur.rowcount > 0

    def mark_scheduled_job_run(self, job_id: int, last_run: str, next_run: str) -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE scheduled_jobs SET last_run_at = ?, next_run_at = ? WHERE id = ?",
                (last_run, next_run, job_id),
            )

    # --- Remote Nodes ---
    def list_remote_nodes(self) -> List[RemoteNode]:
        with self.connect() as conn:
            rows = conn.execute("SELECT * FROM remote_nodes ORDER BY name ASC").fetchall()
            return [
                RemoteNode(
                    id=r["id"],
                    name=r["name"],
                    hostname=r["hostname"],
                    os_type=r["os_type"],
                    description=r["description"],
                    api_key=r["api_key"],
                    status=r["status"],
                    last_seen_at=r["last_seen_at"],
                    drive_count=r["drive_count"],
                )
                for r in rows
            ]

    def create_remote_node(self, payload: RemoteNodeCreate) -> RemoteNode:
        node_id = f"node-{secrets.token_hex(4)}"
        api_key = f"dm_{secrets.token_urlsafe(24)}"
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO remote_nodes (id, name, hostname, os_type, description, api_key, status, drive_count)
                VALUES (?, ?, ?, ?, ?, ?, 'offline', 0)
                """,
                (node_id, payload.name, payload.hostname, payload.os_type, payload.description, api_key),
            )
        return RemoteNode(
            id=node_id,
            api_key=api_key,
            status="offline",
            drive_count=0,
            **payload.model_dump(),
        )

    def get_remote_node(self, node_id: str) -> Optional[RemoteNode]:
        with self.connect() as conn:
            r = conn.execute("SELECT * FROM remote_nodes WHERE id = ?", (node_id,)).fetchone()
            if not r:
                return None
            return RemoteNode(
                id=r["id"],
                name=r["name"],
                hostname=r["hostname"],
                os_type=r["os_type"],
                description=r["description"],
                api_key=r["api_key"],
                status=r["status"],
                last_seen_at=r["last_seen_at"],
                drive_count=r["drive_count"],
            )

    def update_remote_node_status(self, node_id: str, drive_count: int) -> None:
        now = datetime.utcnow().isoformat() + "Z"
        with self.connect() as conn:
            conn.execute(
                "UPDATE remote_nodes SET status = 'online', last_seen_at = ?, drive_count = ? WHERE id = ?",
                (now, drive_count, node_id),
            )

    def delete_remote_node(self, node_id: str) -> bool:
        with self.connect() as conn:
            conn.execute("DELETE FROM drive_snapshots WHERE node_id = ?", (node_id,))
            cur = conn.execute("DELETE FROM remote_nodes WHERE id = ?", (node_id,))
            return cur.rowcount > 0

    # --- SSH Nodes (ZimaOS / Remote Linux NAS) ---
    def list_ssh_nodes(self) -> List[SshNode]:
        with self.connect() as conn:
            rows = conn.execute("SELECT * FROM ssh_nodes ORDER BY name ASC").fetchall()
            return [
                SshNode(
                    id=r["id"],
                    name=r["name"],
                    host=r["host"],
                    port=r["port"],
                    username=r["username"],
                    status=r["status"],
                    last_error=r["last_error"],
                    last_scan_at=r["last_scan_at"],
                    drive_count=r["drive_count"],
                )
                for r in rows
            ]

    def create_ssh_node(self, payload: SshNodeCreate) -> SshNode:
        node_id = f"ssh-{secrets.token_hex(4)}"
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO ssh_nodes (id, name, host, port, username, password, status, drive_count)
                VALUES (?, ?, ?, ?, ?, ?, 'idle', 0)
                """,
                (node_id, payload.name, payload.host, payload.port, payload.username, payload.password),
            )
        return SshNode(
            id=node_id,
            name=payload.name,
            host=payload.host,
            port=payload.port,
            username=payload.username,
            status="idle",
            drive_count=0,
        )

    def get_ssh_node_credentials(self, node_id: str) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            r = conn.execute("SELECT * FROM ssh_nodes WHERE id = ?", (node_id,)).fetchone()
            return dict(r) if r else None

    def update_ssh_node_result(self, node_id: str, status: str, drive_count: int, last_error: Optional[str] = None) -> None:
        now = datetime.utcnow().isoformat() + "Z"
        with self.connect() as conn:
            conn.execute(
                "UPDATE ssh_nodes SET status = ?, drive_count = ?, last_error = ?, last_scan_at = ? WHERE id = ?",
                (status, drive_count, last_error, now, node_id),
            )

    def delete_ssh_node(self, node_id: str) -> bool:
        with self.connect() as conn:
            conn.execute("DELETE FROM drive_snapshots WHERE node_id = ?", (node_id,))
            cur = conn.execute("DELETE FROM ssh_nodes WHERE id = ?", (node_id,))
            return cur.rowcount > 0


db = Database()
