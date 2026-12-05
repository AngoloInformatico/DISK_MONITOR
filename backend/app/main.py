"""Disk Monitor FastAPI Backend Entrypoint."""
from __future__ import annotations

import asyncio
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Callable, Optional

_shutdown_callback: Optional[Callable[[], None]] = None


def register_shutdown_callback(cb: Callable[[], None]) -> None:
    global _shutdown_callback
    _shutdown_callback = cb

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import CORS_ORIGINS
from .routers import drives, nodes, scheduler as scheduler_router, settings, tests
from .services.scheduler import scheduler
from .version import APP_NAME, APP_VERSION, COPYRIGHT_INFO


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Start background scheduler immediately; initial scan runs asynchronously
    # in a worker thread so the HTTP server is ready in <1s (preventing launcher timeouts).
    scheduler.start()
    try:
        yield
    finally:
        await scheduler.stop()


app = FastAPI(
    title="Disk Monitor API",
    description="Motore professionale di monitoraggio e diagnostica S.M.A.R.T. per HDD, SSD e NVMe.",
    version=APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(drives.router)
app.include_router(tests.router)
app.include_router(settings.router)
app.include_router(scheduler_router.router)
app.include_router(nodes.router)


@app.get("/api/health")
async def health_check():
    return {
        "status": "ok",
        "service": "disk-monitor-backend",
        "name": APP_NAME,
        "version": APP_VERSION,
    }


@app.get("/api/system/version")
async def get_system_version():
    return {
        "name": APP_NAME,
        "version": APP_VERSION,
        "copyright": COPYRIGHT_INFO,
    }


@app.post("/api/system/shutdown")
async def shutdown_server():
    """Cleanly stop the embedded desktop server when the user clicks 'Chiudi App'."""
    async def _do_stop():
        await asyncio.sleep(0.25)
        if _shutdown_callback is not None:
            _shutdown_callback()
        else:
            os._exit(0)

    asyncio.create_task(_do_stop())
    return {"ok": True, "message": "Arresto del server in corso..."}


def mount_frontend_if_available(target_app: FastAPI) -> None:
    """Serve the compiled React frontend when running standalone (e.g., DiskMonitor.exe)."""
    env_dir = os.getenv("DISK_MONITOR_FRONTEND_DIR")
    candidates = []
    if env_dir:
        candidates.append(Path(env_dir))
    candidates.append(Path(__file__).resolve().parent.parent.parent / "frontend" / "dist")

    for dist_dir in candidates:
        if dist_dir.is_dir() and (dist_dir / "index.html").is_file():
            assets_dir = dist_dir / "assets"
            if assets_dir.is_dir():
                target_app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

            @target_app.get("/{full_path:path}", include_in_schema=False)
            async def serve_spa(full_path: str):
                candidate = (dist_dir / full_path).resolve()
                if full_path and candidate.is_file() and str(candidate).startswith(str(dist_dir.resolve())):
                    return FileResponse(str(candidate))
                return FileResponse(str(dist_dir / "index.html"))
            break


mount_frontend_if_available(app)
