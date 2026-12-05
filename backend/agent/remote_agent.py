"""Lightweight Remote Agent for Disk Monitor Multi-Node Architecture.

Run this script on any Windows 11 PC/server on your LAN to push S.M.A.R.T. telemetry
periodically to the central Disk Monitor dashboard.

Example:
    python remote_agent.py --server http://192.168.1.10:8000 --node-id node-xxxx --api-key dm_xxxx --interval 300
"""
from __future__ import annotations

import argparse
import platform
import socket
import sys
import time
from pathlib import Path

import httpx

# Allow importing hardware scanner from parent backend package
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.services.hardware import scan_real_hardware


def push_once(server_url: str, node_id: str, api_key: str) -> None:
    drives = scan_real_hardware()
    payload = {
        "node_id": node_id,
        "api_key": api_key,
        "hostname": socket.gethostname(),
        "os_type": platform.system(),
        "drives": [d.model_dump() for d in drives],
    }
    url = f"{server_url.rstrip('/')}/api/nodes/telemetry"
    resp = httpx.post(url, json=payload, timeout=20)
    resp.raise_for_status()
    print(f"[DiskMonitor Agent] Sent {len(drives)} drives -> {resp.json()}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Disk Monitor Remote Telemetry Agent")
    parser.add_argument("--server", required=True, help="Central Disk Monitor URL (e.g. http://192.168.1.10:8000)")
    parser.add_argument("--node-id", required=True, help="Node ID generated in Disk Monitor UI")
    parser.add_argument("--api-key", required=True, help="API Key generated in Disk Monitor UI")
    parser.add_argument("--interval", type=int, default=300, help="Scan interval in seconds (default: 300)")
    parser.add_argument("--once", action="store_true", help="Push once and exit")
    args = parser.parse_args()

    while True:
        try:
            push_once(args.server, args.node_id, args.api_key)
        except Exception as exc:
            print(f"[DiskMonitor Agent] Error pushing telemetry: {exc}", file=sys.stderr)
        if args.once:
            break
        time.sleep(max(30, args.interval))


if __name__ == "__main__":
    main()
