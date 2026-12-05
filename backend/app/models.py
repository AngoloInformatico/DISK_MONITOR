"""Pydantic data models for Disk Monitor."""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class DriveType(str, Enum):
    HDD = "HDD"
    SSD_SATA = "SSD_SATA"
    NVME = "NVME"
    USB = "USB"
    RAID = "RAID"
    NETWORK = "NETWORK"


class HealthLevel(str, Enum):
    OTTIMO = "OTTIMO"
    ATTENZIONE = "ATTENZIONE"
    PERICOLO = "PERICOLO"
    CRITICO = "CRITICO"
    SCONOSCIUTO = "SCONOSCIUTO"


class PartitionInfo(BaseModel):
    name: str
    mountpoint: Optional[str] = None
    fstype: Optional[str] = None
    total_bytes: int = 0
    used_bytes: int = 0
    free_bytes: int = 0
    used_percent: float = 0.0


class SmartAttribute(BaseModel):
    id: int
    name: str
    value: int
    worst: int
    threshold: int
    raw_value: int
    raw_string: str
    status: str = "OK"  # OK | WARNING | CRITICAL
    description_it: Optional[str] = None


class AdvisorIssue(BaseModel):
    severity: str  # info | warning | danger | critical
    code: str
    title: str
    plain_explanation: str
    icon: str = "alert"


class AdvisorRecommendation(BaseModel):
    priority: int
    action: str
    details: str
    urgency: str = "medium"  # low | medium | high | immediate


class ReplacementSuggestion(BaseModel):
    needed: bool = False
    reason: str = ""
    form_factor: str = ""
    interface: str = ""
    min_capacity_gb: int = 0
    recommended_capacity_gb: int = 0
    suggested_type: str = ""
    estimated_notes: str = ""


class DriveAdvisor(BaseModel):
    level: HealthLevel
    score: int = Field(ge=0, le=100)
    summary_headline: str
    summary_text: str
    issues: List[AdvisorIssue] = Field(default_factory=list)
    recommendations: List[AdvisorRecommendation] = Field(default_factory=list)
    replacement: ReplacementSuggestion = Field(default_factory=ReplacementSuggestion)


class DriveInfo(BaseModel):
    id: str
    node_id: str = "local"
    node_name: str = "Locale (Questo PC/Server)"
    device_path: str
    vendor: str = "Sconosciuto"
    model: str = "Dispositivo Storage"
    serial: str = "N/A"
    firmware: str = "N/A"
    drive_type: DriveType = DriveType.HDD
    interface: str = "SATA 3.0"
    rpm: Optional[int] = None
    capacity_bytes: int = 0
    used_bytes: int = 0
    free_bytes: int = 0
    temperature_c: Optional[int] = None
    temp_min_c: Optional[int] = None
    temp_max_c: Optional[int] = None
    power_on_hours: int = 0
    power_on_human: str = "0 ore"
    power_cycle_count: int = 0
    health_percent: int = 100
    wear_percent: Optional[int] = None
    tbw_tb: Optional[float] = None
    tbr_tb: Optional[float] = None
    estimated_remaining_days: Optional[int] = None
    smart_available: bool = True
    smart_passed: bool = True
    reallocated_sectors: int = 0
    pending_sectors: int = 0
    offline_uncorrectable: int = 0
    udma_crc_errors: int = 0
    media_errors: int = 0
    partitions: List[PartitionInfo] = Field(default_factory=list)
    smart_attributes: List[SmartAttribute] = Field(default_factory=list)
    advisor: Optional[DriveAdvisor] = None
    last_scan_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")
    last_defrag_at: Optional[str] = None
    is_mock: bool = False


class HistoryPoint(BaseModel):
    timestamp: str
    temperature_c: Optional[int] = None
    health_percent: int = 100
    wear_percent: Optional[int] = None
    reallocated_sectors: int = 0
    pending_sectors: int = 0


