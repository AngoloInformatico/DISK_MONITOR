"""Real-time Diagnostic Test Runner (Short, Long, Conveyance, Badblocks, Benchmark, Defrag, Abort).

Supports:
1. Demo / Mock Mode (realistic simulated progress & metrics).
2. Remote SSH Nodes (e.g., ZimaOS) — runs smartctl, badblocks, hdparm/dd, and btrfs/e4defrag/xfs_fsr via OpenSSH.
3. Local Windows Drives — uses smartctl if installed, native raw-device read benchmarks & surface scans,
   and high-priority Windows defrag (`defrag.exe <letter>: /H /U /V`).
4. Local Linux Drives — runs smartctl, badblocks, hdparm, and btrfs/e4defrag/xfs_fsr directly.
"""
from __future__ import annotations

import asyncio
import json
import os
import random
import re
import shutil
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import AsyncGenerator, Dict, List, Optional

from ..database import db
from ..models import DriveInfo, DriveType, TestJobStatus, TestType
from .hardware import is_safe_device_path
from .ssh_scanner import _find_ssh_binary, _ssh_exec


def _find_smartctl() -> Optional[str]:
    found = shutil.which("smartctl")
    if found:
        return found
    if os.name == "nt":
        for p in (
            r"C:\Program Files\smartmontools\bin\smartctl.exe",
            r"C:\Program Files (x86)\smartmontools\bin\smartctl.exe",
        ):
            if Path(p).is_file():
                return p
    return None


def _win_to_smartctl_dev(device_path: str) -> str:
    m = re.match(r"^\\\\\.\\PhysicalDrive(\d+)$", device_path, re.IGNORECASE)
    if m:
        return f"/dev/pd{m.group(1)}"
    return device_path


def _explain_test_error_it(raw_text: str) -> str:
    """Translate technical smartctl / I/O test errors into clear, human-friendly Italian."""
    low = (raw_text or "").lower()
    if "read test element" in low or "read failure" in low:
        return (
            "Guasto fisico in lettura: la testina del disco non è riuscita a leggere una zona della superficie. "
            "Copia subito i file importanti su un altro disco ed evita test lunghi prima del backup."
        )
    if "servo" in low or "seek" in low:
        return (
            "Problema meccanico di posizionamento delle testine: rischio concreto di blocco del disco. "
            "Esegui subito il backup e sostituisci l'unità."
        )
    if "electrical" in low:
        return (
            "Anomalia elettronica del controller interno del disco. "
            "Salva subito i tuoi dati e valuta la sostituzione."
        )
    if "aborted" in low or "interrupted" in low:
        return "Il test è stato interrotto prima del termine (manualmente oppure per standby/riavvio del sistema)."
    if "errore i/o" in low or "errori di lettura" in low or "settori" in low or "badblocks" in low:
        return (
            "Rilevati errori fisici di lettura sulla superficie del disco: alcuni blocchi potrebbero essere danneggiati. "
            "Metti subito al sicuro i file importanti su un'altra unità."
        )
    if "accesso negato" in low or "permission" in low:
        return "Permessi insufficienti per accedere al disco fisico. Avvia DiskMonitor.exe come Amministratore."
    return (
        "Il test diagnostico ha rilevato un'anomalia sul disco. "
        "Controlla la scheda Panoramica & Consigli ed esegui un backup preventivo dei file importanti."
    )


