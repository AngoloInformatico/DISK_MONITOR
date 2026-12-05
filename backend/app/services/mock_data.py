"""Realistic Demo / Mock Mode data generator for Disk Monitor.

Provides 5 diverse storage devices (healthy NVMe, aging SATA SSD, warning HDD with pending/reallocated sectors,
critical failing HDD, and USB drive with UDMA CRC cable errors) plus 30-day historical telemetry.
"""
from __future__ import annotations

import math
import random
from datetime import datetime, timedelta
from typing import List, Optional

from ..models import AlertSettings, DriveInfo, DriveType, HistoryPoint, PartitionInfo, SmartAttribute
from .advisor import evaluate_drive
from .glossary import SMART_ATTRIBUTE_DESCRIPTIONS_IT


def _attr(
    attr_id: int,
    name: str,
    value: int,
    worst: int,
    threshold: int,
    raw_value: int,
    status: str = "OK",
    raw_string: Optional[str] = None,
) -> SmartAttribute:
    return SmartAttribute(
        id=attr_id,
        name=name,
        value=value,
        worst=worst,
        threshold=threshold,
        raw_value=raw_value,
        raw_string=raw_string if raw_string is not None else str(raw_value),
        status=status,
        description_it=SMART_ATTRIBUTE_DESCRIPTIONS_IT.get(name),
    )


