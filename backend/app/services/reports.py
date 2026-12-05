"""Professional Export & Report Generation Service (PDF, JSON, CSV)."""
from __future__ import annotations

import csv
import io
from datetime import datetime
from typing import List

from fpdf import FPDF

from ..models import DriveInfo, HealthLevel


def _safe_latin(text: str) -> str:
    """Replace characters unsupported by core Helvetica PDF fonts cleanly."""
    replacements = {
        "—": "-",
        "–": "-",
        "’": "'",
        "‘": "'",
        "“": '"',
        "”": '"',
        "•": "*",
        "°": " deg",
        "€": "EUR",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text.encode("latin-1", errors="ignore").decode("latin-1")


def _fmt_bytes(n: int) -> str:
    if n <= 0:
        return "0 GB"
    if n >= 1024**4:
        return f"{n / (1024**4):.2f} TB"
    return f"{n / (1024**3):.1f} GB"


def generate_drive_pdf(drive: DriveInfo) -> bytes:
    """Generate an elegant, client-ready PDF diagnostic report for a single drive."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Header banner
    pdf.set_fill_color(15, 23, 42)
    pdf.rect(0, 0, 210, 34, style="F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_xy(14, 9)
    pdf.cell(0, 8, "DISK MONITOR - REPORT DIAGNOSTICO STORAGE")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_xy(14, 20)
    pdf.cell(0, 6, _safe_latin(f"Generato il {datetime.utcnow().strftime('%d/%m/%Y %H:%M UTC')}  |  Nodo: {drive.node_name}"))

    pdf.ln(22)
    pdf.set_text_color(15, 23, 42)

    # Status Badge Box
    level = drive.advisor.level if drive.advisor else HealthLevel.OTTIMO
    colors = {
        HealthLevel.OTTIMO: (22, 163, 74),
        HealthLevel.ATTENZIONE: (202, 138, 4),
        HealthLevel.PERICOLO: (234, 88, 12),
        HealthLevel.CRITICO: (220, 38, 38),
        HealthLevel.SCONOSCIUTO: (100, 116, 139),
    }
    r, g, b = colors[level]
    pdf.set_fill_color(r, g, b)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 10, _safe_latin(f"  STATO SALUTE: {level.value} ({drive.health_percent}%)  -  {drive.model}"), fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    # Device Specifications Table
    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "1. Informazioni Dispositivo", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    specs = [
        ("Modello", drive.model, "Produttore", drive.vendor),
        ("Percorso", drive.device_path, "Numero di Serie", drive.serial),
        ("Firmware", drive.firmware, "Tipologia / Interfaccia", f"{drive.drive_type.value} ({drive.interface})"),
        ("Capacita Totale", _fmt_bytes(drive.capacity_bytes), "Spazio Utilizzato", _fmt_bytes(drive.used_bytes)),
        ("Temperatura Attuale", f"{drive.temperature_c} C" if drive.temperature_c is not None else "N/D", "Min / Max Temp", f"{drive.temp_min_c or '-'} / {drive.temp_max_c or '-'} C"),
        ("Tempo di Utilizzo", drive.power_on_human, "Accensioni", str(drive.power_cycle_count)),
        ("Stato S.M.A.R.T.", "SUPERATO" if drive.smart_passed else "FALLITO", "TBW / Usura", f"{drive.tbw_tb or '-'} TB / {drive.wear_percent if drive.wear_percent is not None else '-'}%"),
    ]
    for k1, v1, k2, v2 in specs:
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(38, 7, _safe_latin(k1), border=1)
        pdf.set_font("Helvetica", "", 9)
        pdf.cell(54, 7, _safe_latin(v1[:34]), border=1)
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(38, 7, _safe_latin(k2), border=1)
        pdf.set_font("Helvetica", "", 9)
        pdf.cell(52, 7, _safe_latin(v2[:32]), border=1, new_x="LMARGIN", new_y="NEXT")

    pdf.ln(5)

    # Human-Friendly Diagnosis & Actionable Advice
    if drive.advisor:
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, "2. Diagnosi in Linguaggio Semplice & Consigli Pratici", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "B", 10)
        pdf.multi_cell(pdf.epw, 6, _safe_latin(drive.advisor.summary_headline), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 9)
        pdf.multi_cell(pdf.epw, 5, _safe_latin(drive.advisor.summary_text), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

        for iss in drive.advisor.issues:
            pdf.set_font("Helvetica", "B", 9)
            pdf.multi_cell(pdf.epw, 5, _safe_latin(f"[{iss.severity.upper()}] {iss.title}"), new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 9)
            pdf.multi_cell(pdf.epw, 5, _safe_latin(f"   {iss.plain_explanation}"), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(0, 6, "Cosa fare ora:", new_x="LMARGIN", new_y="NEXT")
        for idx, rec in enumerate(drive.advisor.recommendations, start=1):
            pdf.set_font("Helvetica", "B", 9)
            pdf.multi_cell(pdf.epw, 5, _safe_latin(f"{idx}. {rec.action}"), new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 9)
            pdf.multi_cell(pdf.epw, 5, _safe_latin(f"   {rec.details}"), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(4)

    # Raw SMART Attributes Table
    if drive.smart_attributes:
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, "3. Tabella Attributi S.M.A.R.T.", new_x="LMARGIN", new_y="NEXT")
        pdf.set_fill_color(226, 232, 240)
        pdf.set_font("Helvetica", "B", 8)
        headers = [("ID", 12), ("Attributo", 62), ("Val", 15), ("Pegg.", 15), ("Soglia", 16), ("Valore Grezzo", 38), ("Stato", 24)]
        for h, w in headers:
            pdf.cell(w, 7, h, border=1, fill=True)
        pdf.ln()

        pdf.set_font("Helvetica", "", 8)
        for a in drive.smart_attributes:
            pdf.cell(12, 6, str(a.id), border=1)
            pdf.cell(62, 6, _safe_latin(a.name[:34]), border=1)
            pdf.cell(15, 6, str(a.value), border=1)
            pdf.cell(15, 6, str(a.worst), border=1)
            pdf.cell(16, 6, str(a.threshold), border=1)
            pdf.cell(38, 6, _safe_latin(a.raw_string[:20]), border=1)
            pdf.cell(24, 6, a.status, border=1, new_x="LMARGIN", new_y="NEXT")

    return bytes(pdf.output())


def generate_drives_csv(drives: List[DriveInfo]) -> str:
    """Export drive summary & SMART counters as CSV."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "ID",
            "Nodo",
            "Device",
            "Produttore",
            "Modello",
            "Seriale",
            "Tipo",
            "Interfaccia",
            "Capacita_GB",
            "Salute_%",
            "Livello",
            "Temperatura_C",
            "Ore_Accensione",
            "Riallocati",
            "Pendenti",
            "Non_Correggibili",
            "UDMA_CRC",
            "TBW_TB",
            "SMART_OK",
        ]
    )
    for d in drives:
        writer.writerow(
            [
                d.id,
                d.node_name,
                d.device_path,
                d.vendor,
                d.model,
                d.serial,
                d.drive_type.value,
                d.interface,
                round(d.capacity_bytes / (1024**3), 1),
                d.health_percent,
                d.advisor.level.value if d.advisor else "OTTIMO",
                d.temperature_c if d.temperature_c is not None else "",
                d.power_on_hours,
                d.reallocated_sectors,
                d.pending_sectors,
                d.offline_uncorrectable,
                d.udma_crc_errors,
                d.tbw_tb if d.tbw_tb is not None else "",
                "SI" if d.smart_passed else "NO",
            ]
        )
    return buf.getvalue()
