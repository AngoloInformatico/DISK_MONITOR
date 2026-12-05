import React from 'react';
import {
  AlertOctagon,
  AlertTriangle,
  CheckCircle2,
  Clock,
  HardDrive,
  Info,
  Package,
  ShieldAlert,
  Thermometer,
  Wrench,
} from 'lucide-react';
import { formatBytes } from '../../api';
import type { DriveInfo } from '../../types';
import { getLevelStyles } from '../DriveCard';
import { TooltipHelp } from '../TooltipHelp';

interface OverviewTabProps {
  drive: DriveInfo;
}

export const OverviewTab: React.FC<OverviewTabProps> = ({ drive }) => {
  const advisor = drive.advisor;
  const level = advisor?.level || 'OTTIMO';
  const style = getLevelStyles(level);
  const StatusIcon = style.Icon;

  const urgencyBadge = (urgency: string) => {
    switch (urgency) {
      case 'immediate':
        return 'bg-rose-500/15 text-rose-500 border-rose-500/30';
      case 'high':
        return 'bg-orange-500/15 text-orange-500 border-orange-500/30';
      case 'medium':
        return 'bg-amber-500/15 text-amber-500 border-amber-500/30';
      default:
        return 'bg-emerald-500/15 text-emerald-500 border-emerald-500/30';
    }
  };

  const urgencyLabel = (urgency: string) => {
    switch (urgency) {
      case 'immediate':
        return 'URGENTE';
      case 'high':
        return 'ALTA PRIORITÀ';
      case 'medium':
        return 'CONSIGLIATO';
      default:
        return 'PREVENZIONE';
    }
  };

  const remYears =
    drive.estimated_remaining_days != null
      ? drive.estimated_remaining_days >= 365
        ? `~${(drive.estimated_remaining_days / 365).toFixed(1)} anni`
        : `~${drive.estimated_remaining_days} giorni`
      : 'N/D';

  return (
    <div className="space-y-6">
      {/* Traffic Light Hero Banner */}
      <div className={`rounded-2xl p-6 border bg-white dark:bg-slate-900 ${style.ring} ring-1 border-slate-200 dark:border-slate-800`}>
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="flex items-start gap-4">
            <div className={`p-3.5 rounded-2xl border ${style.badge} shrink-0`}>
              <StatusIcon className="w-8 h-8" />
            </div>
            <div>
              <div className="flex items-center gap-2.5 flex-wrap">
                <span className={`text-xs font-bold uppercase tracking-wider px-2.5 py-0.5 rounded-full border ${style.badge}`}>
                  SEMAFORO: {level}
                </span>
                <span className="text-xs text-slate-500 dark:text-slate-400">
                  S.M.A.R.T. Globale:{' '}
                  {drive.smart_available ? (
                    <strong className={drive.smart_passed ? 'text-emerald-500' : 'text-rose-500'}>
                      {drive.smart_passed ? 'SUPERATO' : 'FALLITO'}
                    </strong>
                  ) : (
                    <strong className="text-amber-500">NON RILEVATO</strong>
                  )}
                </span>
              </div>
              <h2 className="text-xl font-bold text-slate-900 dark:text-white mt-2">
                {advisor?.summary_headline || 'Analisi completata'}
              </h2>
              <p className="text-sm text-slate-600 dark:text-slate-300 mt-1 max-w-2xl leading-relaxed">
                {advisor?.summary_text}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-4 shrink-0 bg-slate-50 dark:bg-slate-800/60 px-5 py-4 rounded-2xl border border-slate-200 dark:border-slate-700/60">
            <div className="text-center">
              <div className="text-xs text-slate-500 dark:text-slate-400 font-medium">Salute</div>
              <div className="text-4xl font-extrabold font-mono text-slate-900 dark:text-white">
                {drive.smart_available ? `${drive.health_percent}%` : 'N/D'}
              </div>
            </div>
            <div className="h-12 w-px bg-slate-200 dark:bg-slate-700" />
            <div className="text-center">
              <div className="text-xs text-slate-500 dark:text-slate-400 font-medium">Vita Residua</div>
              <div className="text-lg font-bold font-mono text-sky-600 dark:text-sky-400 mt-1">{remYears}</div>
            </div>
          </div>
        </div>
      </div>

      {/* Key Metrics Strip */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-2xl p-4 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
          <div className="text-xs text-slate-500 dark:text-slate-400 flex items-center">
            <Clock className="w-3.5 h-3.5 mr-1.5 text-sky-500" />
            Tempo di Utilizzo
            <TooltipHelp title="Power On Hours" text="Tempo totale in cui il disco è rimasto acceso dall'acquisto." />
          </div>
          <div className="text-sm font-bold text-slate-900 dark:text-white mt-1.5">{drive.power_on_human}</div>
          <div className="text-xs text-slate-400 mt-0.5">
            {drive.power_on_hours.toLocaleString('it-IT')} ore • {drive.power_cycle_count} accensioni
          </div>
        </div>

        <div className="rounded-2xl p-4 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
          <div className="text-xs text-slate-500 dark:text-slate-400 flex items-center">
            <Thermometer className="w-3.5 h-3.5 mr-1.5 text-amber-500" />
            Temperatura
            <TooltipHelp title="Temperatura Operativa" text="Ideale <45°C per HDD, <55°C per SSD SATA, <65°C per NVMe." />
          </div>
          <div className="text-xl font-bold font-mono text-slate-900 dark:text-white mt-1">
            {drive.temperature_c !== null ? `${drive.temperature_c}°C` : 'N/D'}
          </div>
          <div className="text-xs text-slate-400 mt-0.5">
            Min: {drive.temp_min_c ?? '—'}°C • Max: {drive.temp_max_c ?? '—'}°C
          </div>
        </div>

        <div className="rounded-2xl p-4 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
          <div className="text-xs text-slate-500 dark:text-slate-400 flex items-center">
            <HardDrive className="w-3.5 h-3.5 mr-1.5 text-indigo-500" />
            {drive.wear_percent !== null ? 'Usura & TBW' : 'Settori Critici'}
            <TooltipHelp
              title="Usura / Settori"
              text="Per SSD/NVMe mostra la percentuale di celle consumate e i Terabyte scritti (TBW). Per HDD mostra i settori riallocati e pendenti."
            />
          </div>
          {drive.wear_percent !== null ? (
            <>
              <div className="text-xl font-bold font-mono text-slate-900 dark:text-white mt-1">
                {drive.wear_percent}% usato
              </div>
              <div className="text-xs text-slate-400 mt-0.5">
                Scritti: {drive.tbw_tb ?? 0} TB • Letti: {drive.tbr_tb ?? 0} TB
              </div>
            </>
          ) : (
            <>
              <div className="text-xl font-bold font-mono text-slate-900 dark:text-white mt-1">
                {drive.smart_available
                  ? `${drive.reallocated_sectors + drive.pending_sectors + drive.offline_uncorrectable} errori`
                  : 'N/D'}
              </div>
              <div className="text-xs text-slate-400 mt-0.5">
                {drive.smart_available
                  ? `Rialloc: ${drive.reallocated_sectors} • Pend: ${drive.pending_sectors} • CRC: ${drive.udma_crc_errors}`
                  : 'Dati S.M.A.R.T. non disponibili'}
              </div>
            </>
          )}
        </div>

        <div className="rounded-2xl p-4 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
          <div className="text-xs text-slate-500 dark:text-slate-400">Specifiche Hardware</div>
          <div className="text-sm font-bold text-slate-900 dark:text-white mt-1.5">{drive.interface}</div>
          <div className="text-xs text-slate-400 mt-0.5">
            FW: {drive.firmware} {drive.rpm ? `• ${drive.rpm} RPM` : '• Stato Solido'}
          </div>
        </div>
      </div>

      {/* Two-column: Plain Diagnosis + Actionable Recommendations */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Plain Italian Diagnosis */}
        <div className="rounded-2xl p-5 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4">
          <div className="flex items-center gap-2">
            <ShieldAlert className="w-5 h-5 text-sky-500" />
            <h3 className="font-bold text-base">Diagnosi Comprensibile a Tutti</h3>
          </div>
          <div className="space-y-3">
            {(advisor?.issues || []).map((issue, idx) => {
              const sevColor =
                issue.severity === 'critical'
                  ? 'border-rose-500/40 bg-rose-500/5'
                  : issue.severity === 'danger'
                  ? 'border-orange-500/40 bg-orange-500/5'
                  : issue.severity === 'warning'
                  ? 'border-amber-500/40 bg-amber-500/5'
                  : 'border-emerald-500/30 bg-emerald-500/5';
              const Icon =
                issue.severity === 'critical'
                  ? AlertOctagon
                  : issue.severity === 'danger' || issue.severity === 'warning'
                  ? AlertTriangle
                  : issue.code === 'ALL_CLEAR'
                  ? CheckCircle2
                  : Info;
              const iconColor =
                issue.severity === 'critical'
                  ? 'text-rose-500'
                  : issue.severity === 'danger'
                  ? 'text-orange-500'
                  : issue.severity === 'warning'
                  ? 'text-amber-500'
                  : 'text-emerald-500';
              return (
                <div key={idx} className={`p-4 rounded-xl border ${sevColor} flex gap-3`}>
                  <Icon className={`w-5 h-5 shrink-0 mt-0.5 ${iconColor}`} />
                  <div>
                    <div className="font-semibold text-sm text-slate-900 dark:text-white">{issue.title}</div>
                    <p className="text-xs text-slate-600 dark:text-slate-300 mt-1 leading-relaxed">
                      {issue.plain_explanation}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Actionable Recommendations */}
        <div className="rounded-2xl p-5 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4">
          <div className="flex items-center gap-2">
            <Wrench className="w-5 h-5 text-emerald-500" />
            <h3 className="font-bold text-base">Cosa Devi Fare Ora</h3>
          </div>
          <div className="space-y-3">
            {(advisor?.recommendations || []).map((rec, idx) => (
              <div
                key={idx}
                className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/60"
              >
                <div className="flex items-center justify-between gap-2 mb-1.5">
                  <span className="font-semibold text-sm text-slate-900 dark:text-white">
                    {idx + 1}. {rec.action}
                  </span>
                  <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full border shrink-0 ${urgencyBadge(rec.urgency)}`}>
                    {urgencyLabel(rec.urgency)}
                  </span>
                </div>
                <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">{rec.details}</p>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Replacement Calculator + Partitions */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {advisor?.replacement && (
          <div className="rounded-2xl p-5 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Package className="w-5 h-5 text-indigo-500" />
                <h3 className="font-bold text-base">Calcolatore Backup & Sostituzione</h3>
              </div>
              {advisor.replacement.needed && (
                <span className="text-[11px] font-bold px-2.5 py-0.5 rounded-full bg-rose-500/15 text-rose-500 border border-rose-500/30">
                  SOSTITUZIONE CONSIGLIATA
                </span>
              )}
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-300">{advisor.replacement.reason}</p>
            <div className="grid grid-cols-2 gap-3 pt-1 text-xs">
              <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60">
                <div className="text-slate-400">Formato Consigliato</div>
                <div className="font-semibold text-slate-900 dark:text-white mt-0.5">
                  {advisor.replacement.form_factor}
                </div>
              </div>
              <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60">
                <div className="text-slate-400">Interfaccia</div>
                <div className="font-semibold text-slate-900 dark:text-white mt-0.5">
                  {advisor.replacement.interface}
                </div>
              </div>
              <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60">
                <div className="text-slate-400">Capacità Minima (Dati Attuali)</div>
                <div className="font-semibold font-mono text-slate-900 dark:text-white mt-0.5">
                  {advisor.replacement.min_capacity_gb} GB
                </div>
              </div>
              <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60">
                <div className="text-slate-400">Capacità Ideale Consigliata</div>
                <div className="font-semibold font-mono text-sky-500 mt-0.5">
                  {advisor.replacement.recommended_capacity_gb >= 1000
                    ? `${advisor.replacement.recommended_capacity_gb / 1000} TB`
                    : `${advisor.replacement.recommended_capacity_gb} GB`}
                </div>
              </div>
            </div>
            <div className="text-xs text-slate-500 dark:text-slate-400 pt-1">
              <strong>Consiglio tecnico:</strong> {advisor.replacement.suggested_type}. {advisor.replacement.estimated_notes}
            </div>
          </div>
        )}

        {/* Partitions */}
        <div className="rounded-2xl p-5 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3">
          <h3 className="font-bold text-base">Partizioni & Spazio Allocato</h3>
          {drive.partitions.length === 0 ? (
            <p className="text-xs text-slate-500 dark:text-slate-400">Nessuna partizione montata rilevata.</p>
          ) : (
            <div className="space-y-3">
              {drive.partitions.map((p) => (
                <div key={p.name} className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 space-y-2">
                  <div className="flex items-center justify-between text-xs">
                    <div className="font-mono font-semibold text-slate-900 dark:text-white">
                      {p.name}{' '}
                      {p.mountpoint && (
                        <span className="text-sky-500 font-normal">({p.mountpoint})</span>
                      )}
                    </div>
                    <span className="uppercase px-2 py-0.5 rounded bg-slate-200/70 dark:bg-slate-700 text-[10px] font-mono">
                      {p.fstype || 'RAW'}
                    </span>
                  </div>
                  <div className="h-2 rounded-full bg-slate-200 dark:bg-slate-700 overflow-hidden">
                    <div
                      className={`h-full rounded-full ${p.used_percent > 90 ? 'bg-rose-500' : 'bg-sky-500'}`}
                      style={{ width: `${p.used_percent}%` }}
                    />
                  </div>
                  <div className="flex justify-between text-[11px] text-slate-500 dark:text-slate-400 font-mono">
                    <span>Usati: {formatBytes(p.used_bytes)} ({p.used_percent}%)</span>
                    <span>Liberi: {formatBytes(p.free_bytes)}</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