def generate_mock_drives(settings: Optional[AlertSettings] = None) -> List[DriveInfo]:
    """Return 5 realistic mock drives covering every health level and diagnostic scenario."""
    # Small live thermal jitter (+/- 1 C) so refreshes feel alive
    jitter = lambda base: base + random.choice([-1, 0, 0, 1])
    now = datetime.utcnow().isoformat() + "Z"

    drives = [
        # 1. OTTIMO - Samsung 990 PRO 2TB NVMe
        DriveInfo(
            id="demo_nvme0n1",
            node_id="local",
            node_name="Locale (Questo PC/Server)",
            device_path="/dev/nvme0n1",
            vendor="Samsung",
            model="Samsung SSD 990 PRO 2TB",
            serial="S73WNJ0W418294A",
            firmware="4B2QJXD7",
            drive_type=DriveType.NVME,
            interface="PCIe Gen4 x4",
            rpm=None,
            capacity_bytes=2_000_398_934_016,
            used_bytes=912_450_000_000,
            free_bytes=1_087_948_934_016,
            temperature_c=jitter(39),
            temp_min_c=31,
            temp_max_c=52,
            power_on_hours=4120,
            power_cycle_count=184,
            wear_percent=3,
            tbw_tb=41.2,
            tbr_tb=68.7,
            smart_passed=True,
            reallocated_sectors=0,
            pending_sectors=0,
            offline_uncorrectable=0,
            udma_crc_errors=0,
            media_errors=0,
            partitions=[
                PartitionInfo(
                    name="/dev/nvme0n1p1",
                    mountpoint="/boot/efi",
                    fstype="vfat",
                    total_bytes=536_870_912,
                    used_bytes=78_000_000,
                    free_bytes=458_870_912,
                    used_percent=14.5,
                ),
                PartitionInfo(
                    name="/dev/nvme0n1p2",
                    mountpoint="/",
                    fstype="ext4",
                    total_bytes=1_999_860_000_000,
                    used_bytes=912_372_000_000,
                    free_bytes=1_087_488_000_000,
                    used_percent=45.6,
                ),
            ],
            smart_attributes=[
                _attr(1, "Critical_Warning", 100, 100, 0, 0),
                _attr(2, "Temperature_Celsius", 61, 48, 75, 39, raw_string="39°C"),
                _attr(3, "Available_Spare", 100, 100, 10, 100, raw_string="100%"),
                _attr(4, "Percentage_Used", 97, 97, 100, 3, raw_string="3%"),
                _attr(5, "Power_Cycle_Count", 100, 100, 0, 184),
                _attr(6, "Power_On_Hours", 100, 100, 0, 4120),
                _attr(7, "Unsafe_Shutdowns", 100, 100, 0, 4),
                _attr(8, "Media_and_Data_Integrity_Errors", 100, 100, 0, 0),
            ],
            last_scan_at=now,
            is_mock=True,
        ),
        # 2. ATTENZIONE - Crucial MX500 1TB SSD SATA
        DriveInfo(
            id="demo_sda",
            node_id="local",
            node_name="Locale (Questo PC/Server)",
            device_path="/dev/sda",
            vendor="Crucial / Micron",
            model="Crucial CT1000MX500SSD1",
            serial="2219E634A91B",
            firmware="M3CR045",
            drive_type=DriveType.SSD_SATA,
            interface="SATA 3.0 (6 Gbps)",
            rpm=None,
            capacity_bytes=1_000_204_886_016,
            used_bytes=745_000_000_000,
            free_bytes=255_204_886_016,
            temperature_c=jitter(43),
            temp_min_c=29,
            temp_max_c=51,
            power_on_hours=18420,
            power_cycle_count=612,
            wear_percent=22,
            tbw_tb=198.4,
            tbr_tb=264.1,
            smart_passed=True,
            reallocated_sectors=0,
            pending_sectors=0,
            offline_uncorrectable=0,
            udma_crc_errors=0,
            media_errors=0,
            partitions=[
                PartitionInfo(
                    name="/dev/sda1",
                    mountpoint="/mnt/progetti",
                    fstype="ext4",
                    total_bytes=1_000_204_886_016,
                    used_bytes=745_000_000_000,
                    free_bytes=255_204_886_016,
                    used_percent=74.5,
                )
            ],
            smart_attributes=[
                _attr(1, "Raw_Read_Error_Rate", 100, 100, 0, 0),
                _attr(5, "Reallocated_Sector_Ct", 100, 100, 10, 0),
                _attr(9, "Power_On_Hours", 100, 100, 0, 18420),
                _attr(12, "Power_Cycle_Count", 100, 100, 0, 612),
                _attr(194, "Temperature_Celsius", 57, 49, 0, 43, raw_string="43°C"),
                _attr(197, "Current_Pending_Sector", 100, 100, 0, 0),
                _attr(198, "Offline_Uncorrectable", 100, 100, 0, 0),
                _attr(199, "UDMA_CRC_Error_Count", 100, 100, 0, 0),
                _attr(202, "Media_Wearout_Indicator", 78, 78, 1, 22, status="WARNING", raw_string="22% usato"),
                _attr(246, "Total_LBAs_Written", 100, 100, 0, 426_050_000_000, raw_string="198.4 TB"),
            ],
            last_scan_at=now,
            is_mock=True,
        ),
        # 3. PERICOLO - WD Red Plus 4TB HDD (Pending & Reallocated Sectors + Warm Temp)
        DriveInfo(
            id="demo_sdb",
            node_id="local",
            node_name="Locale (Questo PC/Server)",
            device_path="/dev/sdb",
            vendor="Western Digital",
            model="WDC WD40EFZX-68AWUN0 (Red Plus)",
            serial="WD-WX42D91K7821",
            firmware="81.00A81",
            drive_type=DriveType.HDD,
            interface="SATA 3.0 (6 Gbps)",
            rpm=5400,
            capacity_bytes=4_000_787_030_016,
            used_bytes=3_180_000_000_000,
            free_bytes=820_787_030_016,
            temperature_c=jitter(51),
            temp_min_c=33,
            temp_max_c=54,
            power_on_hours=31450,
            power_cycle_count=428,
            wear_percent=None,
            smart_passed=True,
            reallocated_sectors=4,
            pending_sectors=8,
            offline_uncorrectable=0,
            udma_crc_errors=0,
            media_errors=0,
            partitions=[
                PartitionInfo(
                    name="/dev/sdb1",
                    mountpoint="/mnt/archivio_nas",
                    fstype="xfs",
                    total_bytes=4_000_787_030_016,
                    used_bytes=3_180_000_000_000,
                    free_bytes=820_787_030_016,
                    used_percent=79.5,
                )
            ],
            smart_attributes=[
                _attr(1, "Raw_Read_Error_Rate", 196, 192, 51, 142),
                _attr(3, "Spin_Up_Time", 174, 171, 21, 6283),
                _attr(4, "Start_Stop_Count", 99, 99, 0, 1290),
                _attr(5, "Reallocated_Sector_Ct", 198, 198, 140, 4, status="WARNING"),
                _attr(7, "Seek_Error_Rate", 200, 200, 0, 0),
                _attr(9, "Power_On_Hours", 57, 57, 0, 31450),
                _attr(10, "Spin_Retry_Count", 100, 100, 0, 0),
                _attr(12, "Power_Cycle_Count", 100, 100, 0, 428),
                _attr(194, "Temperature_Celsius", 99, 96, 0, 51, status="WARNING", raw_string="51°C"),
                _attr(196, "Reallocated_Event_Count", 196, 196, 0, 4, status="WARNING"),
                _attr(197, "Current_Pending_Sector", 198, 198, 0, 8, status="CRITICAL"),
                _attr(198, "Offline_Uncorrectable", 200, 200, 0, 0),
                _attr(199, "UDMA_CRC_Error_Count", 200, 200, 0, 0),
            ],
            last_scan_at=now,
            is_mock=True,
        ),
        # 4. CRITICO - Seagate Barracuda 2TB HDD (SMART FAIL)
        DriveInfo(
            id="demo_sdc",
            node_id="local",
            node_name="Locale (Questo PC/Server)",
            device_path="/dev/sdc",
            vendor="Seagate",
            model="ST2000DM008-2FR102 (BarraCuda)",
            serial="ZFL49K2P",
            firmware="0001",
            drive_type=DriveType.HDD,
            interface="SATA 3.0 (6 Gbps)",
            rpm=7200,
            capacity_bytes=2_000_398_934_016,
            used_bytes=1_540_000_000_000,
            free_bytes=460_398_934_016,
            temperature_c=jitter(57),
            temp_min_c=36,
            temp_max_c=61,
            power_on_hours=44820,
            power_cycle_count=1842,
            wear_percent=None,
            smart_passed=False,
            reallocated_sectors=42,
            pending_sectors=18,
            offline_uncorrectable=12,
            udma_crc_errors=2,
            media_errors=0,
            partitions=[
                PartitionInfo(
                    name="/dev/sdc1",
                    mountpoint="/mnt/backup_old",
                    fstype="ntfs",
                    total_bytes=2_000_398_934_016,
                    used_bytes=1_540_000_000_000,
                    free_bytes=460_398_934_016,
                    used_percent=77.0,
                )
            ],
            smart_attributes=[
                _attr(1, "Raw_Read_Error_Rate", 62, 54, 44, 18940212, status="WARNING"),
                _attr(3, "Spin_Up_Time", 94, 92, 0, 0),
                _attr(5, "Reallocated_Sector_Ct", 78, 78, 10, 42, status="CRITICAL"),
                _attr(9, "Power_On_Hours", 49, 49, 0, 44820),
                _attr(10, "Spin_Retry_Count", 100, 100, 97, 2, status="WARNING"),
                _attr(12, "Power_Cycle_Count", 99, 99, 20, 1842),
                _attr(187, "Reported_Uncorrect", 72, 72, 0, 28, status="CRITICAL"),
                _attr(194, "Temperature_Celsius", 57, 61, 0, 57, status="CRITICAL", raw_string="57°C"),
                _attr(197, "Current_Pending_Sector", 88, 88, 0, 18, status="CRITICAL"),
                _attr(198, "Offline_Uncorrectable", 89, 89, 0, 12, status="CRITICAL"),
                _attr(199, "UDMA_CRC_Error_Count", 200, 200, 0, 2, status="WARNING"),
            ],
            last_scan_at=now,
            is_mock=True,
        ),
        # 5. ATTENZIONE (Cavo difettoso!) - Toshiba Canvio Basics 1TB USB
        DriveInfo(
            id="demo_sdd",
            node_id="local",
            node_name="Locale (Questo PC/Server)",
            device_path="/dev/sdd",
            vendor="Toshiba",
            model="TOSHIBA MQ04UBF100 (Canvio Basics)",
            serial="91A4P0T9T",
            firmware="JU001U",
            drive_type=DriveType.USB,
            interface="USB 3.2 Gen 1",
            rpm=5400,
            capacity_bytes=1_000_204_886_016,
            used_bytes=420_000_000_000,
            free_bytes=580_204_886_016,
            temperature_c=jitter(37),
            temp_min_c=26,
            temp_max_c=42,
            power_on_hours=6240,
            power_cycle_count=310,
            wear_percent=None,
            smart_passed=True,
            reallocated_sectors=0,
            pending_sectors=0,
            offline_uncorrectable=0,
            udma_crc_errors=14,
            media_errors=0,
            partitions=[
                PartitionInfo(
                    name="/dev/sdd1",
                    mountpoint="/media/backup_usb",
                    fstype="exfat",
                    total_bytes=1_000_204_886_016,
                    used_bytes=420_000_000_000,
                    free_bytes=580_204_886_016,
                    used_percent=42.0,
                )
            ],
            smart_attributes=[
                _attr(1, "Raw_Read_Error_Rate", 100, 100, 50, 0),
                _attr(5, "Reallocated_Sector_Ct", 100, 100, 50, 0),
                _attr(9, "Power_On_Hours", 85, 85, 0, 6240),
                _attr(12, "Power_Cycle_Count", 100, 100, 0, 310),
                _attr(194, "Temperature_Celsius", 100, 100, 0, 37, raw_string="37°C"),
                _attr(197, "Current_Pending_Sector", 100, 100, 0, 0),
                _attr(198, "Offline_Uncorrectable", 100, 100, 0, 0),
                _attr(199, "UDMA_CRC_Error_Count", 200, 200, 0, 14, status="WARNING"),
            ],
            last_scan_at=now,
            is_mock=True,
        ),
    ]

    return [evaluate_drive(d, settings) for d in drives]


