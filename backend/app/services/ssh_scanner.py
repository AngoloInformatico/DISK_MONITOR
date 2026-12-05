"""SSH Remote S.M.A.R.T. Scanner for ZimaOS, TrueNAS, Proxmox, and Linux Servers.

Uses the operating system's built-in OpenSSH client (`ssh`) with `SSH_ASKPASS_REQUIRE=force`
so it has zero native C/Rust DLL dependencies and works reliably inside PyInstaller .exe builds.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from ..models import AlertSettings, DriveInfo, DriveType, PartitionInfo
from .advisor import evaluate_drive
from .hardware import _infer_vendor, is_safe_device_path, parse_smartctl_json

SAFE_HOST_RE = re.compile(r"^[a-zA-Z0-9._:-]+$")
SAFE_USER_RE = re.compile(r"^[a-zA-Z0-9._-]+$")


def _find_ssh_binary() -> str:
    found = shutil.which("ssh")
    if found:
        return found
    win_ssh = Path(r"C:\Windows\System32\OpenSSH\ssh.exe")
    if win_ssh.is_file():
        return str(win_ssh)
    raise RuntimeError("Client OpenSSH (ssh) non trovato sul sistema.")


def _create_askpass_helper(password: str) -> Path:
    """Create a temporary askpass script that echoes the SSH password and is deleted right after use."""
    if os.name == "nt":
        # Escape batch special characters safely via PowerShell env var read
        fd, path_str = tempfile.mkstemp(prefix="dm_askpass_", suffix=".cmd")
        os.close(fd)
        p = Path(path_str)
        p.write_text("@echo off\r\necho %DM_SSH_PASS%\r\n", encoding="utf-8")
        return p
    fd, path_str = tempfile.mkstemp(prefix="dm_askpass_", suffix=".sh")
    os.close(fd)
    p = Path(path_str)
    p.write_text("#!/bin/sh\nprintf '%s\\n' \"$DM_SSH_PASS\"\n", encoding="utf-8")
    p.chmod(stat.S_IRUSR | stat.S_IXUSR)
    return p


def _ssh_exec(
    ssh_bin: str,
    host: str,
    port: int,
    username: str,
    password: str,
    remote_cmd: str,
    use_sudo: bool = False,
    timeout: int = 20,
) -> Tuple[int, str, str]:
    if not SAFE_HOST_RE.match(host):
        raise ValueError("Host SSH non valido.")
    if not SAFE_USER_RE.match(username):
        raise ValueError("Username SSH non valido.")

    cmd_to_run = f"sudo -S -p '' {remote_cmd}" if use_sudo else remote_cmd
    args = [
        ssh_bin,
        "-p",
        str(int(port)),
        "-o",
        "StrictHostKeyChecking=no",
        "-o",
        "UserKnownHostsFile=/dev/null",
        "-o",
        "ConnectTimeout=10",
        "-o",
        "LogLevel=ERROR",
        f"{username}@{host}",
        cmd_to_run,
    ]

    env = os.environ.copy()
    askpass_file: Optional[Path] = None
    try:
        if password:
            askpass_file = _create_askpass_helper(password)
            env["DM_SSH_PASS"] = password
            env["SSH_ASKPASS"] = str(askpass_file)
            env["SSH_ASKPASS_REQUIRE"] = "force"
            env["DISPLAY"] = "none"

        creationflags = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW
        proc = subprocess.run(
            args,
            input=(password + "\n") if (use_sudo and password) else None,
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,
            env=env,
            creationflags=creationflags,
        )
        return proc.returncode, proc.stdout, proc.stderr
    finally:
        if askpass_file is not None:
            try:
                askpass_file.unlink(missing_ok=True)
            except Exception:
                pass


def scan_ssh_node(
    node_id: str,
    node_name: str,
    host: str,
    port: int,
    username: str,
    password: str,
    settings: Optional[AlertSettings] = None,
) -> List[DriveInfo]:
    """Connect to a remote Linux/ZimaOS host via OpenSSH and extract real S.M.A.R.T. data for all disks."""
    ssh_bin = _find_ssh_binary()

    # 1. List block devices via lsblk (with FSUSED/FSSIZE/FSAVAIL if supported, fallback to standard columns)
    rc, out, err = _ssh_exec(
        ssh_bin,
        host,
        port,
        username,
        password,
        "lsblk -J -b -o NAME,MODEL,SERIAL,SIZE,ROTA,TRAN,TYPE,MOUNTPOINT,FSTYPE,FSSIZE,FSUSED,FSAVAIL",
        use_sudo=False,
    )
    if rc != 0 or not out.strip():
        rc, out, err = _ssh_exec(
            ssh_bin,
            host,
            port,
            username,
            password,
            "lsblk -J -b -o NAME,MODEL,SERIAL,SIZE,ROTA,TRAN,TYPE,MOUNTPOINT,FSTYPE",
            use_sudo=False,
        )
    if rc != 0 or not out.strip():
        raise RuntimeError(f"Connessione SSH fallita su {host}: {err.strip() or 'verifica IP, utente e password'}")

    lsblk_data = json.loads(out)

    # 2. Collect df usage map (by both device source and mountpoint target)
    df_by_dev: Dict[str, Tuple[int, int, int]] = {}
    df_by_mnt: Dict[str, Tuple[int, int, int]] = {}
    rc_df, out_df, _ = _ssh_exec(
        ssh_bin, host, port, username, password, "df -B1 --output=source,size,used,avail,target", use_sudo=False
    )
    if rc_df == 0:
        for line in out_df.splitlines()[1:]:
            cols = line.split(None, 4)
            if len(cols) >= 5:
                try:
                    entry = (int(cols[1]), int(cols[2]), int(cols[3]))
                    df_by_dev[cols[0]] = entry
                    df_by_mnt[cols[4].strip()] = entry
                except ValueError:
                    pass

    def _collect_partitions(node: Dict, include_self_if_fs: bool = False) -> List[PartitionInfo]:
        collected: List[PartitionInfo] = []
        children = node.get("children") or []

        def _make_part(item: Dict) -> Optional[PartitionInfo]:
            n_name = str(item.get("name") or "")
            n_path = f"/dev/{n_name}" if n_name and not n_name.startswith("/dev/") else n_name
            mp = item.get("mountpoint")
            fs = item.get("fstype")
            if not mp and not fs and item is node:
                return None
            n_size = int(item.get("size") or 0)
            fs_size = int(item.get("fssize") or 0)
            fs_used = int(item.get("fsused") or 0)
            fs_avail = int(item.get("fsavail") or 0)

            if n_path in df_by_dev:
                t_b, u_b, f_b = df_by_dev[n_path]
            elif mp and mp in df_by_mnt:
                t_b, u_b, f_b = df_by_mnt[mp]
            elif fs_size > 0 or fs_used > 0:
                t_b = fs_size or n_size
                u_b = fs_used
                f_b = fs_avail if fs_avail > 0 else max(0, t_b - u_b)
            else:
                t_b, u_b, f_b = n_size, 0, n_size

            pct = round((u_b / t_b) * 100, 1) if t_b > 0 else 0.0
            return PartitionInfo(
                name=n_path,
                mountpoint=mp,
                fstype=fs,
                total_bytes=t_b,
                used_bytes=u_b,
                free_bytes=f_b,
                used_percent=pct,
            )

        if not children and include_self_if_fs:
            p = _make_part(node)
            if p is not None:
                collected.append(p)
        else:
            for ch in children:
                sub = ch.get("children") or []
                if sub:
                    collected.extend(_collect_partitions(ch, include_self_if_fs=True))
                else:
                    p = _make_part(ch)
                    if p is not None:
                        collected.append(p)
        return collected

    # 3. Inspect each physical disk with smartctl -a -j
    drives: List[DriveInfo] = []
    is_root = username.strip() == "root"

    for dev in lsblk_data.get("blockdevices", []):
        if dev.get("type") != "disk":
            continue
        name = str(dev.get("name") or "")
        if name.startswith(("loop", "ram", "zram", "sr")):
            continue
        device_path = f"/dev/{name}"
        if not is_safe_device_path(device_path):
            continue

        tran = (dev.get("tran") or "").upper()
        rota = bool(dev.get("rota"))
        if tran == "NVME" or name.startswith("nvme"):
            dtype = DriveType.NVME
            iface = "PCIe NVMe"
        elif tran == "USB":
            dtype = DriveType.USB
            iface = "USB 3.x"
        elif rota:
            dtype = DriveType.HDD
            iface = f"{tran or 'SATA'} 3.0"
        else:
            dtype = DriveType.SSD_SATA
            iface = f"{tran or 'SATA'} 3.0"

        parts: List[PartitionInfo] = _collect_partitions(dev, include_self_if_fs=True)

        cap_bytes = int(dev.get("size") or 0)
        _, smart_out, _ = _ssh_exec(
            ssh_bin,
            host,
            port,
            username,
            password,
            f"smartctl -a -j {device_path}",
            use_sudo=not is_root,
        )
        if not smart_out.strip() and not is_root:
            _, smart_out, _ = _ssh_exec(
                ssh_bin, host, port, username, password, f"smartctl -a -j {device_path}", use_sudo=False
            )

        drive_obj: Optional[DriveInfo] = None
        if smart_out.strip():
            json_start = smart_out.find("{")
            if json_start >= 0:
                try:
                    smart_json = json.loads(smart_out[json_start:])
                    if (
                        smart_json.get("model_name")
                        or smart_json.get("ata_smart_attributes")
                        or smart_json.get("nvme_smart_health_information_log")
                    ):
                        drive_obj = parse_smartctl_json(
                            smart_json,
                            device_path=device_path,
                            partitions=parts,
                            drive_type_hint=dtype,
                            interface_hint=iface,
                            capacity_hint=cap_bytes,
                        )
                        drive_obj.smart_available = True
                except json.JSONDecodeError:
                    pass

        if drive_obj is None:
            model = str(dev.get("model") or f"Disco {name}").strip()
            used_b = sum(p.used_bytes for p in parts)
            drive_obj = DriveInfo(
                id=f"{node_id}_{name}",
                device_path=device_path,
                vendor=_infer_vendor(model),
                model=model,
                serial=str(dev.get("serial") or "N/A").strip(),
                firmware="N/A",
                drive_type=dtype,
                interface=iface,
                capacity_bytes=cap_bytes,
                used_bytes=used_b,
                free_bytes=max(0, cap_bytes - used_b),
                smart_available=False,
                partitions=parts,
                last_scan_at=datetime.utcnow().isoformat() + "Z",
                is_mock=False,
            )

        safe_tail = re.sub(r"[^a-zA-Z0-9_-]", "_", name).lower()
        drive_obj.id = f"{node_id}_{safe_tail}"
        drive_obj.node_id = node_id
        drive_obj.node_name = f"{node_name} ({host})"
        drives.append(evaluate_drive(drive_obj, settings))

    return drives
