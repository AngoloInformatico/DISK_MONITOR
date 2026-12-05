"""API routes for Automatic Test Scheduler."""
from __future__ import annotations

from typing import List

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ..database import db
from ..models import ScheduledJob, ScheduledJobCreate
from ..services.scheduler import compute_next_run

router = APIRouter(prefix="/api/scheduler", tags=["scheduler"])


class TogglePayload(BaseModel):
    enabled: bool


class NotifyTogglePayload(BaseModel):
    notify_telegram: bool


@router.get("/jobs", response_model=List[ScheduledJob])
async def list_jobs():
    return db.list_scheduled_jobs()


@router.post("/jobs", response_model=ScheduledJob)
async def create_job(payload: ScheduledJobCreate):
    next_run = payload.next_run_at or compute_next_run(
        payload.frequency,
        payload.hour,
        payload.minute,
        payload.day_of_week,
        payload.day_of_month,
    )
    return db.create_scheduled_job(payload, next_run_at=next_run)


@router.put("/jobs/{job_id}", response_model=ScheduledJob)
async def update_job(job_id: int, payload: ScheduledJobCreate):
    next_run = payload.next_run_at or compute_next_run(
        payload.frequency,
        payload.hour,
        payload.minute,
        payload.day_of_week,
        payload.day_of_month,
    )
    updated = db.update_scheduled_job(job_id, payload, next_run_at=next_run)
    if not updated:
        raise HTTPException(status_code=404, detail="Pianificazione non trovata")
    return updated


@router.patch("/jobs/{job_id}/toggle")
async def toggle_job(job_id: int, payload: TogglePayload):
    if not db.toggle_scheduled_job(job_id, payload.enabled):
        raise HTTPException(status_code=404, detail="Pianificazione non trovata")
    return {"ok": True, "enabled": payload.enabled}


@router.patch("/jobs/{job_id}/notify")
async def toggle_job_notify(job_id: int, payload: NotifyTogglePayload):
    if not db.toggle_scheduled_job_notify(job_id, payload.notify_telegram):
        raise HTTPException(status_code=404, detail="Pianificazione non trovata")
    return {"ok": True, "notify_telegram": payload.notify_telegram}


@router.delete("/jobs/{job_id}")
async def delete_job(job_id: int):
    if not db.delete_scheduled_job(job_id):
        raise HTTPException(status_code=404, detail="Pianificazione non trovata")
    return {"ok": True}
