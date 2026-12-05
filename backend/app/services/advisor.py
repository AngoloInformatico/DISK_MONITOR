"""Human-Friendly Diagnostic Engine & Actionable Advisor (Italian)."""
from __future__ import annotations

import math
from typing import List, Optional, Tuple

from ..models import (
    AdvisorIssue,
    AdvisorRecommendation,
    AlertSettings,
    DriveAdvisor,
    DriveInfo,
    DriveType,
    HealthLevel,
    ReplacementSuggestion,
)


def format_power_on_hours(hours: int) -> str:
    """Convert Power_On_Hours into a human-readable Italian duration."""
    if hours <= 0:
        return "Meno di 1 ora"
    years = hours // 8760
    rem = hours % 8760
    months = rem // 720
    rem = rem % 720
    days = rem // 24
    hrs = rem % 24
    parts: List[str] = []
    if years:
        parts.append(f"{years} {'anno' if years == 1 else 'anni'}")
    if months:
        parts.append(f"{months} {'mese' if months == 1 else 'mesi'}")
    if days:
        parts.append(f"{days} {'giorno' if days == 1 else 'giorni'}")
    if hrs or not parts:
        parts.append(f"{hrs} {'ora' if hrs == 1 else 'ore'}")
    return ", ".join(parts)


def get_temp_limits(drive_type: DriveType, settings: Optional[AlertSettings] = None) -> Tuple[int, int]:
    """Return (warn_c, crit_c) thermal thresholds for a given drive type."""
    if settings is None:
        settings = AlertSettings()
    if drive_type == DriveType.NVME:
        return settings.nvme_temp_warn, settings.nvme_temp_crit
    if drive_type == DriveType.SSD_SATA:
        return settings.ssd_temp_warn, settings.ssd_temp_crit
    return settings.hdd_temp_warn, settings.hdd_temp_crit


def compute_health_score(drive: DriveInfo, settings: Optional[AlertSettings] = None) -> int:
    """Calculate a 0-100 health score combining SMART status, wear, bad sectors, and temperature."""
    if not drive.smart_available:
        return 0

    score = 100

    # 1. Base wear for SSD / NVMe
    if drive.drive_type in (DriveType.NVME, DriveType.SSD_SATA) and drive.wear_percent is not None:
        score = max(0, min(100, 100 - drive.wear_percent))
    else:
        # HDD / USB aging penalty (gentle)
        if drive.power_on_hours > 50000:
            score -= 15
        elif drive.power_on_hours > 35000:
            score -= 8
        elif drive.power_on_hours > 20000:
            score -= 4

    # 2. Bad sectors & media errors penalties
    if drive.reallocated_sectors > 0:
        score -= min(45, 10 + drive.reallocated_sectors * 2)
    if drive.pending_sectors > 0:
        score -= min(50, 15 + drive.pending_sectors * 3)
    if drive.offline_uncorrectable > 0:
        score -= min(55, 20 + drive.offline_uncorrectable * 4)
    if drive.media_errors > 0:
        score -= min(60, 25 + drive.media_errors * 5)

    # 3. Cable / CRC errors (minor penalty since disk itself may be healthy)
    if drive.udma_crc_errors > 0:
        score -= min(12, 4 + int(math.log2(drive.udma_crc_errors + 1)) * 2)

    # 4. Thermal penalty
    warn_c, crit_c = get_temp_limits(drive.drive_type, settings)
    if drive.temperature_c is not None:
        if drive.temperature_c >= crit_c:
            score -= 15
        elif drive.temperature_c >= warn_c:
            score -= 6

    # 5. Global SMART failure caps score under 25%
    if not drive.smart_passed:
        score = min(score, 22)

    return max(0, min(100, int(round(score))))


