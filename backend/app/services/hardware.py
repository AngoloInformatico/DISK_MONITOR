"""Windows 11 Hardware Detection & S.M.A.R.T. Parser.

Security:
- Strictly validates device paths via allowlist regex.
- Never uses shell=True or string concatenation in subprocess calls.
- Parses structured JSON output from PowerShell CIM, WMI SMART, and smartctl.
"""
from __future__ import annotations

import json
import os
import platform
import re
import shutil
import subprocess
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from ..models import AlertSettings, DriveInfo, DriveType, PartitionInfo, SmartAttribute
from .advisor import evaluate_drive
from .glossary import SMART_ATTRIBUTE_DESCRIPTIONS_IT

SAFE_DEVICE_RE = re.compile(
    r"^(/dev/(sd[a-z]{1,2}|hd[a-z]{1,2}|nvme\d+(n\d+)?|vd[a-z]{1,2}|pd\d+|disk\d+)|\\\\\.\\PhysicalDrive\d+)$"
)


def is_safe_device_path(device_path: str) -> bool:
    return bool(SAFE_DEVICE_RE.match(device_path))


def check_tool_available(name: str) -> bool:
    if name == "smartctl":
        return find_smartctl_binary() is not None
    return shutil.which(name) is not None


def find_smartctl_binary() -> Optional[str]:
    """Locate smartctl.exe in PATH or standard Windows smartmontools / WinGet paths."""
    found = shutil.which("smartctl")
    if found:
        return found
    candidates = [
        r"C:\Program Files\smartmontools\bin\smartctl.exe",
        r"C:\Program Files (x86)\smartmontools\bin\smartctl.exe",
        os.path.join(os.getenv("LOCALAPPDATA", ""), "Microsoft", "WinGet", "Links", "smartctl.exe"),
    ]
    for path in candidates:
        if path and os.path.isfile(path):
            return path
    return None


def _run_safe_cmd(args: List[str], timeout: int = 15) -> Tuple[int, str, str]:
    """Run a subprocess safely without shell interpolation and without flashing a console window on Windows."""
    try:
        creationflags = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW
        proc = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,
            creationflags=creationflags,
        )
        return proc.returncode, proc.stdout, proc.stderr
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as exc:
        return -1, "", str(exc)


def _infer_vendor(model: str, explicit_vendor: Optional[str] = None) -> str:
    if explicit_vendor and explicit_vendor.strip() and explicit_vendor.strip().lower() not in ("unknown", "ata"):
        return explicit_vendor.strip()
    m = model.upper()
    vendors = [
        ("SAMSUNG", "Samsung"),
        ("WDC", "Western Digital"),
        ("WD ", "Western Digital"),
        ("WESTERN DIGITAL", "Western Digital"),
        ("KINGSTON", "Kingston"),
        ("SEAGATE", "Seagate"),
        ("CRUCIAL", "Crucial / Micron"),
        ("MICRON", "Micron"),
        ("TOSHIBA", "Toshiba"),
        ("SANDISK", "SanDisk"),
        ("INTEL", "Intel"),
        ("SABRENT", "Sabrent"),
        ("SK HYNIX", "SK hynix"),
        ("KIOXIA", "Kioxia"),
        ("ADATA", "ADATA"),
        ("CORSAIR", "Corsair"),
        ("LEXAR", "Lexar"),
        ("HGST", "HGST"),
    ]
    for token, name in vendors:
        if m.startswith(token) or token in m:
            return name
    if m.startswith("ST"):
        return "Seagate"
    if m.startswith("CT"):
        return "Crucial / Micron"
    return model.split()[0] if model.split() else "Sconosciuto"


