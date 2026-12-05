"""API routes for Drives, Scans, History, Exports (PDF/JSON/CSV), and Glossary."""
from __future__ import annotations

import platform
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse, Response

from ..database import db
from ..models import DashboardSummary, DriveInfo, HealthLevel, HistoryPoint
from ..services.alerts import evaluate_alerts_for_drives
from ..services.glossary import get_glossary
from ..services.hardware import check_tool_available
from ..services.reports import generate_drive_pdf, generate_drives_csv
from ..services.scheduler import perform_scan

router = APIRouter(prefix="/api", tags=["drives"])


def _get_drives_list(node_id: Optional[str] = None, force_scan: bool = False) -> List[DriveInfo]:
    if force_scan:
        drives = perform_scan(record_history=True)
    else:
        drives = db.get_cached_drives()
        if not drives:
            drives = perform_scan(record_history=True)
    defrag_map = db.get_last_completed_defrags()
    for d in drives:
        d.last_defrag_at = defrag_map.get(d.id)
    if node_id and node_id != "ALL":
        drives = [d for d in drives if d.node_id == node_id]
    return drives


@router.get("/dashboard", response_model=DashboardSummary)
async def get_dashboard_summary(node_id: Optional[str] = Query(default=None)):
    drives = _get_drives_list(node_id=node_id)
    total_cap = sum(d.capacity_bytes for d in drives)
    total_used = sum(d.used_bytes for d in drives)

    healthy = warning = danger = critical = 0
    scored_drives = []
    for d in drives:
        lvl = d.advisor.level if d.advisor else HealthLevel.OTTIMO
        if lvl == HealthLevel.SCONOSCIUTO:
            continue
        scored_drives.append(d)
        if lvl == HealthLevel.OTTIMO:
            healthy += 1
        elif lvl == HealthLevel.ATTENZIONE:
            warning += 1
        elif lvl == HealthLevel.PERICOLO:
            danger += 1
        else:
            critical += 1

    avg_score = int(round(sum(d.health_percent for d in scored_drives) / len(scored_drives))) if scored_drives else 0
    if critical > 0:
        g_status = HealthLevel.CRITICO
    elif danger > 0:
        g_status = HealthLevel.PERICOLO
    elif warning > 0:
        g_status = HealthLevel.ATTENZIONE
    elif healthy > 0:
        g_status = HealthLevel.OTTIMO
    else:
        g_status = HealthLevel.SCONOSCIUTO

    return DashboardSummary(
        total_drives=len(drives),
        total_capacity_bytes=total_cap,
        total_used_bytes=total_used,
        healthy_count=healthy,
        warning_count=warning,
        danger_count=danger,
        critical_count=critical,
        global_health_score=avg_score,
        global_status=g_status,
        demo_mode=db.get_demo_mode(),
        platform=f"{platform.system()} {platform.release()}",
        smartctl_available=check_tool_available("smartctl"),
        nvme_cli_available=check_tool_available("nvme"),
        last_scan_at=drives[0].last_scan_at if drives else datetime.utcnow().isoformat() + "Z",
    )


@router.get("/drives", response_model=List[DriveInfo])
async def list_drives(node_id: Optional[str] = Query(default=None)):
    return _get_drives_list(node_id=node_id)


@router.post("/drives/scan", response_model=List[DriveInfo])
async def trigger_scan(node_id: Optional[str] = Query(default=None)):
    drives = perform_scan(record_history=True)
    await evaluate_alerts_for_drives(drives)
    if node_id and node_id != "ALL":
        drives = [d for d in drives if d.node_id == node_id]
    return drives


@router.get("/drives/{drive_id}", response_model=DriveInfo)
async def get_drive_detail(drive_id: str):
    drives = _get_drives_list()
    for d in drives:
        if d.id == drive_id:
            return d
    raise HTTPException(status_code=404, detail="Disco non trovato")


@router.get("/drives/{drive_id}/history", response_model=List[HistoryPoint])
async def get_drive_history(drive_id: str, days: int = Query(default=7, ge=1, le=90)):
    return db.get_drive_history(drive_id, days=days)


@router.get("/drives/{drive_id}/export/pdf")
async def export_drive_pdf(drive_id: str):
    drive = await get_drive_detail(drive_id)
    pdf_bytes = generate_drive_pdf(drive)
    filename = f"disk_monitor_report_{drive.id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/drives/{drive_id}/export/json")
async def export_drive_json(drive_id: str):
    drive = await get_drive_detail(drive_id)
    filename = f"disk_monitor_{drive.id}.json"
    return JSONResponse(
        content=drive.model_dump(),
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/export/csv")
async def export_all_csv(node_id: Optional[str] = Query(default=None)):
    drives = _get_drives_list(node_id=node_id)
    csv_text = generate_drives_csv(drives)
    return Response(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="disk_monitor_inventory.csv"'},
    )


@router.get("/glossary")
async def list_glossary():
    return get_glossary()