def generate_mock_history(drive: DriveInfo, days: int = 30) -> List[HistoryPoint]:
    """Generate realistic 30-day historical points (every 6 hours) for charts."""
    points: List[HistoryPoint] = []
    now = datetime.utcnow()
    total_steps = days * 4  # 4 samples per day (every 6h)
    base_temp = drive.temperature_c or 38
    end_health = drive.health_percent
    start_health = min(100, end_health + (14 if end_health < 60 else (3 if end_health < 90 else 1)))

    rng = random.Random(hash(drive.id) & 0xFFFFFFFF)
    for i in range(total_steps):
        frac = i / max(1, total_steps - 1)
        ts = (now - timedelta(hours=(total_steps - 1 - i) * 6)).isoformat() + "Z"
        # Diurnal temperature wave + small noise
        wave = math.sin(i * 1.55) * 3.5
        t_val = int(round(base_temp + wave + rng.uniform(-1.5, 1.5)))
        h_val = int(round(start_health + (end_health - start_health) * frac))
        w_val = None
        if drive.wear_percent is not None:
            start_w = max(0, drive.wear_percent - 2)
            w_val = int(round(start_w + (drive.wear_percent - start_w) * frac))
        realloc = int(round(drive.reallocated_sectors * frac))
        pend = int(round(drive.pending_sectors * (frac**2)))
        points.append(
            HistoryPoint(
                timestamp=ts,
                temperature_c=max(20, min(85, t_val)),
                health_percent=max(0, min(100, h_val)),
                wear_percent=w_val,
                reallocated_sectors=realloc,
                pending_sectors=pend,
            )
        )
    return points