def parse_smartctl_json(
    data: Dict[str, Any],
    device_path: str,
    partitions: Optional[List[PartitionInfo]] = None,
    drive_type_hint: Optional[DriveType] = None,
    interface_hint: Optional[str] = None,
    capacity_hint: int = 0,
) -> DriveInfo:
    """Parse JSON output of `smartctl -a -j` into a DriveInfo model."""
    model = data.get("model_name") or data.get("scsi_model_name") or "Dispositivo Storage"
    serial = data.get("serial_number") or "N/A"
    firmware = data.get("firmware_version") or "N/A"
    vendor = _infer_vendor(model, data.get("model_family") or data.get("scsi_vendor"))

    capacity_bytes = int((data.get("user_capacity") or {}).get("bytes") or capacity_hint or 0)
    rpm_raw = data.get("rotation_rate")
    rpm = int(rpm_raw) if isinstance(rpm_raw, int) and rpm_raw > 0 else None

    proto = (data.get("device") or {}).get("protocol", "").upper()
    sata_ver = (data.get("sata_version") or {}).get("string")
    if proto == "NVME" or "nvme" in device_path.lower():
        drive_type = DriveType.NVME
        interface = interface_hint or "PCIe NVMe"
    elif drive_type_hint:
        drive_type = drive_type_hint
        interface = interface_hint or sata_ver or proto or "SATA 3.0"
    elif rpm is not None and rpm > 0:
        drive_type = DriveType.HDD
        interface = sata_ver or "SATA 3.0"
    else:
        drive_type = DriveType.SSD_SATA
        interface = sata_ver or "SATA 3.0"

    smart_passed = bool((data.get("smart_status") or {}).get("passed", True))
    temp_c = (data.get("temperature") or {}).get("current")
    power_on_hours = int((data.get("power_on_time") or {}).get("hours") or 0)
    power_cycles = int(data.get("power_cycle_count") or 0)

    attrs: List[SmartAttribute] = []
    reallocated = 0
    pending = 0
    offline_uncorr = 0
    udma_crc = 0
    media_errors = 0
    wear_percent: Optional[int] = None
    tbw_tb: Optional[float] = None
    tbr_tb: Optional[float] = None

    # ATA SMART Attributes
    ata_table = (data.get("ata_smart_attributes") or {}).get("table") or []
    for item in ata_table:
        attr_id = int(item.get("id", 0))
        name = str(item.get("name", f"Attr_{attr_id}"))
        val = int(item.get("value", 100))
        worst = int(item.get("worst", 100))
        thresh = int(item.get("thresh", 0))
        raw_obj = item.get("raw") or {}
        raw_val = int(raw_obj.get("value", 0))
        raw_str = str(raw_obj.get("string", raw_val))

        status = "OK"
        if thresh > 0 and val <= thresh:
            status = "CRITICAL"
        elif name in ("Reallocated_Sector_Ct", "Current_Pending_Sector", "Offline_Uncorrectable") and raw_val > 0:
            status = "CRITICAL" if raw_val >= 10 else "WARNING"
        elif name == "UDMA_CRC_Error_Count" and raw_val > 0:
            status = "WARNING"

        if name == "Reallocated_Sector_Ct":
            reallocated = raw_val
        elif name == "Current_Pending_Sector":
            pending = raw_val
        elif name == "Offline_Uncorrectable":
            offline_uncorr = raw_val
        elif name == "UDMA_CRC_Error_Count":
            udma_crc = raw_val
        elif name in ("Wear_Leveling_Count", "Media_Wearout_Indicator", "SSD_Life_Left"):
            wear_percent = max(0, min(100, 100 - val))
        elif name == "Power_On_Hours" and power_on_hours == 0:
            power_on_hours = raw_val
        elif name == "Power_Cycle_Count" and power_cycles == 0:
            power_cycles = raw_val
        elif name in ("Total_LBAs_Written", "Host_Writes_32MiB"):
            tbw_tb = round((raw_val * 512) / (1024**4), 2) if name == "Total_LBAs_Written" else round((raw_val * 32) / (1024**2), 2)
        elif name == "Total_LBAs_Read":
            tbr_tb = round((raw_val * 512) / (1024**4), 2)

        attrs.append(
            SmartAttribute(
                id=attr_id,
                name=name,
                value=val,
                worst=worst,
                threshold=thresh,
                raw_value=raw_val,
                raw_string=raw_str,
                status=status,
                description_it=SMART_ATTRIBUTE_DESCRIPTIONS_IT.get(name),
            )
        )

    # NVMe SMART Health Log
    nvme_log = data.get("nvme_smart_health_information_log")
    if isinstance(nvme_log, dict):
        if temp_c is None and "temperature" in nvme_log:
            temp_c = int(nvme_log["temperature"])
        if "percentage_used" in nvme_log:
            wear_percent = max(0, min(100, int(nvme_log["percentage_used"])))
        if "power_on_hours" in nvme_log and power_on_hours == 0:
            power_on_hours = int(nvme_log["power_on_hours"])
        if "power_cycles" in nvme_log and power_cycles == 0:
            power_cycles = int(nvme_log["power_cycles"])
        media_errors = int(nvme_log.get("media_errors", 0))
        if "data_units_written" in nvme_log:
            # 1 data unit = 1000 * 512 bytes = 512,000 bytes
            tbw_tb = round((int(nvme_log["data_units_written"]) * 512_000) / (1024**4), 2)
        if "data_units_read" in nvme_log:
            tbr_tb = round((int(nvme_log["data_units_read"]) * 512_000) / (1024**4), 2)

        nvme_attr_map = [
            (1, "Critical_Warning", nvme_log.get("critical_warning", 0), 0),
            (2, "Temperature_Celsius", temp_c or 0, 75),
            (3, "Available_Spare", nvme_log.get("available_spare", 100), nvme_log.get("available_spare_threshold", 10)),
            (4, "Percentage_Used", wear_percent or 0, 100),
            (5, "Power_Cycle_Count", power_cycles, 0),
            (6, "Power_On_Hours", power_on_hours, 0),
            (7, "Unsafe_Shutdowns", nvme_log.get("unsafe_shutdowns", 0), 0),
            (8, "Media_and_Data_Integrity_Errors", media_errors, 0),
        ]
        for idx, name, raw_v, thresh_v in nvme_attr_map:
            raw_int = int(raw_v or 0)
            st = "OK"
            if name == "Media_and_Data_Integrity_Errors" and raw_int > 0:
                st = "CRITICAL"
            elif name == "Critical_Warning" and raw_int > 0:
                st = "CRITICAL"
            elif name == "Percentage_Used" and raw_int >= 80:
                st = "WARNING" if raw_int < 95 else "CRITICAL"
            attrs.append(
                SmartAttribute(
                    id=idx,
                    name=name,
                    value=max(0, 100 - raw_int) if name == "Percentage_Used" else 100,
                    worst=100,
                    threshold=int(thresh_v or 0),
                    raw_value=raw_int,
                    raw_string=str(raw_int),
                    status=st,
                    description_it=SMART_ATTRIBUTE_DESCRIPTIONS_IT.get(name),
                )
            )

    parts = partitions or []
    used_bytes = sum(p.used_bytes for p in parts)
    free_bytes = max(0, capacity_bytes - used_bytes) if capacity_bytes else sum(p.free_bytes for p in parts)

    safe_id = re.sub(r"[^a-zA-Z0-9_-]", "_", device_path.strip("/\\")).lower()
    return DriveInfo(
        id=f"local_{safe_id}",
        device_path=device_path,
        vendor=vendor,
        model=model.strip(),
        serial=serial.strip(),
        firmware=firmware.strip(),
        drive_type=drive_type,
        interface=interface,
        rpm=rpm,
        capacity_bytes=capacity_bytes,
        used_bytes=used_bytes,
        free_bytes=free_bytes,
        temperature_c=int(temp_c) if temp_c is not None else None,
        power_on_hours=power_on_hours,
        power_cycle_count=power_cycles,
        wear_percent=wear_percent,
        tbw_tb=tbw_tb,
        tbr_tb=tbr_tb,
        smart_passed=smart_passed,
        reallocated_sectors=reallocated,
        pending_sectors=pending,
        offline_uncorrectable=offline_uncorr,
        udma_crc_errors=udma_crc,
        media_errors=media_errors,
        partitions=parts,
        smart_attributes=attrs,
        last_scan_at=datetime.utcnow().isoformat() + "Z",
        is_mock=False,
    )


