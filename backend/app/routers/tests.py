"""API routes for Diagnostic Test Suite & Real-time SSE progress streaming."""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse

from ..database import db
from ..models import TestJobStatus, TestStartRequest
from ..services.test_runner import test_runner

router = APIRouter(prefix="/api/tests", tags=["tests"])


@router.post("/start", response_model=TestJobStatus)
async def start_drive_test(req: TestStartRequest):
    drives = db.get_cached_drives()
    target = next((d for d in drives if d.id == req.drive_id), None)
    if not target:
        raise HTTPException(status_code=404, detail="Disco non trovato")
    return await test_runner.start_test(target, req.test_type)


@router.post("/{job_id}/abort", response_model=TestJobStatus)
async def abort_drive_test(job_id: str):
    job = await test_runner.abort_test(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Test attivo non trovato")
    return job


@router.get("/active", response_model=List[TestJobStatus])
async def list_active_tests(drive_id: Optional[str] = Query(default=None)):
    return test_runner.get_active_jobs(drive_id=drive_id)


@router.get("/history", response_model=List[TestJobStatus])
async def get_tests_history(drive_id: Optional[str] = Query(default=None), limit: int = Query(default=30, ge=1, le=200)):
    return db.get_test_history(drive_id=drive_id, limit=limit)


@router.delete("/history")
async def clear_tests_history(drive_id: Optional[str] = Query(default=None)):
    deleted = db.clear_test_history(drive_id=drive_id)
    return {"ok": True, "deleted": deleted}


@router.get("/{job_id}", response_model=TestJobStatus)
async def get_test_status(job_id: str):
    job = test_runner.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Test non trovato")
    return job


@router.get("/{job_id}/stream")
async def stream_test_progress(job_id: str):
    return StreamingResponse(
        test_runner.subscribe(job_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