def estimate_remaining_days(drive: DriveInfo) -> Optional[int]:
    """Estimate remaining operational days for SSD/NVMe based on wear rate, or HDD based on age/health."""
    if not drive.smart_available:
        return None
    if drive.health_percent <= 15 or not drive.smart_passed:
        return 15
    if drive.drive_type in (DriveType.NVME, DriveType.SSD_SATA):
        if drive.wear_percent is not None and drive.wear_percent > 0 and drive.power_on_hours > 24:
            days_used = drive.power_on_hours / 24.0
            wear_per_day = drive.wear_percent / max(days_used, 1.0)
            remaining_wear = max(0.0, 100.0 - drive.wear_percent)
            if wear_per_day > 0:
                return min(3650, int(remaining_wear / wear_per_day))
        return 2500 if drive.health_percent >= 90 else 1200
    # HDD estimate
    if drive.pending_sectors > 0 or drive.offline_uncorrectable > 0:
        return max(30, drive.health_percent * 4)
    expected_total_hours = 45000
    rem_hours = max(2400, expected_total_hours - drive.power_on_hours)
    return min(2555, int(rem_hours / 24))


def _build_replacement_suggestion(drive: DriveInfo, level: HealthLevel) -> ReplacementSuggestion:
    needed = level in (HealthLevel.PERICOLO, HealthLevel.CRITICO)
    used_gb = max(1, int(math.ceil(drive.used_bytes / (1024**3)))) if drive.used_bytes else 0
    cap_gb = max(1, int(math.ceil(drive.capacity_bytes / (1024**3)))) if drive.capacity_bytes else 500
    min_cap = max(used_gb, 250)
    # Standard commercial capacity tiers
    tiers = [250, 500, 1000, 2000, 4000, 6000, 8000, 12000, 16000]
    target_min = max(int(used_gb * 1.4), cap_gb)
    rec_cap = next((t for t in tiers if t >= target_min), tiers[-1])

    if drive.drive_type == DriveType.NVME:
        form_factor = "M.2 2280"
        interface = "PCIe Gen4 x4 NVMe (retrocompatibile Gen3)"
        suggested_type = "SSD NVMe M.2 con DRAM cache e alto TBW"
        notes = "Consigliato un dissipatore passivo M.2 per mantenere basse le temperature sotto carico."
    elif drive.drive_type == DriveType.SSD_SATA:
        form_factor = '2.5" SATA'
        interface = "SATA III (6 Gbps)"
        suggested_type = "SSD SATA 2.5\" TLC con DRAM"
        notes = "Compatibile con qualsiasi porta SATA standard; ideale per clonazione diretta del sistema."
    elif drive.drive_type == DriveType.USB:
        form_factor = "Esterno Portatile USB"
        interface = "USB 3.2 Gen 2 (Type-C / Type-A)"
        suggested_type = "SSD Esterno Portatile o HDD Esterno per Backup"
        notes = "Un SSD esterno riduce drasticamente il rischio di danni da urti accidentali."
    else:
        form_factor = '3.5" SATA (Desktop/NAS)' if (drive.capacity_bytes >= 2 * (1024**4)) else '3.5" o 2.5" SATA'
        interface = "SATA III (6 Gbps)"
        suggested_type = "HDD CMR (NAS/Enterprise) oppure upgrade a SSD SATA"
        notes = "Preferisci modelli con tecnologia CMR (non SMR) per maggiore affidabilità e durata nel tempo."

    reason = (
        "Sostituzione urgente consigliata: l'unità presenta danni fisici o salute compromessa."
        if level == HealthLevel.CRITICO
        else (
            "Sostituzione consigliata a breve termine: sono presenti settori danneggiati o usura elevata."
            if level == HealthLevel.PERICOLO
            else "Nessuna sostituzione immediata necessaria. Specifiche utili per un futuro upgrade o backup."
        )
    )

    return ReplacementSuggestion(
        needed=needed,
        reason=reason,
        form_factor=form_factor,
        interface=interface,
        min_capacity_gb=min_cap,
        recommended_capacity_gb=rec_cap,
        suggested_type=suggested_type,
        estimated_notes=notes,
    )