def _parse_wmi_ata_smart_bytes(vendor_specific: List[int]) -> Dict[str, Any]:
    """Parse raw 512-byte VendorSpecific ATA SMART buffer from Windows WMI MSStorageDriver_ATAPISmartData."""
    result: Dict[str, Any] = {"attrs": []}
    if not vendor_specific or len(vendor_specific) < 362:
        return result

    id_to_name = {
        1: "Raw_Read_Error_Rate",
        5: "Reallocated_Sector_Ct",
        9: "Power_On_Hours",
        12: "Power_Cycle_Count",
        177: "Wear_Leveling_Count",
        187: "Reported_Uncorrect",
        190: "Airflow_Temperature_Cel",
        194: "Temperature_Celsius",
        196: "Reallocated_Event_Count",
        197: "Current_Pending_Sector",
        198: "Offline_Uncorrectable",
        199: "UDMA_CRC_Error_Count",
        202: "Media_Wearout_Indicator",
        231: "SSD_Life_Left",
        233: "Media_Wearout_Indicator",
        241: "Total_LBAs_Written",
        242: "Total_LBAs_Read",
    }

    attrs: List[SmartAttribute] = []
    # 30 attribute entries starting at offset 2, each 12 bytes
    for offset in range(2, 362, 12):
        attr_id = int(vendor_specific[offset])
        if attr_id == 0:
            continue
        val = int(vendor_specific[offset + 3])
        worst = int(vendor_specific[offset + 4])
        raw_bytes = vendor_specific[offset + 5 : offset + 11]
        raw_val = 0
        for idx, b in enumerate(raw_bytes):
            raw_val |= int(b) << (8 * idx)

        name = id_to_name.get(attr_id, f"SMART_Attr_{attr_id}")
        raw_str = str(raw_val)
        status = "OK"

        if attr_id in (194, 190):
            temp_c = raw_val & 0xFF
            if 5 <= temp_c <= 110:
                if "temperature_c" not in result or attr_id == 194:
                    result["temperature_c"] = temp_c
                raw_str = f"{temp_c}°C"
        elif attr_id == 9:
            # Lower 32 bits usually hold hours
            hrs = raw_val & 0xFFFFFFFF
            if hrs < 500_000:
                result["power_on_hours"] = hrs
                raw_str = str(hrs)
        elif attr_id == 12:
            result["power_cycle_count"] = raw_val & 0xFFFFFFFF
            raw_str = str(result["power_cycle_count"])
        elif attr_id == 5:
            cnt = raw_val & 0xFFFFFFFF
            result["reallocated_sectors"] = cnt
            if cnt > 0:
                status = "CRITICAL" if cnt >= 10 else "WARNING"
        elif attr_id == 197:
            cnt = raw_val & 0xFFFFFFFF
            result["pending_sectors"] = cnt
            if cnt > 0:
                status = "CRITICAL" if cnt >= 5 else "WARNING"
        elif attr_id == 198:
            cnt = raw_val & 0xFFFFFFFF
            result["offline_uncorrectable"] = cnt
            if cnt > 0:
                status = "CRITICAL"
        elif attr_id == 199:
            cnt = raw_val & 0xFFFFFFFF
            result["udma_crc_errors"] = cnt
            if cnt > 0:
                status = "WARNING"
        elif attr_id in (177, 202, 231, 233):
            if 0 <= val <= 100:
                result["wear_percent"] = max(0, min(100, 100 - val))

        attrs.append(
            SmartAttribute(
                id=attr_id,
                name=name,
                value=val,
                worst=worst,
                threshold=0,
                raw_value=raw_val,
                raw_string=raw_str,
                status=status,
                description_it=SMART_ATTRIBUTE_DESCRIPTIONS_IT.get(name),
            )
        )

    result["attrs"] = attrs
    return result


