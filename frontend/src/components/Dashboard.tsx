import React, { useMemo, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  Database,
  Download,
  HardDrive,
  RefreshCw,
  ShieldCheck,
} from 'lucide-react';
import { api, formatBytes, formatDateTime } from '../api';
import type { DashboardSummary, DriveInfo, HealthLevel } from '../types';
import { DriveCard, getLevelStyles } from './DriveCard';

interface DashboardProps {
  summary: DashboardSummary | null;
  drives: DriveInfo[];
  scanning: boolean;
  selectedNode: string;
  onScan: () => void;
  onSelectDrive: (drive: DriveInfo) => void;
}

type DashboardFilter = 'ALL' | HealthLevel | 'MEDIUM_HEALTH' | 'ALERTS';

export const Dashboard: React.FC<DashboardProps> = ({
  summary,
  drives,
  scanning,
  selectedNode,
  onScan,
  onSelectDrive,
}) => {
  const [filterLevel, setFilterLevel] = useState<DashboardFilter>('ALL');

  const mediumHealthCount = useMemo(
    () =>
      drives.filter((d) => {
        const lvl = d.advisor?.level || 'OTTIMO';
        return lvl === 'ATTENZIONE' || lvl === 'PERICOLO' || (d.smart_available && d.health_percent >= 30 && d.health_percent < 90);
      }).length,
    [drives],
  );

  const filteredDrives = useMemo(() => {
    if (filterLevel === 'ALL') return drives;
    if (filterLevel === 'MEDIUM_HEALTH') {
      return drives.filter((d) => {
        const lvl = d.advisor?.level || 'OTTIMO';
        return lvl === 'ATTENZIONE' || lvl === 'PERICOLO' || (d.smart_available && d.health_percent >= 30 && d.health_percent < 90);
      });
    }
    if (filterLevel === 'ALERTS') {
      return drives.filter((d) => {
        const lvl = d.advisor?.level || 'OTTIMO';
        return lvl === 'ATTENZIONE' || lvl === 'PERICOLO' || lvl === 'CRITICO';
      });
    }
    return drives.filter((d) => (d.advisor?.level || 'OTTIMO') === filterLevel);
  }, [drives, filterLevel]);

  const alertCount = (summary?.warning_count || 0) + (summary?.danger_count || 0) + (summary?.critical_count || 0);
  const globalStyle = getLevelStyles(summary?.global_status || 'OTTIMO');

  return (
    <div className="space-y-5">
      {/* CineStream-style Gradient Hero Header Banner */}
      <div className="rounded-3xl p-5 sm:p-6 bg-gradient-to-r from-[#ece8ff] via-[#e2dcff] to-[#cfc4ff] dark:from-[#1d193d] dark:via-[#241e4d] dark:to-[#312566] border border-indigo-200/80 dark:border-indigo-500/25 shadow-sm flex flex-wrap items-center justify-between gap-4">
        <div>
          <span className="inline-flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-widest px-2.5 py-1 rounded-full bg-white/75 dark:bg-[#14112b]/80 text-indigo-700 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-400/25">
            MULTI-NODE S.M.A.R.T. DIAGNOSTICS
          </span>
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white mt-2">
            Monitoraggio Storage{' '}
            <span className="text-[#5b4ce8] dark:text-[#a59bff]">DiskMonitor</span>
          </h1>
          <p className="text-xs sm:text-sm text-slate-600 dark:text-indigo-200/75 mt-1">
            Ultimo controllo: {formatDateTime(summary?.last_scan_at)} • Piattaforma: {summary?.platform || '—'}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <a
            href={api.exportCsvUrl(selectedNode)}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-2xl text-xs font-bold bg-white/85 dark:bg-[#17142e]/85 text-slate-700 dark:text-indigo-100 border border-indigo-200/80 dark:border-indigo-400/25 hover:bg-white dark:hover:bg-[#221d44] shadow-sm transition-colors"
          >
            <Download className="w-4 h-4 text-indigo-500" />
            Esporta CSV
          </a>
          <button
            onClick={onScan}
            disabled={scanning}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-2xl text-xs font-bold bg-gradient-to-r from-[#6366f1] to-[#7c3aed] hover:from-[#5558e6] hover:to-[#6d28d9] text-white shadow-md shadow-indigo-500/30 disabled:opacity-60 transition-all"
          >
            <RefreshCw className={`w-4 h-4 ${scanning ? 'animate-spin' : ''}`} />
            {scanning ? 'Scansione...' : 'Scansiona Ora'}
          </button>
        </div>
      </div>

      {/* 4 Pastel-Tinted KPI Cards (CineStream Style) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {/* KPI 1 - Indigo */}
        <div className="rounded-2xl p-4 bg-gradient-to-br from-[#ede9fe] to-[#e0e7ff] dark:from-[#221c47] dark:to-[#1a1636] border border-indigo-200/80 dark:border-indigo-500/25 shadow-sm flex items-center gap-4">
          <div className="p-3 rounded-2xl bg-[#6366f1] text-white shadow-md shadow-indigo-500/30 shrink-0">
            <HardDrive className="w-5 h-5" />
          </div>
          <div className="min-w-0">
            <div className="text-[10px] font-bold uppercase tracking-wider text-indigo-700/80 dark:text-indigo-300/80">
              Totale Dischi
            </div>
            <div className="text-2xl font-extrabold font-mono text-slate-900 dark:text-white leading-tight mt-0.5">
              {summary?.total_drives ?? drives.length}
            </div>
            <div className="text-[11px] text-slate-600 dark:text-indigo-200/70 truncate">
              {summary?.healthy_count ?? 0} sani rilevati
            </div>
          </div>
        </div>

        {/* KPI 2 - Sky Blue */}
        <div className="rounded-2xl p-4 bg-gradient-to-br from-[#e0f2fe] to-[#dbeafe] dark:from-[#13263d] dark:to-[#162038] border border-sky-200/80 dark:border-sky-500/25 shadow-sm flex items-center gap-4">
          <div className="p-3 rounded-2xl bg-[#0ea5e9] text-white shadow-md shadow-sky-500/30 shrink-0">
            <Database className="w-5 h-5" />
          </div>
          <div className="min-w-0">
            <div className="text-[10px] font-bold uppercase tracking-wider text-sky-700/80 dark:text-sky-300/80">
              Capacità Totale
            </div>
            <div className="text-2xl font-extrabold font-mono text-slate-900 dark:text-white leading-tight mt-0.5">
              {formatBytes(summary?.total_capacity_bytes || 0)}
            </div>
            <div className="text-[11px] text-slate-600 dark:text-sky-200/70 truncate">
              Occupati: {formatBytes(summary?.total_used_bytes || 0)}
            </div>
          </div>
        </div>

        {/* KPI 3 - Amber / Gold (Clickable: Medium Health Drives) */}
        <button
          type="button"
          onClick={() => setFilterLevel((prev) => (prev === 'MEDIUM_HEALTH' ? 'ALL' : 'MEDIUM_HEALTH'))}
          title="Clicca per mostrare solo i dischi con salute media (30%–89%)"
          className={`w-full text-left rounded-2xl p-4 bg-gradient-to-br from-[#fef3c7] to-[#ffedd5] dark:from-[#302418] dark:to-[#241c17] border shadow-sm flex items-center gap-4 cursor-pointer transition-all hover:shadow-md hover:-translate-y-0.5 ${
            filterLevel === 'MEDIUM_HEALTH'
              ? 'border-amber-500 ring-2 ring-amber-500/70 dark:ring-amber-400/70'
              : 'border-amber-200/80 dark:border-amber-500/25'
          }`}
        >
          <div className="p-3 rounded-2xl bg-[#f59e0b] text-white shadow-md shadow-amber-500/30 shrink-0">
            <ShieldCheck className="w-5 h-5" />
          </div>
          <div className="min-w-0">
            <div className="text-[10px] font-bold uppercase tracking-wider text-amber-800/80 dark:text-amber-300/80">
              Salute Media
            </div>
            <div className="flex items-center gap-2 mt-0.5">
              <span className="text-2xl font-extrabold font-mono text-slate-900 dark:text-white leading-tight">
                {summary?.global_health_score ?? 100}%
              </span>
              <span className={`text-[10px] px-2 py-0.5 rounded-full border font-bold ${globalStyle.badge}`}>
                {summary?.global_status || 'OTTIMO'}
              </span>
            </div>
            <div className="text-[11px] text-slate-600 dark:text-amber-200/70 truncate">
              {filterLevel === 'MEDIUM_HEALTH'
                ? `Filtro attivo (${mediumHealthCount}) • Clicca per tutti`
                : `Media S.M.A.R.T. & usura (${mediumHealthCount} medi)`}
            </div>
          </div>
        </button>

        {/* KPI 4 - Rose / Peach (Clickable: Drives with Alerts) */}
        <button
          type="button"
          onClick={() => setFilterLevel((prev) => (prev === 'ALERTS' ? 'ALL' : 'ALERTS'))}
          title="Clicca per mostrare solo i dischi con avvisi (Attenzione, Pericolo, Critico)"
          className={`w-full text-left rounded-2xl p-4 bg-gradient-to-br from-[#ffe4e6] to-[#fce7f3] dark:from-[#361926] dark:to-[#261626] border shadow-sm flex items-center gap-4 cursor-pointer transition-all hover:shadow-md hover:-translate-y-0.5 ${
            filterLevel === 'ALERTS'
              ? 'border-rose-500 ring-2 ring-rose-500/70 dark:ring-rose-400/70'
              : 'border-rose-200/80 dark:border-rose-500/25'
          }`}
        >
          <div className="p-3 rounded-2xl bg-[#f43f5e] text-white shadow-md shadow-rose-500/30 shrink-0">
            <AlertTriangle className="w-5 h-5" />
          </div>
          <div className="min-w-0">
            <div className="text-[10px] font-bold uppercase tracking-wider text-rose-800/80 dark:text-rose-300/80">
              Dischi con Avvisi
            </div>
            <div className="text-2xl font-extrabold font-mono text-slate-900 dark:text-white leading-tight mt-0.5">
              {alertCount}
            </div>
            <div className="text-[11px] text-slate-600 dark:text-rose-200/70 truncate">
              {filterLevel === 'ALERTS'
                ? 'Filtro attivo • Clicca per mostrare tutti'
                : `${summary?.critical_count || 0} critici • ${summary?.danger_count || 0} pericolo • ${summary?.warning_count || 0} att.`}
            </div>
          </div>
        </button>
      </div>

      {/* Filter Pills */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          {(
            [
              { id: 'ALL', label: `Tutti (${drives.length})` },
              { id: 'OTTIMO', label: `🟢 Ottimo (${summary?.healthy_count || 0})` },
              { id: 'ATTENZIONE', label: `🟡 Attenzione (${summary?.warning_count || 0})` },
              { id: 'PERICOLO', label: `🟠 Pericolo (${summary?.danger_count || 0})` },
              { id: 'CRITICO', label: `🔴 Critico (${summary?.critical_count || 0})` },
            ] as const
          ).map((f) => (
            <button
              key={f.id}
              onClick={() => setFilterLevel(f.id)}
              className={`px-3.5 py-1.5 rounded-full text-xs font-bold transition-all ${
                filterLevel === f.id
                  ? 'bg-gradient-to-r from-[#6366f1] to-[#7c3aed] text-white shadow-md shadow-indigo-500/25'
                  : 'bg-white/85 dark:bg-[#181530] border border-indigo-200/70 dark:border-indigo-500/20 text-slate-600 dark:text-indigo-200/80 hover:bg-indigo-50 dark:hover:bg-[#231f45]'
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>

        <div className="text-xs text-slate-500 dark:text-indigo-200/65 flex items-center gap-1.5">
          <Activity className="w-3.5 h-3.5 text-indigo-500" />
          Clicca su un disco per aprire diagnosi, test e grafici storici
        </div>
      </div>

      {/* Drives Rows Stack */}
      {filteredDrives.length === 0 ? (
        <div className="rounded-2xl p-12 text-center bg-white/90 dark:bg-[#181530] border border-indigo-200/60 dark:border-indigo-500/20">
          <HardDrive className="w-10 h-10 text-indigo-400 mx-auto mb-3" />
          <h3 className="font-semibold text-slate-900 dark:text-white">Nessun disco trovato</h3>
          <p className="text-sm text-slate-500 dark:text-indigo-200/65 mt-1">
            Prova a cambiare filtro oppure avvia una nuova scansione hardware.
          </p>
        </div>
      ) : (
        <div className="flex flex-col gap-3">
          {filteredDrives.map((drive) => (
            <DriveCard key={drive.id} drive={drive} onSelect={onSelectDrive} />
          ))}
        </div>
      )}
    </div>
  );
};