def evaluate_drive(drive: DriveInfo, settings: Optional[AlertSettings] = None) -> DriveInfo:
    """Populate human-readable duration, health score, remaining days, and full Advisor output."""
    drive.power_on_human = format_power_on_hours(drive.power_on_hours) if drive.power_on_hours > 0 else "N/D"
    drive.health_percent = compute_health_score(drive, settings)
    drive.estimated_remaining_days = estimate_remaining_days(drive)

    if not drive.smart_available:
        level = HealthLevel.SCONOSCIUTO
    elif not drive.smart_passed or drive.health_percent < 30:
        level = HealthLevel.CRITICO
    elif drive.health_percent < 60:
        level = HealthLevel.PERICOLO
    elif drive.health_percent < 90:
        level = HealthLevel.ATTENZIONE
    else:
        level = HealthLevel.OTTIMO

    issues: List[AdvisorIssue] = []
    recs: List[AdvisorRecommendation] = []

    if not drive.smart_available:
        used_pct = round((drive.used_bytes / drive.capacity_bytes) * 100, 1) if drive.capacity_bytes > 0 else 0.0
        if drive.drive_type == DriveType.NETWORK:
            issues.append(
                AdvisorIssue(
                    severity="warning",
                    code="SMART_UNAVAILABLE_SMB",
                    title="Dati S.M.A.R.T. NON leggibili tramite condivisione di rete SMB",
                    plain_explanation=(
                        "ATTENZIONE: il disco potrebbe avere settori danneggiati che Windows non può vedere via SMB! "
                        "Il protocollo SMB espone solo lo spazio libero/occupato, NON lo stato di salute hardware."
                    ),
                    icon="alert-triangle",
                )
            )
            if used_pct >= 90.0:
                issues.append(
                    AdvisorIssue(
                        severity="warning" if used_pct < 96 else "danger",
                        code="NETWORK_SPACE_LOW",
                        title=f"Spazio quasi esaurito sul volume di rete ({used_pct}% occupato)",
                        plain_explanation=(
                            f"Il volume condiviso {drive.device_path} ha solo {round(drive.free_bytes / (1024**3), 1)} GB liberi."
                        ),
                        icon="alert-triangle",
                    )
                )
            recs.append(
                AdvisorRecommendation(
                    priority=1,
                    action="Collega ZimaOS / NAS via SSH nella scheda 'Multi-Nodo LAN'",
                    details="Inserisci IP (es. 192.168.1.2), utente e password SSH di ZimaOS per leggere i veri dati S.M.A.R.T., temperature e cluster danneggiati di ogni disco fisico del NAS.",
                    urgency="high",
                )
            )
            drive.advisor = DriveAdvisor(
                level=level,
                score=0,
                summary_headline="S.M.A.R.T. Non Rilevabile via SMB — Solo Spazio Monitorato",
                summary_text="Impossibile valutare la salute fisica tramite condivisione di rete SMB. Collega il server ZimaOS via SSH nella scheda Multi-Nodo LAN per la diagnosi reale.",
                issues=issues,
                recommendations=recs,
                replacement=_build_replacement_suggestion(drive, level),
            )
            return drive
        else:
            issues.append(
                AdvisorIssue(
                    severity="warning",
                    code="SMART_UNAVAILABLE_LOCAL",
                    title="Sensori S.M.A.R.T. locali non accessibili senza permessi Amministratore",
                    plain_explanation=(
                        "Windows blocca la lettura di temperatura, ore di accensione e settori S.M.A.R.T. ai processi standard. "
                        "Avvia DiskMonitor.exe come Amministratore (o installa smartmontools) per leggere i sensori reali."
                    ),
                    icon="alert-triangle",
                )
            )
            recs.append(
                AdvisorRecommendation(
                    priority=1,
                    action="Esegui DiskMonitor.exe come Amministratore",
                    details="Fai clic destro su DiskMonitor.exe -> 'Esegui come amministratore' per abilitare la lettura di temperatura e S.M.A.R.T. su tutti i dischi locali.",
                    urgency="medium",
                )
            )
            drive.advisor = DriveAdvisor(
                level=level,
                score=0,
                summary_headline="S.M.A.R.T. Non Rilevato — Permessi Amministratore Richiesti",
                summary_text="Capacità e spazio occupato sono stati rilevati, ma per leggere temperatura e salute fisica S.M.A.R.T. sono necessari i privilegi di Amministratore su Windows.",
                issues=issues,
                recommendations=recs,
                replacement=_build_replacement_suggestion(drive, level),
            )
            return drive

    # 1. Global SMART failure
    if not drive.smart_passed:
        issues.append(
            AdvisorIssue(
                severity="critical",
                code="SMART_FAILED",
                title="Test di autodiagnosi S.M.A.R.T. FALLITO",
                plain_explanation="Il disco stesso ha segnalato un guasto hardware imminente. Il rischio di blocco totale o perdita irreversibile dei dati è altissimo.",
                icon="skull",
            )
        )
        recs.append(
            AdvisorRecommendation(
                priority=1,
                action="Esegui IMMEDIATAMENTE il backup di tutti i file importanti",
                details="Copia subito documenti, foto e database su un altro disco o sul cloud. Evita di scrivere nuovi file su questa unità.",
                urgency="immediate",
            )
        )
        recs.append(
            AdvisorRecommendation(
                priority=2,
                action="Sostituisci il disco al più presto",
                details="Questo dispositivo non è più affidabile per l'uso quotidiano. Consulta il calcolatore di sostituzione qui sotto.",
                urgency="immediate",
            )
        )

    # 2. Pending Sectors
    if drive.pending_sectors > 0:
        issues.append(
            AdvisorIssue(
                severity="danger" if drive.pending_sectors < 15 else "critical",
                code="PENDING_SECTORS",
                title=f"Rilevati {drive.pending_sectors} settori instabili (pendenti)",
                plain_explanation=(
                    f"Il disco sta facendo fatica a leggere {drive.pending_sectors} piccole aree di memoria. "
                    "I file salvati in quei punti potrebbero risultare lenti, bloccati o danneggiati."
                ),
                icon="alert-triangle",
            )
        )
        recs.append(
            AdvisorRecommendation(
                priority=1,
                action="Metti al sicuro i tuoi dati con una copia di backup",
                details="Prima di lanciare test intensivi, salva i file più preziosi su un'altra unità.",
                urgency="immediate",
            )
        )
        recs.append(
            AdvisorRecommendation(
                priority=2,
                action="Avvia un Test Approfondito (Extended Self-Test)",
                details="Il test approfondito forza il disco a verificare e isolare i settori instabili spostandoli nell'area di riserva.",
                urgency="high",
            )
        )

    # 3. Offline Uncorrectable
    if drive.offline_uncorrectable > 0:
        issues.append(
            AdvisorIssue(
                severity="critical",
                code="OFFLINE_UNCORRECTABLE",
                title=f"Rilevati {drive.offline_uncorrectable} settori non correggibili",
                plain_explanation=(
                    f"Ci sono {drive.offline_uncorrectable} aree del disco fisicamente danneggiate che non possono più essere lette correttamente. "
                    "La perdita di dati è probabile."
                ),
                icon="x-octagon",
            )
        )

    # 4. Reallocated Sectors
    if drive.reallocated_sectors > 0:
        sev = "warning" if drive.reallocated_sectors <= 5 else ("danger" if drive.reallocated_sectors <= 25 else "critical")
        issues.append(
            AdvisorIssue(
                severity=sev,
                code="REALLOCATED_SECTORS",
                title=f"{drive.reallocated_sectors} settori danneggiati già sostituiti (riallocati)",
                plain_explanation=(
                    f"In passato si sono danneggiate {drive.reallocated_sectors} piccole aree e il disco le ha sostituite automaticamente con settori di riserva. "
                    "Se questo numero continua a crescere nei prossimi giorni, il disco sta cedendo."
                ),
                icon="hard-drive",
            )
        )
        if sev == "warning":
            recs.append(
                AdvisorRecommendation(
                    priority=3,
                    action="Tieni d'occhio l'evoluzione dei settori riallocati",
                    details="Attiva gli avvisi automatici e pianifica un test rapido settimanale per verificare che il contatore resti fermo.",
                    urgency="medium",
                )
            )

    # 5. NVMe Media Errors
    if drive.media_errors > 0:
        issues.append(
            AdvisorIssue(
                severity="critical",
                code="NVME_MEDIA_ERRORS",
                title=f"Rilevati {drive.media_errors} errori di integrità memoria NVMe",
                plain_explanation="Il controller NVMe ha riscontrato errori gravi nei chip di memoria flash. Questo indica un degrado hardware dell'SSD.",
                icon="cpu",
            )
        )

    # 6. UDMA CRC Errors (Cable issue!)
    if drive.udma_crc_errors > 0:
        issues.append(
            AdvisorIssue(
                severity="warning",
                code="UDMA_CRC_ERRORS",
                title=f"Rilevati {drive.udma_crc_errors} errori di connessione (cavo/porta)",
                plain_explanation=(
                    "Il disco in sé sembra sano, ma ci sono stati errori di trasmissione dati tra il disco e il computer. "
                    "Quasi sempre la causa è un cavo SATA/USB allentato, piegato o difettoso."
                ),
                icon="cable",
            )
        )
        recs.append(
            AdvisorRecommendation(
                priority=2,
                action="Controlla o sostituisci il cavo SATA/USB di collegamento",
                details="Scollega e ricollega saldamente il cavo (o prova una porta diversa). Il contatore non tornerà a zero, ma l'importante è che non aumenti più.",
                urgency="medium",
            )
        )

    # 7. Thermal check
    warn_c, crit_c = get_temp_limits(drive.drive_type, settings)
    if drive.temperature_c is not None:
        if drive.temperature_c >= crit_c:
            issues.append(
                AdvisorIssue(
                    severity="critical",
                    code="TEMP_CRITICAL",
                    title=f"Temperatura critica: {drive.temperature_c}°C",
                    plain_explanation=(
                        f"La temperatura attuale di {drive.temperature_c}°C supera la soglia critica ({crit_c}°C) per questa tipologia di disco. "
                        "Il calore eccessivo accelera drasticamente il rischio di rottura."
                    ),
                    icon="flame",
                )
            )
            recs.append(
                AdvisorRecommendation(
                    priority=1,
                    action=f"Migliora subito il raffreddamento (attuale: {drive.temperature_c}°C)",
                    details="Pulisci i filtri antipolvere del case, verifica che le ventole frontali funzionino o installa un dissipatore dedicato.",
                    urgency="high",
                )
            )
        elif drive.temperature_c >= warn_c:
            issues.append(
                AdvisorIssue(
                    severity="warning",
                    code="TEMP_WARNING",
                    title=f"Temperatura elevata: {drive.temperature_c}°C",
                    plain_explanation=(
                        f"Il disco sta lavorando a {drive.temperature_c}°C (soglia consigliata sotto i {warn_c}°C). "
                        "Non è un guasto immediato, ma temperature più fresche allungano la vita del dispositivo."
                    ),
                    icon="thermometer",
                )
            )
            recs.append(
                AdvisorRecommendation(
                    priority=3,
                    action="Verifica la ventilazione del case o del box esterno",
                    details=f"Cerca di mantenere questo {drive.drive_type.value} sotto i {warn_c}°C durante i carichi prolungati.",
                    urgency="medium",
                )
            )

    # 8. SSD Wear
    if drive.drive_type == DriveType.NETWORK:
        used_pct = round((drive.used_bytes / drive.capacity_bytes) * 100, 1) if drive.capacity_bytes > 0 else 0.0
        if used_pct >= 90.0:
            issues.append(
                AdvisorIssue(
                    severity="warning" if used_pct < 96 else "danger",
                    code="NETWORK_SPACE_LOW",
                    title=f"Spazio quasi esaurito sul volume di rete ({used_pct}% occupato)",
                    plain_explanation=(
                        f"Il volume condiviso {drive.device_path} ha solo {round(drive.free_bytes / (1024**3), 1)} GB liberi. "
                        "Riempire oltre il 90-95% un disco NAS può rallentare le prestazioni e impedire nuovi backup."
                    ),
                    icon="alert-triangle",
                )
            )
            recs.append(
                AdvisorRecommendation(
                    priority=1,
                    action="Libera spazio o espandi lo storage del NAS",
                    details="Archivia o rimuovi file non necessari sul volume condiviso per mantenere almeno il 10-15% di spazio libero.",
                    urgency="high" if used_pct >= 95 else "medium",
                )
            )
        issues.append(
            AdvisorIssue(
                severity="info",
                code="NETWORK_SMB_INFO",
                title="Unità di rete SMB/NAS rilevata",
                plain_explanation=(
                    "Windows espone capacità e spazio libero dei volumi di rete (come ZimaOS), ma il protocollo SMB non trasmette i sensori S.M.A.R.T. fisici. "
                    "Per leggere anche temperatura e settori fisici dei dischi interni a ZimaOS, collega l'agente nella scheda Multi-Nodo LAN."
                ),
                icon="info",
            )
        )

    if drive.wear_percent is not None and drive.wear_percent >= 70:
        issues.append(
            AdvisorIssue(
                severity="danger" if drive.wear_percent >= 85 else "warning",
                code="SSD_WEAR_HIGH",
                title=f"Usura celle SSD elevata ({drive.wear_percent}% utilizzato)",
                plain_explanation=(
                    f"L'SSD ha già consumato circa il {drive.wear_percent}% del suo ciclo di vita stimato in scrittura. "
                    "Avvicinandosi al 100% potrebbe entrare in modalità sola lettura per proteggere i dati."
                ),
                icon="battery-warning",
            )
        )
        recs.append(
            AdvisorRecommendation(
                priority=2,
                action="Pianifica la migrazione su un nuovo SSD",
                details="Mantieni backup regolari e valuta la sostituzione preventiva prima che l'usura superi il 90%.",
                urgency="high" if drive.wear_percent >= 85 else "medium",
            )
        )
    elif drive.wear_percent is not None and drive.wear_percent >= 20:
        issues.append(
            AdvisorIssue(
                severity="info",
                code="SSD_WEAR_MODERATE",
                title=f"Usura fisiologica SSD ({drive.wear_percent}% utilizzato)",
                plain_explanation=f"Le celle di memoria hanno ancora il {100 - drive.wear_percent}% di vita residua stimata. Normale per l'utilizzo registrato.",
                icon="info",
            )
        )

    # Default healthy message
    if not issues:
        issues.append(
            AdvisorIssue(
                severity="info",
                code="ALL_CLEAR",
                title="Nessuna anomalia rilevata",
                plain_explanation="Tutti i sensori S.M.A.R.T., i settori e la temperatura rientrano pienamente nei parametri ottimali del produttore.",
                icon="check-circle",
            )
        )

    if not recs:
        recs.append(
            AdvisorRecommendation(
                priority=1,
                action="Mantieni attiva la prevenzione automatica",
                details="Il disco è in ottima forma. Lascia attivo il Test Rapido settimanale nello Scheduler e mantieni comunque una copia di backup periodica dei file importanti.",
                urgency="low",
            )
        )

    # Deduplicate and sort recommendations by priority
    seen_actions = set()
    unique_recs: List[AdvisorRecommendation] = []
    for r in sorted(recs, key=lambda x: x.priority):
        if r.action not in seen_actions:
            seen_actions.add(r.action)
            unique_recs.append(r)

    headlines = {
        HealthLevel.OTTIMO: ("Salute Ottima — Disco Affidabile", "Il dispositivo opera regolarmente senza segnali di degrado. Nessun intervento urgente richiesto."),
        HealthLevel.ATTENZIONE: ("Attenzione — Primi Segni di Usura o Anomalie Minori", "Il disco funziona ancora regolarmente, ma sono stati rilevati alcuni parametri da monitorare nel tempo."),
        HealthLevel.PERICOLO: ("Pericolo — Rilevati Danni o Usura Avanzata", "Sono presenti settori danneggiati o condizioni critiche. Esegui subito un backup e programma la sostituzione."),
        HealthLevel.CRITICO: ("CRITICO — Rischio Imminente di Rottura!", "Il disco presenta guasti gravi o ha fallito il test S.M.A.R.T. Salva immediatamente i dati e sostituisci l'unità."),
        HealthLevel.SCONOSCIUTO: ("S.M.A.R.T. Non Rilevato", "Impossibile leggere i parametri S.M.A.R.T. hardware per questa unità."),
    }
    headline, summary_text = headlines[level]

    drive.advisor = DriveAdvisor(
        level=level,
        score=drive.health_percent,
        summary_headline=headline,
        summary_text=summary_text,
        issues=issues,
        recommendations=unique_recs,
        replacement=_build_replacement_suggestion(drive, level),
    )
    return drive
