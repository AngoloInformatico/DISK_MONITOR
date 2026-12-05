"""API routes for Multi-Node / Remote Server Agent Monitoring."""
from __future__ import annotations

from typing import List

from fastapi import APIRouter, HTTPException

from ..database import db
from ..models import DriveInfo, NodeTelemetryPayload, RemoteNode, RemoteNodeCreate, SshNode, SshNodeCreate
from ..services.advisor import evaluate_drive
from ..services.alerts import evaluate_alerts_for_drives
from ..services.ssh_scanner import scan_ssh_node

router = APIRouter(prefix="/api/nodes", tags=["nodes"])


@router.get("", response_model=List[RemoteNode])
async def list_nodes():
    return db.list_remote_nodes()


@router.post("", response_model=RemoteNode)
async def create_node(payload: RemoteNodeCreate):
    return db.create_remote_node(payload)


@router.delete("/{node_id}")
async def delete_node(node_id: str):
    if not db.delete_remote_node(node_id):
        raise HTTPException(status_code=404, detail="Nodo non trovato")
    return {"ok": True}


@router.post("/telemetry")
async def ingest_telemetry(payload: NodeTelemetryPayload):
    """Endpoint called by remote_agent.py running on other PCs/Servers on the LAN."""
    node = db.get_remote_node(payload.node_id)
    if not node or node.api_key != payload.api_key:
        raise HTTPException(status_code=401, detail="Credenziali nodo non valide")

    settings = db.get_alert_settings()
    evaluated = []
    for d in payload.drives:
        d.node_id = node.id
        d.node_name = node.name
        d.id = f"{node.id}_{d.id.split('_')[-1]}"
        d = evaluate_drive(d, settings)
        db.upsert_drive_snapshot(d, record_history=True)
        evaluated.append(d)

    db.update_remote_node_status(node.id, len(evaluated))
    await evaluate_alerts_for_drives(evaluated)
    return {"ok": True, "ingested_drives": len(evaluated)}


# --- Direct SSH Nodes (ZimaOS / NAS Linux) ---
@router.get("/ssh", response_model=List[SshNode])
async def list_ssh_nodes():
    return db.list_ssh_nodes()


@router.post("/ssh", response_model=SshNode)
async def create_ssh_node(payload: SshNodeCreate):
    return db.create_ssh_node(payload)


@router.post("/ssh/{node_id}/scan", response_model=List[DriveInfo])
async def trigger_ssh_node_scan(node_id: str):
    creds = db.get_ssh_node_credentials(node_id)
    if not creds:
        raise HTTPException(status_code=404, detail="Nodo SSH non trovato")
    settings = db.get_alert_settings()
    try:
        drives = scan_ssh_node(
            node_id=creds["id"],
            node_name=creds["name"],
            host=creds["host"],
            port=int(creds["port"]),
            username=creds["username"],
            password=creds["password"] or "",
            settings=settings,
        )
        # Replace previous snapshots for this SSH node
        with db.connect() as conn:
            conn.execute("DELETE FROM drive_snapshots WHERE node_id = ?", (node_id,))
        for d in drives:
            db.upsert_drive_snapshot(d, record_history=True)
        db.update_ssh_node_result(node_id, "online", len(drives), None)
        await evaluate_alerts_for_drives(drives)
        return drives
    except Exception as exc:
        db.update_ssh_node_result(node_id, "error", 0, str(exc))
        raise HTTPException(status_code=502, detail=f"Errore connessione SSH a {creds['host']}: {exc}")


@router.delete("/ssh/{node_id}")
async def delete_ssh_node(node_id: str):
    if not db.delete_ssh_node(node_id):
        raise HTTPException(status_code=404, detail="Nodo SSH non trovato")
    return {"ok": True}