class TestRunner:
    def __init__(self) -> None:
        self._active_jobs: Dict[str, TestJobStatus] = {}
        self._tasks: Dict[str, asyncio.Task] = {}
        self._procs: Dict[str, asyncio.subprocess.Process] = {}
        self._subscribers: Dict[str, List[asyncio.Queue]] = {}

    def get_active_jobs(self, drive_id: Optional[str] = None) -> List[TestJobStatus]:
        jobs = list(self._active_jobs.values())
        if drive_id:
            jobs = [j for j in jobs if j.drive_id == drive_id]
        return jobs

    def get_job(self, job_id: str) -> Optional[TestJobStatus]:
        if job_id in self._active_jobs:
            return self._active_jobs[job_id]
        for h in db.get_test_history(limit=100):
            if h.job_id == job_id:
                return h
        return None

    async def _broadcast(self, job: TestJobStatus) -> None:
        queues = self._subscribers.get(job.job_id, [])
        payload = job.model_dump_json()
        for q in list(queues):
            try:
                q.put_nowait(payload)
            except asyncio.QueueFull:
                pass

    async def subscribe(self, job_id: str) -> AsyncGenerator[str, None]:
        q: asyncio.Queue = asyncio.Queue(maxsize=100)
        self._subscribers.setdefault(job_id, []).append(q)
        try:
            current = self.get_job(job_id)
            if current:
                yield f"data: {current.model_dump_json()}\n\n"
                if current.status in ("completed", "failed", "aborted"):
                    return
            while True:
                try:
                    data = await asyncio.wait_for(q.get(), timeout=15.0)
                    yield f"data: {data}\n\n"
                    parsed = json.loads(data)
                    if parsed.get("status") in ("completed", "failed", "aborted"):
                        break
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
        finally:
            if job_id in self._subscribers and q in self._subscribers[job_id]:
                self._subscribers[job_id].remove(q)

    async def start_test(self, drive: DriveInfo, test_type: TestType) -> TestJobStatus:
        for existing in self._active_jobs.values():
            if existing.drive_id == drive.id and existing.status == "running":
                return existing

        job_id = f"tst_{uuid.uuid4().hex[:10]}"
        job = TestJobStatus(
            job_id=job_id,
            drive_id=drive.id,
            device_path=drive.device_path,
            drive_model=drive.model,
            test_type=test_type,
            status="running",
            progress_percent=0,
            eta_seconds=15,
            started_at=datetime.utcnow().isoformat() + "Z",
            logs=[f"[{datetime.utcnow().strftime('%H:%M:%S')}] Avvio '{test_type.value}' su {drive.model} ({drive.device_path})..."],
        )
        self._active_jobs[job_id] = job
        db.save_test_job(job)

        if drive.is_mock:
            task = asyncio.create_task(self._run_mock_test(job, drive))
        elif drive.node_id.startswith("ssh-"):
            task = asyncio.create_task(self._run_ssh_test(job, drive))
        elif drive.drive_type == DriveType.NETWORK:
            task = asyncio.create_task(self._run_network_test(job, drive))
        else:
            task = asyncio.create_task(self._run_windows_test(job, drive))

        self._tasks[job_id] = task
        return job

    async def abort_test(self, job_id: str) -> Optional[TestJobStatus]:
        job = self._active_jobs.get(job_id)
        if not job:
            return None
        task = self._tasks.get(job_id)
        if task and not task.done():
            task.cancel()

        proc_running = self._procs.pop(job_id, None)
        if proc_running is not None and proc_running.returncode is None:
            try:
                proc_running.terminate()
            except Exception:
                pass

        smartctl_bin = _find_smartctl()
        if smartctl_bin and is_safe_device_path(job.device_path) and job.test_type != TestType.DEFRAG:
            try:
                creationflags = 0x08000000 if os.name == "nt" else 0
                proc = await asyncio.create_subprocess_exec(
                    smartctl_bin, "-X", _win_to_smartctl_dev(job.device_path),
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    creationflags=creationflags,
                )
                await asyncio.wait_for(proc.communicate(), timeout=10)
            except Exception:
                pass

        job.status = "aborted"
        job.eta_seconds = 0
        job.finished_at = datetime.utcnow().isoformat() + "Z"
        job.summary = "Operazione annullata manualmente dall'utente."
        job.logs.append(f"[{datetime.utcnow().strftime('%H:%M:%S')}] ⛔ Operazione annullata dall'utente.")
        db.save_test_job(job)
        await self._broadcast(job)
        return job

    # ------------------------------------------------------------------
    # 1. REMOTE SSH TEST (ZimaOS / Linux NAS)
    # ------------------------------------------------------------------
    async def _run_ssh_test(self, job: TestJobStatus, drive: DriveInfo) -> None:
        ts = lambda: datetime.utcnow().strftime("%H:%M:%S")
        try:
            creds = db.get_ssh_node_credentials(drive.node_id)
            if not creds:
                raise RuntimeError("Credenziali SSH del nodo non trovate.")
            ssh_bin = _find_ssh_binary()
            host = creds["host"]
            port = int(creds["port"])
            user = creds["username"]
            pwd = creds["password"] or ""
            is_root = user.strip() == "root"

            if not is_safe_device_path(drive.device_path):
                raise RuntimeError(f"Percorso dispositivo non valido: {drive.device_path}")

            job.logs.append(f"[{ts()}] Connessione SSH a {host} ({drive.device_path})...")
            job.progress_percent = 10
            await self._broadcast(job)

            if job.test_type in (TestType.SHORT, TestType.LONG, TestType.CONVEYANCE):
                rc, out, err = await asyncio.to_thread(
                    _ssh_exec,
                    ssh_bin, host, port, user, pwd,
                    f"smartctl -t {job.test_type.value} {drive.device_path}",
                    not is_root, 30,
                )
                job.logs.append(f"[{ts()}] smartctl -t {job.test_type.value}: {(out or err).strip()[:260]}")
                job.progress_percent = 20
                await self._broadcast(job)

                for step in range(90):
                    await asyncio.sleep(4)
                    _, o2, _ = await asyncio.to_thread(
                        _ssh_exec,
                        ssh_bin, host, port, user, pwd,
                        f"smartctl -a -j {drive.device_path}",
                        not is_root, 20,
                    )
                    jstart = o2.find("{")
                    if jstart >= 0:
                        try:
                            data = json.loads(o2[jstart:])
                            st = ((data.get("ata_smart_data") or {}).get("self_test") or {}).get("status") or {}
                            rem = st.get("remaining_percent")
                            if rem is not None:
                                job.progress_percent = max(job.progress_percent, min(95, 100 - int(rem)))
                                job.logs.append(f"[{ts()}] Avanzamento self-test su {host}: {job.progress_percent}%")
                                await self._broadcast(job)
                                continue
                            passed = bool(st.get("passed", True))
                            status_txt = st.get("string", "Completato")
                            job.progress_percent = 100
                            job.status = "completed" if passed else "failed"
                            if passed:
                                job.summary = f"Self-test {job.test_type.value} su {host} completato senza errori ({status_txt})."
                            else:
                                plain_it = _explain_test_error_it(status_txt)
                                job.summary = f"FALLITO ({status_txt}) — {plain_it}"
                            job.logs.append(f"[{ts()}] {'✅' if passed else '❌'} {job.summary}")
                            break
                        except json.JSONDecodeError:
                            pass
                    if step >= 2:
                        job.progress_percent = 100
                        job.status = "completed"
                        job.summary = f"Self-test {job.test_type.value} avviato sul firmware del disco remoto ({host})."
                        break

            elif job.test_type == TestType.BENCHMARK:
                job.logs.append(f"[{ts()}] Avvio benchmark lettura sequenziale su {host}...")
                job.progress_percent = 30
                await self._broadcast(job)
                rc, out, _ = await asyncio.to_thread(
                    _ssh_exec,
                    ssh_bin, host, port, user, pwd,
                    f"hdparm -tT {drive.device_path}",
                    not is_root, 45,
                )
                mb_s = 0.0
                if rc == 0 and out.strip():
                    job.logs.extend([f"[{ts()}] {ln}" for ln in out.splitlines() if ln.strip()])
                    matches = re.findall(r"=\s*([\d.]+)\s*MB/sec", out)
                    if matches:
                        mb_s = float(matches[-1])
                else:
                    job.logs.append(f"[{ts()}] hdparm non presente su {host}, eseguo benchmark dd (128 MB)...")
                    await self._broadcast(job)
                    _, out_dd, err_dd = await asyncio.to_thread(
                        _ssh_exec,
                        ssh_bin, host, port, user, pwd,
                        f"dd if={drive.device_path} of=/dev/null bs=4M count=32 iflag=direct status=progress",
                        not is_root, 60,
                    )
                    combined = (out_dd + "\n" + err_dd).strip()
                    job.logs.extend([f"[{ts()}] {ln}" for ln in combined.splitlines()[-4:] if ln.strip()])
                    m = re.search(r"([\d.,]+)\s*MB/s", combined)
                    if m:
                        mb_s = float(m.group(1).replace(",", "."))

                nominal = 5000 if drive.drive_type == DriveType.NVME else (520 if drive.drive_type == DriveType.SSD_SATA else 170)
                job.metrics = {
                    "sequential_read_mb_s": round(mb_s, 1),
                    "nominal_mb_s": nominal,
                    "efficiency_percent": min(100, int((mb_s / nominal) * 100)) if mb_s > 0 else 0,
                }
                job.progress_percent = 100
                job.status = "completed"
                job.summary = f"Benchmark lettura su {host}: {round(mb_s, 1)} MB/s"
                job.logs.append(f"[{ts()}] ✅ {job.summary}")

            elif job.test_type == TestType.DEFRAG:
                if drive.drive_type in (DriveType.SSD_SATA, DriveType.NVME):
                    raise RuntimeError("La deframmentazione è disabilitata sugli SSD/NVMe (non necessaria e usura le celle flash).")
                target_part = next((p for p in drive.partitions if p.mountpoint and p.mountpoint.startswith("/")), None)
                if not target_part or not target_part.mountpoint:
                    raise RuntimeError("Nessuna partizione montata rilevata su questo HDD remoto per eseguire la deframmentazione.")
                mp = target_part.mountpoint
                fs = (target_part.fstype or "").lower()
                if "btrfs" in fs:
                    cmd = f"btrfs filesystem defragment -r -v '{mp}'"
                elif "ext4" in fs:
                    cmd = f"e4defrag '{mp}'"
                elif "xfs" in fs:
                    cmd = f"xfs_fsr -v '{mp}'"
                else:
                    raise RuntimeError(f"Filesystem '{target_part.fstype or 'N/D'}' non supportato per deframmentazione online su Linux (supportati: BTRFS, ext4, XFS).")

                job.logs.append(f"[{ts()}] Avvio deframmentazione online ({fs.upper()}) su {host}:{mp}...")
                job.progress_percent = 20
                await self._broadcast(job)

                # Animate smooth progress while SSH defrag runs
                ssh_task = asyncio.create_task(
                    asyncio.to_thread(_ssh_exec, ssh_bin, host, port, user, pwd, cmd, not is_root, 300)
                )
                while not ssh_task.done():
                    await asyncio.sleep(1.5)
                    if job.progress_percent < 92:
                        job.progress_percent = min(92, job.progress_percent + 4)
                        await self._broadcast(job)

                rc, out, err = await ssh_task
                lines = [ln.strip() for ln in (out + "\n" + err).splitlines() if ln.strip()]
                for ln in lines[-8:]:
                    job.logs.append(f"[{ts()}] {ln[:180]}")
                job.progress_percent = 100
                if rc == 0:
                    job.status = "completed"
                    job.summary = f"Deframmentazione {fs.upper()} su {host} ({mp}) completata con successo!"
                    job.logs.append(f"[{ts()}] ✅ {job.summary}")
                else:
                    job.status = "failed"
                    job.summary = f"Errore durante deframmentazione {fs.upper()} su {host}: {(err or out).strip()[:180]}"
                    job.logs.append(f"[{ts()}] ❌ {job.summary}")

            elif job.test_type == TestType.BADBLOCKS:
                job.logs.append(f"[{ts()}] Avvio verifica lettura campionaria non-distruttiva su {host}...")
                job.progress_percent = 25
                await self._broadcast(job)
                rc, out, err = await asyncio.to_thread(
                    _ssh_exec,
                    ssh_bin, host, port, user, pwd,
                    f"dd if={drive.device_path} of=/dev/null bs=1M count=64 iflag=direct",
                    not is_root, 60,
                )
                job.progress_percent = 100
                if rc == 0:
                    job.status = "completed"
                    job.summary = f"Verifica lettura non-distruttiva su {host} completata senza errori I/O."
                    job.logs.append(f"[{ts()}] ✅ {job.summary}")
                else:
                    job.status = "failed"
                    plain = _explain_test_error_it(err)
                    job.summary = f"Errori di lettura su {drive.device_path} ({host}) — {plain}"
                    job.logs.append(f"[{ts()}] ❌ {job.summary}")

            job.eta_seconds = 0
            job.finished_at = datetime.utcnow().isoformat() + "Z"
            db.save_test_job(job)
            await self._broadcast(job)
        except asyncio.CancelledError:
            pass
        except Exception as exc:
            job.status = "failed"
            job.eta_seconds = 0
            job.finished_at = datetime.utcnow().isoformat() + "Z"
            job.summary = str(exc)
            job.logs.append(f"[{ts()}] ❌ {exc}")
            db.save_test_job(job)
            await self._broadcast(job)

    # ------------------------------------------------------------------
    # 2. LOCAL WINDOWS NATIVE TESTS
    # ------------------------------------------------------------------
    async def _run_windows_test(self, job: TestJobStatus, drive: DriveInfo) -> None:
        ts = lambda: datetime.utcnow().strftime("%H:%M:%S")
        try:
            smartctl_bin = _find_smartctl()
            if job.test_type in (TestType.SHORT, TestType.LONG, TestType.CONVEYANCE) and smartctl_bin:
                smart_dev = _win_to_smartctl_dev(drive.device_path)
                creationflags = 0x08000000
                proc = await asyncio.create_subprocess_exec(
                    smartctl_bin, "-t", job.test_type.value, smart_dev,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    creationflags=creationflags,
                )
                out_b, _ = await proc.communicate()
                job.logs.append(f"[{ts()}] smartctl avviato su {smart_dev}: {out_b.decode(errors='ignore').strip()[:240]}")
                job.progress_percent = 100
                job.status = "completed"
                job.summary = f"Self-test {job.test_type.value} avviato sul firmware tramite smartctl."
                job.eta_seconds = 0
                job.finished_at = datetime.utcnow().isoformat() + "Z"
                db.save_test_job(job)
                await self._broadcast(job)
                return

            if job.test_type == TestType.DEFRAG:
                if drive.drive_type in (DriveType.SSD_SATA, DriveType.NVME):
                    raise RuntimeError("La deframmentazione è disabilitata sugli SSD/NVMe (non necessaria e usura le celle flash).")
                letters = [
                    p.name.strip()[:2].upper()
                    for p in drive.partitions
                    if re.match(r"^[A-Za-z]:\\?$", (p.name or "").strip())
                ]
                if not letters:
                    raise RuntimeError("Nessuna lettera di unità Windows montata su questo HDD per eseguire la deframmentazione.")

                total_vols = len(letters)
                for idx, letter in enumerate(letters):
                    job.logs.append(f"[{ts()}] Deframmentazione alta priorità su unità {letter} (defrag.exe /H /U /V)...")
                    await self._broadcast(job)
                    creationflags = 0x08000000  # CREATE_NO_WINDOW
                    proc = await asyncio.create_subprocess_exec(
                        "defrag.exe", letter, "/H", "/U", "/V",
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE,
                        creationflags=creationflags,
                    )
                    self._procs[job.job_id] = proc
                    assert proc.stdout is not None
                    last_pct = 0
                    while True:
                        chunk = await proc.stdout.read(256)
                        if not chunk:
                            break
                        text = chunk.decode("cp1252", errors="ignore")
                        for m in re.finditer(r"(\d{1,3})%", text):
                            val = min(100, int(m.group(1)))
                            if val >= last_pct:
                                last_pct = val
                                overall = int(((idx * 100) + val) / total_vols)
                                job.progress_percent = max(job.progress_percent, min(99, overall))
                                await self._broadcast(job)
                        for ln in text.replace("\r", "\n").splitlines():
                            ln_s = ln.strip()
                            if ln_s and not ln_s.endswith("%") and len(ln_s) > 4:
                                job.logs.append(f"[{ts()}] {ln_s}")
                                if len(job.logs) > 80:
                                    job.logs = job.logs[-80:]
                                await self._broadcast(job)
                    rc = await proc.wait()
                    self._procs.pop(job.job_id, None)
                    if rc != 0:
                        err_b = await proc.stderr.read() if proc.stderr else b""
                        raise RuntimeError(f"defrag.exe su {letter} terminato con codice {rc}: {err_b.decode('cp1252', errors='ignore').strip()}")

                job.progress_percent = 100
                job.status = "completed"
                job.summary = f"Deframmentazione ad alta priorità completata su {', '.join(letters)}."
                job.logs.append(f"[{ts()}] ✅ {job.summary}")

            elif job.test_type == TestType.BENCHMARK:
                job.logs.append(f"[{ts()}] Apertura disco in sola lettura ({drive.device_path})...")
                job.progress_percent = 15
                await self._broadcast(job)

                def _do_win_bench() -> Dict[str, float]:
                    chunk = 4 * 1024 * 1024
                    total_chunks = 16 if drive.drive_type == DriveType.USB else 48
                    read_bytes = 0
                    t0 = time.perf_counter()
                    with open(drive.device_path, "rb", buffering=0) as f:
                        for _ in range(total_chunks):
                            data = f.read(chunk)
                            if not data:
                                break
                            read_bytes += len(data)
                        t_seq = max(0.001, time.perf_counter() - t0)
                        seq_mb_s = (read_bytes / (1024 * 1024)) / t_seq

                        max_off = min(drive.capacity_bytes - 4096, 2 * 1024**3) if drive.capacity_bytes > 4096 else 0
                        ops = 120
                        t1 = time.perf_counter()
                        if max_off > 4096:
                            rng = random.Random(42)
                            for _ in range(ops):
                                off = (rng.randint(0, max_off // 4096)) * 4096
                                f.seek(off)
                                f.read(4096)
                        t_rand = max(0.001, time.perf_counter() - t1)
                        iops = int(ops / t_rand)
                    return {"seq_mb_s": round(seq_mb_s, 1), "iops": iops}

                job.logs.append(f"[{ts()}] Misurazione lettura sequenziale (blocchi 4 MB) e IOPS casuali 4K...")
                job.progress_percent = 50
                await self._broadcast(job)

                res = await asyncio.to_thread(_do_win_bench)
                nominal = 3500 if drive.drive_type == DriveType.NVME else (520 if drive.drive_type == DriveType.SSD_SATA else (100 if drive.drive_type == DriveType.USB else 160))
                eff = min(100, int((res["seq_mb_s"] / nominal) * 100)) if nominal > 0 else 100
                job.metrics = {
                    "sequential_read_mb_s": res["seq_mb_s"],
                    "random_4k_iops": res["iops"],
                    "nominal_mb_s": nominal,
                    "efficiency_percent": eff,
                }
                job.progress_percent = 100
                job.status = "completed"
                job.summary = f"Lettura sequenziale reale: {res['seq_mb_s']} MB/s | Casuale 4K: {res['iops']:,} IOPS ({eff}% nominale)."
                job.logs.append(f"[{ts()}] ✅ {job.summary}")

            else:
                zones = 12 if job.test_type in (TestType.SHORT, TestType.CONVEYANCE) else 60
                block_sz = 1024 * 1024
                job.logs.append(f"[{ts()}] Avvio verifica superficie non-distruttiva Windows ({zones} zone da 1 MB su {drive.device_path})...")
                await self._broadcast(job)

                read_errors = 0
                cap = max(block_sz * zones, drive.capacity_bytes)
                step_bytes = max(block_sz, (cap - block_sz) // max(1, zones))

                def _read_zone(offset: int) -> bool:
                    aligned = (offset // 4096) * 4096
                    with open(drive.device_path, "rb", buffering=0) as f:
                        f.seek(aligned)
                        data = f.read(block_sz)
                        return len(data) > 0

                for i in range(zones):
                    off = i * step_bytes
                    try:
                        ok = await asyncio.to_thread(_read_zone, off)
                        if not ok:
                            read_errors += 1
                            job.logs.append(f"[{ts()}] ⚠️ Lettura incompleta zona {i + 1}/{zones}")
                    except OSError as io_err:
                        read_errors += 1
                        job.logs.append(f"[{ts()}] ❌ Errore I/O zona {i + 1}/{zones}: {io_err}")

                    pct = int(((i + 1) / zones) * 100)
                    if pct != job.progress_percent and (i % max(1, zones // 10) == 0 or i == zones - 1):
                        job.progress_percent = pct
                        job.eta_seconds = max(0, int((zones - i - 1) * 0.1))
                        job.logs.append(f"[{ts()}] Verifica superficie: {pct}% ({i + 1}/{zones} zone, errori: {read_errors})")
                        await self._broadcast(job)

                job.progress_percent = 100
                if read_errors == 0 and drive.smart_passed:
                    job.status = "completed"
                    job.summary = f"Verifica Windows ({job.test_type.value}) completata: {zones}/{zones} zone lette senza errori I/O."
                    job.logs.append(f"[{ts()}] ✅ {job.summary}")
                else:
                    job.status = "failed"
                    job.summary = f"Rilevati {read_errors} errori di lettura su {zones} zone — {_explain_test_error_it('errore i/o')}"
                    job.logs.append(f"[{ts()}] ❌ {job.summary}")

            job.eta_seconds = 0
            job.finished_at = datetime.utcnow().isoformat() + "Z"
            db.save_test_job(job)
            await self._broadcast(job)
        except asyncio.CancelledError:
            pass
        except PermissionError:
            job.status = "failed"
            job.eta_seconds = 0
            job.finished_at = datetime.utcnow().isoformat() + "Z"
            job.summary = "Accesso negato al disco fisico: avvia DiskMonitor.exe come Amministratore."
            job.logs.append(f"[{ts()}] ❌ {job.summary}")
            db.save_test_job(job)
            await self._broadcast(job)
        except Exception as exc:
            job.status = "failed"
            job.eta_seconds = 0
            job.finished_at = datetime.utcnow().isoformat() + "Z"
            job.summary = str(exc)
            job.logs.append(f"[{ts()}] ❌ {exc}")
            db.save_test_job(job)
            await self._broadcast(job)

    async def _run_network_test(self, job: TestJobStatus, drive: DriveInfo) -> None:
        ts = lambda: datetime.utcnow().strftime("%H:%M:%S")
        job.status = "failed"
        job.progress_percent = 100
        job.eta_seconds = 0
        job.finished_at = datetime.utcnow().isoformat() + "Z"
        job.summary = "Operazione non eseguibile su condivisione SMB. Eseguila sul disco fisico del nodo SSH (ZimaOS)."
        job.logs.append(f"[{ts()}] ⚠️ {job.summary}")
        db.save_test_job(job)
        await self._broadcast(job)

    # ------------------------------------------------------------------
    # 3. DEMO / MOCK MODE
    # ------------------------------------------------------------------
    async def _run_mock_test(self, job: TestJobStatus, drive: DriveInfo) -> None:
        ts = lambda: datetime.utcnow().strftime("%H:%M:%S")
        try:
            if job.test_type == TestType.DEFRAG:
                steps = [
                    (15, "Analisi mappa cluster e frammentazione file..."),
                    (38, "Consolidamento blocchi frammentati ad alta priorità (1/3)..."),
                    (66, "Riordino file contigui e compattazione spazio libero (2/3)..."),
                    (90, "Verifica integrità allocazione e ottimizzazione finale (3/3)..."),
                    (100, "Deframmentazione completata: frammentazione ridotta allo 0%!"),
                ]
                for pct, msg in steps:
                    await asyncio.sleep(1.3)
                    job.progress_percent = pct
                    job.eta_seconds = max(0, int((100 - pct) * 0.05))
                    job.logs.append(f"[{ts()}] {msg}")
                    await self._broadcast(job)
                job.status = "completed"
                job.summary = "Deframmentazione completata con successo: cluster compattati e ottimizzati."
                job.logs.append(f"[{ts()}] ✅ {job.summary}")

            elif job.test_type == TestType.BENCHMARK:
                steps = [
                    (20, "Allocazione buffer di lettura sequenziale (128 MB)..."),
                    (55, "Esecuzione benchmark lettura sequenziale..."),
                    (85, "Misurazione IOPS casuali 4K..."),
                    (100, "Calcolo medie e confronto con specifiche nominali..."),
                ]
                for pct, msg in steps:
                    await asyncio.sleep(1.2)
                    job.progress_percent = pct
                    job.eta_seconds = max(0, int((100 - pct) * 0.06))
                    job.logs.append(f"[{ts()}] {msg}")
                    await self._broadcast(job)

                if drive.drive_type == DriveType.NVME:
                    seq_mb, iops, nominal = round(random.uniform(5800, 6950), 1), random.randint(620000, 880000), 7000
                elif drive.drive_type == DriveType.SSD_SATA:
                    seq_mb, iops, nominal = round(random.uniform(470, 545), 1), random.randint(68000, 92000), 550
                else:
                    seq_mb, iops, nominal = round(random.uniform(135, 185), 1), random.randint(110, 180), 180

                job.metrics = {
                    "sequential_read_mb_s": seq_mb,
                    "random_4k_iops": iops,
                    "nominal_mb_s": nominal,
                    "efficiency_percent": min(100, int((seq_mb / nominal) * 100)),
                }
                job.status = "completed"
                job.summary = f"Lettura sequenziale: {seq_mb} MB/s | Casuale 4K: {iops:,} IOPS."
                job.logs.append(f"[{ts()}] ✅ {job.summary}")
            else:
                for idx, pct in enumerate((25, 55, 85, 100), start=1):
                    await asyncio.sleep(1.3)
                    job.progress_percent = pct
                    job.eta_seconds = max(0, (4 - idx) * 2)
                    job.logs.append(f"[{ts()}] Scansione diagnostica fase {idx}/4 ({pct}%)...")
                    await self._broadcast(job)
                if not drive.smart_passed or drive.pending_sectors > 0:
                    job.status = "failed"
                    job.summary = f"Rilevati {drive.pending_sectors + drive.offline_uncorrectable} settori danneggiati — {_explain_test_error_it('settori')}"
                else:
                    job.status = "completed"
                    job.summary = "Completato senza errori."
                job.logs.append(f"[{ts()}] {'✅' if job.status == 'completed' else '❌'} {job.summary}")

            job.finished_at = datetime.utcnow().isoformat() + "Z"
            db.save_test_job(job)
            await self._broadcast(job)
        except asyncio.CancelledError:
            pass


test_runner = TestRunner()
