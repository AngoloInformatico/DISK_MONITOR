"""Application configuration for Disk Monitor."""
from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("DISK_MONITOR_DATA_DIR", str(BASE_DIR / "data")))
DATA_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = Path(os.getenv("DISK_MONITOR_DB_PATH", str(DATA_DIR / "disk_monitor.db")))

# Default to DEMO_MODE=true unless explicitly disabled, so the app works immediately
# even without root/admin privileges or failing drives. Can be toggled at runtime in UI.
DEFAULT_DEMO_MODE = os.getenv("DEMO_MODE", "true").strip().lower() in ("1", "true", "yes", "on")

SCAN_INTERVAL_SECONDS = int(os.getenv("SCAN_INTERVAL_SECONDS", "300"))
CORS_ORIGINS = [
    o.strip()
    for o in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://localhost:8080").split(",")
    if o.strip()
]

DEFAULT_THRESHOLDS = {
    "hdd_temp_warn": 45,
    "hdd_temp_crit": 55,
    "ssd_temp_warn": 55,
    "ssd_temp_crit": 65,
    "nvme_temp_warn": 65,
    "nvme_temp_crit": 75,
    "health_warn": 89,
    "health_danger": 59,
    "health_crit": 29,
}