def _scan_windows_drives(settings: Optional[AlertSettings] = None) -> List[DriveInfo]:
    """Scan local Windows physical disks via PowerShell CIM + StorageReliabilityCounter + WMI SMART + optional smartctl + mapped network/NAS drives."""
    ps_script = (
        "$disks = Get-PhysicalDisk | ForEach-Object {"
        "  $rc = $_ | Get-StorageReliabilityCounter -ErrorAction SilentlyContinue;"
        "  [PSCustomObject]@{"
        "    DeviceId=$_.DeviceId;FriendlyName=$_.FriendlyName;SerialNumber=$_.SerialNumber;"
        "    FirmwareVersion=$_.FirmwareVersion;MediaType=$_.MediaType;BusType=$_.BusType;"
        "    Size=$_.Size;HealthStatus=$_.HealthStatus;SpindleSpeed=$_.SpindleSpeed;"
        "    Temp=$rc.Temperature;TempMax=$rc.TemperatureMax;Hours=$rc.PowerOnHours;"
        "    Wear=$rc.Wear;ReadErrUnc=$rc.ReadErrorsUncorrected;WriteErr=$rc.WriteErrorsTotal;"
        "    StartStop=$rc.StartStopCycleCount"
        "  }"
        "};"
        "$parts = Get-Partition -ErrorAction SilentlyContinue | ForEach-Object {"
        "  $v = if ($_.DriveLetter) { Get-Volume -DriveLetter $_.DriveLetter -ErrorAction SilentlyContinue } else { $null };"
        "  [PSCustomObject]@{"
        "    DiskNumber=$_.DiskNumber;PartitionNumber=$_.PartitionNumber;DriveLetter=$_.DriveLetter;"
        "    PartType=$_.Type;PartSize=$_.Size;FileSystem=$v.FileSystem;VolSize=$v.Size;VolFree=$v.SizeRemaining"
        "  }"
        "};"
        "$wmiSmart = @();"
        "try {"
        "  $wmiSmart = Get-CimInstance -Namespace root\\wmi -ClassName MSStorageDriver_ATAPISmartData -ErrorAction Stop | ForEach-Object {"
        "    [PSCustomObject]@{InstanceName=$_.InstanceName;VendorSpecific=@($_.VendorSpecific)}"
        "  }"
        "} catch {};"
        "$net = @(Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=4' -ErrorAction SilentlyContinue | "
        "  Select-Object DeviceID,ProviderName,VolumeName,Size,FreeSpace,FileSystem);"
        "if ($net.Count -eq 0) {"
        "  $net = @(Get-ChildItem 'HKCU:\\Network' -ErrorAction SilentlyContinue | ForEach-Object {"
        "    $p = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue;"
        "    if ($p.RemotePath) {"
        "      [PSCustomObject]@{DeviceID=($_.PSChildName + ':');ProviderName=$p.RemotePath;VolumeName=($p.RemotePath -split '\\\\')[-1];Size=0;FreeSpace=0;FileSystem='SMB'}"
        "    }"
        "  });"
        "};"
        "[PSCustomObject]@{disks=@($disks);partitions=@($parts);wmi_smart=@($wmiSmart);network=@($net)} | ConvertTo-Json -Depth 4"
    )
    rc, out, _ = _run_safe_cmd(["powershell", "-NoProfile", "-Command", ps_script], timeout=25)
    if rc != 0 or not out.strip():
        return []

    try:
        payload = json.loads(out)
    except json.JSONDecodeError:
        return []

    raw_disks = payload.get("disks") or []
    if isinstance(raw_disks, dict):
        raw_disks = [raw_disks]
    raw_parts = payload.get("partitions") or []
    if isinstance(raw_parts, dict):
        raw_parts = [raw_parts]
    raw_wmi_smart = payload.get("wmi_smart") or []
    if isinstance(raw_wmi_smart, dict):
        raw_wmi_smart = [raw_wmi_smart]
    raw_net = payload.get("network") or []
    if isinstance(raw_net, dict):
        raw_net = [raw_net]

    vols_by_disk: Dict[str, List[PartitionInfo]] = {}
    for p in raw_parts:
        dn = str(p.get("DiskNumber", ""))
        letter = p.get("DriveLetter")
        # PowerShell ConvertTo-Json can serialize char DriveLetter as int code or string
        if isinstance(letter, int) and 65 <= letter <= 90:
            letter = chr(letter)
        letter_str = str(letter).strip() if letter and str(letter).strip() not in ("0", "\x00", "") else ""

        if letter_str and len(letter_str) == 1 and letter_str.isalpha():
            total_b = int(p.get("VolSize") or p.get("PartSize") or 0)
            free_b = int(p.get("VolFree") or 0)
            used_b = max(0, total_b - free_b)
            pct = round((used_b / total_b) * 100, 1) if total_b > 0 else 0.0
            vols_by_disk.setdefault(dn, []).append(
                PartitionInfo(
                    name=f"{letter_str.upper()}:\\",
                    mountpoint=f"{letter_str.upper()}:\\",
                    fstype=str(p.get("FileSystem") or "NTFS"),
                    total_bytes=total_b,
                    used_bytes=used_b,
                    free_bytes=free_b,
                    used_percent=pct,
                )
            )
        else:
            part_size = int(p.get("PartSize") or 0)
            part_type = str(p.get("PartType") or "Partition").strip()
            # Include meaningful non-Windows / Linux / Recovery partitions (> 50 MB)
            if part_size > 50 * 1024 * 1024:
                fs_label = "LINUX / NON-WIN" if part_type.lower() == "unknown" else part_type.upper()
                vols_by_disk.setdefault(dn, []).append(
                    PartitionInfo(
                        name=f"Partizione #{p.get('PartitionNumber', '?')}",
                        mountpoint="Non montata su Windows",
                        fstype=fs_label,
                        total_bytes=part_size,
                        used_bytes=part_size,
                        free_bytes=0,
                        used_percent=100.0,
                    )
                )

    # Map WMI ATA SMART entries by model substring match
    parsed_wmi_list = [
        (str(w.get("InstanceName") or "").upper(), _parse_wmi_ata_smart_bytes(w.get("VendorSpecific") or []))
        for w in raw_wmi_smart
    ]

    smartctl_bin = find_smartctl_binary()
    drives: List[DriveInfo] = []

    for dk in raw_disks:
        dev_id = str(dk.get("DeviceId", "0"))
        win_path = f"\\\\.\\PhysicalDrive{dev_id}"
        smart_path = f"/dev/pd{dev_id}"
        model = str(dk.get("FriendlyName") or f"PhysicalDrive {dev_id}").strip()
        serial = str(dk.get("SerialNumber") or "N/A").strip()
        firmware = str(dk.get("FirmwareVersion") or "N/A").strip()
        cap_bytes = int(dk.get("Size") or 0)
        bus = str(dk.get("BusType") or "").upper()
        media = str(dk.get("MediaType") or "").upper()
        spindle = dk.get("SpindleSpeed")
        rpm = int(spindle) if isinstance(spindle, int) and 100 < spindle < 25000 else None

        if "NVME" in bus:
            dtype = DriveType.NVME
            iface = "PCIe NVMe"
        elif "USB" in bus:
            dtype = DriveType.USB
            iface = "USB 3.x"
        elif "SSD" in media:
            dtype = DriveType.SSD_SATA
            iface = f"{bus or 'SATA'} 3.0"
        else:
            dtype = DriveType.HDD
            iface = f"{bus or 'SATA'} 3.0"

        parts = vols_by_disk.get(dev_id, [])

        if smartctl_bin:
            _, smart_out, _ = _run_safe_cmd([smartctl_bin, "-a", "-j", smart_path])
            if smart_out.strip():
                try:
                    smart_json = json.loads(smart_out)
                    if smart_json.get("model_name") or smart_json.get("ata_smart_attributes") or smart_json.get("nvme_smart_health_information_log"):
                        d = parse_smartctl_json(
                            smart_json,
                            device_path=win_path,
                            partitions=parts,
                            drive_type_hint=dtype,
                            interface_hint=iface,
                            capacity_hint=cap_bytes,
                        )
                        d.smart_available = True
                        drives.append(evaluate_drive(d, settings))
                        continue
                except json.JSONDecodeError:
                    pass

        # Extract native Windows StorageReliabilityCounter metrics (available when run as Admin)
        temp_c = int(dk["Temp"]) if isinstance(dk.get("Temp"), (int, float)) and 5 <= dk["Temp"] <= 110 else None
        temp_max = int(dk["TempMax"]) if isinstance(dk.get("TempMax"), (int, float)) and 5 <= dk["TempMax"] <= 120 else None
        hours = int(dk["Hours"]) if isinstance(dk.get("Hours"), (int, float)) and dk["Hours"] > 0 else 0
        wear = int(dk["Wear"]) if isinstance(dk.get("Wear"), (int, float)) and 0 <= dk["Wear"] <= 100 else None
        cycles = int(dk["StartStop"]) if isinstance(dk.get("StartStop"), (int, float)) and dk["StartStop"] > 0 else 0
        read_err_unc = int(dk["ReadErrUnc"]) if isinstance(dk.get("ReadErrUnc"), (int, float)) and dk["ReadErrUnc"] > 0 else 0

        # Enrich from WMI MSStorageDriver_ATAPISmartData if matched
        wmi_match: Dict[str, Any] = {}
        model_tokens = [t for t in re.split(r"[^A-Z0-9]+", model.upper()) if len(t) >= 4]
        for inst_name, parsed in parsed_wmi_list:
            if any(tok in inst_name for tok in model_tokens):
                wmi_match = parsed
                break

        if temp_c is None and "temperature_c" in wmi_match:
            temp_c = wmi_match["temperature_c"]
        if hours == 0 and "power_on_hours" in wmi_match:
            hours = wmi_match["power_on_hours"]
        if cycles == 0 and "power_cycle_count" in wmi_match:
            cycles = wmi_match["power_cycle_count"]
        if wear is None and "wear_percent" in wmi_match:
            wear = wmi_match["wear_percent"]

        realloc = int(wmi_match.get("reallocated_sectors", 0))
        pending = int(wmi_match.get("pending_sectors", 0))
        offline_unc = int(wmi_match.get("offline_uncorrectable", 0)) + read_err_unc
        udma_crc = int(wmi_match.get("udma_crc_errors", 0))
        smart_attrs = wmi_match.get("attrs") or []

        smart_ok_data = any(x is not None for x in (temp_c, wear)) or hours > 0 or len(smart_attrs) > 0

        used_b = min(cap_bytes, sum(p.used_bytes for p in parts)) if cap_bytes else sum(p.used_bytes for p in parts)
        healthy = str(dk.get("HealthStatus", "Healthy")).lower() == "healthy"
        d = DriveInfo(
            id=f"local_physicaldrive{dev_id}",
            device_path=win_path,
            vendor=_infer_vendor(model),
            model=model,
            serial=serial,
            firmware=firmware,
            drive_type=dtype,
            interface=iface,
            rpm=rpm,
            capacity_bytes=cap_bytes,
            used_bytes=used_b,
            free_bytes=max(0, cap_bytes - used_b),
            temperature_c=temp_c,
            temp_max_c=temp_max,
            power_on_hours=hours,
            power_cycle_count=cycles,
            wear_percent=wear,
            reallocated_sectors=realloc,
            pending_sectors=pending,
            offline_uncorrectable=offline_unc,
            udma_crc_errors=udma_crc,
            smart_available=smart_ok_data,
            smart_passed=healthy,
            partitions=parts,
            smart_attributes=smart_attrs,
            is_mock=False,
        )
        drives.append(evaluate_drive(d, settings))

    # Append Windows Mapped Network Drives (e.g., ZimaOS / NAS SMB shares)
    zima_hosts = set()
    for n in raw_net:
        prov = str(n.get("ProviderName") or "")
        vol = str(n.get("VolumeName") or "")
        if "zimaos" in prov.lower() or "zimaos" in vol.lower():
            host = prov.strip("\\").split("\\")[0] if prov.startswith("\\\\") else ""
            if host:
                zima_hosts.add(host)

    for n in raw_net:
        dev_id = str(n.get("DeviceID") or "").strip()
        if not dev_id:
            continue
        provider = str(n.get("ProviderName") or dev_id).strip()
        vol_name = str(n.get("VolumeName") or "").strip()
        total_b = int(n.get("Size") or 0)
        free_b = int(n.get("FreeSpace") or 0)
        used_b = max(0, total_b - free_b)
        pct = round((used_b / total_b) * 100, 1) if total_b > 0 else 0.0
        host = provider.strip("\\").split("\\")[0] if provider.startswith("\\\\") else "Rete LAN"
        share_name = provider.strip("\\").split("\\")[-1] if "\\" in provider else (vol_name or dev_id)
        is_zima = host in zima_hosts or "zimaos" in provider.lower() or "zimaos" in vol_name.lower()
        vendor_label = f"ZimaOS ({host})" if is_zima else f"NAS / SMB ({host})"
        model_label = f"{share_name} ({dev_id})"
        letter_clean = re.sub(r"[^a-zA-Z0-9]", "", dev_id).lower()

        part = PartitionInfo(
            name=f"{dev_id}\\",
            mountpoint=provider,
            fstype=str(n.get("FileSystem") or "SMB/Network"),
            total_bytes=total_b,
            used_bytes=used_b,
            free_bytes=free_b,
            used_percent=pct,
        )
        net_drive = DriveInfo(
            id=f"local_net_{letter_clean}",
            node_id="local",
            node_name=f"Rete ({host})",
            device_path=provider,
            vendor=vendor_label,
            model=model_label,
            serial=f"SMB-{host}-{share_name}",
            firmware="SMB / Rete",
            drive_type=DriveType.NETWORK,
            interface="Rete LAN (SMB)",
            rpm=None,
            capacity_bytes=total_b,
            used_bytes=used_b,
            free_bytes=free_b,
            smart_available=False,
            smart_passed=total_b > 0,
            partitions=[part],
            is_mock=False,
        )
        drives.append(evaluate_drive(net_drive, settings))

    return drives


def scan_real_hardware(settings: Optional[AlertSettings] = None) -> List[DriveInfo]:
    """Detect and scan real local drives on Windows 11."""
    if platform.system().lower() != "windows":
        return []
    return _scan_windows_drives(settings)