class DashboardSummary(BaseModel):
    total_drives: int
    total_capacity_bytes: int
    total_used_bytes: int
    healthy_count: int
    warning_count: int
    danger_count: int
    critical_count: int
    global_health_score: int
    global_status: HealthLevel
    demo_mode: bool
    platform: str
    smartctl_available: bool
    nvme_cli_available: bool
    last_scan_at: str


class TestType(str, Enum):
    SHORT = "short"
    LONG = "long"
    CONVEYANCE = "conveyance"
    BADBLOCKS = "badblocks"
    BENCHMARK = "benchmark"
    DEFRAG = "defrag"


class TestStartRequest(BaseModel):
    drive_id: str
    test_type: TestType


class TestJobStatus(BaseModel):
    job_id: str
    drive_id: str
    device_path: str
    drive_model: str
    test_type: TestType
    status: str  # running | completed | failed | aborted
    progress_percent: int = 0
    eta_seconds: Optional[int] = None
    started_at: str
    finished_at: Optional[str] = None
    summary: Optional[str] = None
    metrics: Dict[str, Any] = Field(default_factory=dict)
    logs: List[str] = Field(default_factory=list)


class AlertSettings(BaseModel):
    enabled: bool = True
    hdd_temp_warn: int = 45
    hdd_temp_crit: int = 55
    ssd_temp_warn: int = 55
    ssd_temp_crit: int = 65
    nvme_temp_warn: int = 65
    nvme_temp_crit: int = 75
    alert_on_bad_sectors: bool = True
    alert_on_test_fail: bool = True
    smtp_enabled: bool = False
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_to: str = ""
    smtp_tls: bool = True
    telegram_enabled: bool = False
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    discord_enabled: bool = False
    discord_webhook_url: str = ""
    browser_push_enabled: bool = True


class DesktopSettings(BaseModel):
    autostart_windows: bool = False
    startup_mode: str = "maximized"  # maximized | minimized | systray
    minimize_to_tray_on_close: bool = True


class AppSettingsUpdate(BaseModel):
    demo_mode: Optional[bool] = None
    scan_interval_seconds: Optional[int] = None


class AlertLogEntry(BaseModel):
    id: int
    timestamp: str
    drive_id: str
    drive_model: str
    severity: str
    title: str
    message: str
    channels_sent: List[str] = Field(default_factory=list)
    acknowledged: bool = False


class ScheduledJobCreate(BaseModel):
    name: str
    drive_id: str = "ALL"  # "ALL" or specific drive_id
    test_type: TestType = TestType.SHORT
    frequency: str = "weekly"  # daily | weekly | monthly
    day_of_week: Optional[int] = 0  # 0=Mon..6=Sun
    day_of_month: Optional[int] = 1  # 1..28
    hour: int = 2
    minute: int = 0
    enabled: bool = True
    notify_telegram: bool = True
    next_run_at: Optional[str] = None


class ScheduledJob(ScheduledJobCreate):
    id: int
    last_run_at: Optional[str] = None


class RemoteNodeCreate(BaseModel):
    name: str
    hostname: str
    os_type: str = "Windows 11"
    description: str = ""


class RemoteNode(RemoteNodeCreate):
    id: str
    api_key: str
    status: str = "offline"  # online | offline
    last_seen_at: Optional[str] = None
    drive_count: int = 0


class SshNodeCreate(BaseModel):
    name: str = "ZimaOS"
    host: str
    port: int = 22
    username: str = "root"
    password: str = ""


class SshNode(BaseModel):
    id: str
    name: str
    host: str
    port: int = 22
    username: str
    status: str = "idle"  # online | error | idle
    last_error: Optional[str] = None
    last_scan_at: Optional[str] = None
    drive_count: int = 0


class NodeTelemetryPayload(BaseModel):
    node_id: str
    api_key: str
    hostname: Optional[str] = None
    os_type: Optional[str] = None
    drives: List[DriveInfo]
