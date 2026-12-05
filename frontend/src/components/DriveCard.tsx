import React from 'react';
import {
  AlertOctagon,
  AlertTriangle,
  CheckCircle2,
  Cpu,
  HardDrive,
  Monitor,
  Network,
  Server,
  Thermometer,
  Usb,
  Zap,
} from 'lucide-react';
import { formatBytes, formatDateTime } from '../api';
import type { DriveInfo, DriveType, HealthLevel } from '../types';

export function getLevelStyles(level: HealthLevel) {
  switch (level) {
    case 'OTTIMO':
      return {
        badge: 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border-emerald-500/30',
        bar: 'bg-emerald-500',
        ring: 'ring-emerald-500/30',
        dot: 'bg-emerald-500',
        label: 'Sano (Ottimo)',
        Icon: CheckCircle2,
      };
    case 'ATTENZIONE':
      return {
        badge: 'bg-amber-500/15 text-amber-600 dark:text-amber-400 border-amber-500/30',
        bar: 'bg-amber-500',
        ring: 'ring-amber-500/30',
        dot: 'bg-amber-500',
        label: 'Attenzione',
        Icon: AlertTriangle,
      };
    case 'PERICOLO':
      return {
        badge: 'bg-orange-500/15 text-orange-600 dark:text-orange-400 border-orange-500/30',
        bar: 'bg-orange-500',
        ring: 'ring-orange-500/30',
        dot: 'bg-orange-500',
        label: 'Pericolo',
        Icon: AlertTriangle,
      };
    case 'SCONOSCIUTO':
      return {
        badge: 'bg-slate-500/15 text-slate-600 dark:text-slate-300 border-slate-500/30',
        bar: 'bg-slate-400 dark:bg-slate-600',
        ring: 'ring-slate-500/30',
        dot: 'bg-slate-400',
        label: 'S.M.A.R.T. N/D',
        Icon: AlertTriangle,
      };
    case 'CRITICO':
    default:
      return {
        badge: 'bg-rose-500/15 text-rose-600 dark:text-rose-400 border-rose-500/30',
        bar: 'bg-rose-500',
        ring: 'ring-rose-500/40',
        dot: 'bg-rose-500',
        label: 'Critico',
        Icon: AlertOctagon,
      };
  }
}

export function DriveTypeIcon({ type, className = 'w-6 h-6' }: { type: DriveType; className?: string }) {
  switch (type) {
    case 'NVME':
      return <Zap className={className} />;
    case 'SSD_SATA':
      return <Cpu className={className} />;
    case 'USB':
      return <Usb className={className} />;
    case 'RAID':
      return <Server className={className} />;
    case 'NETWORK':
      return <Network className={className} />;
    case 'HDD':
    default:
      return <HardDrive className={className} />;
  }
}

export function isOsDrive(drive: DriveInfo): boolean {
  if (drive.drive_type === 'NETWORK') return false;
  return drive.partitions.some((p) => {
    const name = (p.name || '').trim().toUpperCase();
    const mp = (p.mountpoint || '').trim().toLowerCase();
    const fs = (p.fstype || '').trim().toUpperCase();
    if (name === 'C:\\' || name === 'C:' || mp === 'c:\\' || mp === 'c:') return true;
    if (mp === '/' || mp === '/boot' || mp === '/boot/efi' || mp === '/mnt/boot' || mp === '/mnt/overlay') return true;
    if (fs === 'SYSTEM' && mp === 'non montata su windows') return true;
    return false;
  });
}

interface DriveCardProps {
  drive: DriveInfo;
  onSelect: (drive: DriveInfo) => void;
}

export const DriveCard: React.FC<DriveCardProps> = ({ drive, onSelect }) => {
  const level = drive.advisor?.level || 'OTTIMO';
  const style = getLevelStyles(level);
  const StatusIcon = style.Icon;
  const osDrive = isOsDrive(drive);
  const usedPct =
    drive.capacity_bytes > 0 ? Math.min(100, Math.round((drive.used_bytes / drive.capacity_bytes) * 100)) : 0;

  const tempColor =
    drive.temperature_c == null
      ? 'text-slate-400'
      : drive.temperature_c >= 55
      ? 'text-rose-500'
      : drive.temperature_c >= 45
      ? 'text-amber-500'
      : 'text-sky-500';

  const driveLetters = Array.from(
    new Set(
      drive.partitions
        .map((p) => {
          const m = (p.name || p.mountpoint || '').trim();
          if (/^[A-Za-z]:\\?$/.test(m)) return m.slice(0, 2).toUpperCase() + '\\';
          if (p.mountpoint && p.mountpoint.startsWith('/')) return p.mountpoint;
          return '';
        })
        .filter(Boolean)
    )
  );

  const fileSystems = Array.from(
    new Set(
      drive.partitions
        .map((p) => (p.fstype || '').trim().toUpperCase())
        .filter(Boolean)
    )
  );

  const primaryIssue =
    drive.advisor && drive.advisor.issues[0] && drive.advisor.issues[0].code !== 'ALL_CLEAR'
      ? drive.advisor.issues[0]
      : null;

  return (
    <button
      type="button"
      onClick={() => onSelect(drive)}
      className={`group text-left w-full rounded-2xl p-4 sm:p-5 bg-white/90 dark:bg-[#181530]/95 border hover:border-indigo-500/70 dark:hover:border-indigo-400/70 shadow-sm hover:shadow-md transition-all duration-200 flex flex-col gap-3 ${
        level === 'CRITICO'
          ? 'border-rose-500/60 ring-1 ring-rose-500/30'
          : osDrive
          ? 'border-violet-500/50 dark:border-violet-400/50 ring-1 ring-violet-500/20'
          : 'border-indigo-200/70 dark:border-indigo-500/20'
      }`}
    >
      {/* Main Horizontal Row */}
      <div className="flex flex-col lg:flex-row lg:items-center gap-4 w-full">
        {/* 1. Identity: Icon + Drive Letter + OS Badge + Vendor + Model + FS */}
        <div className="flex items-start gap-3.5 flex-1 min-w-0">
          <div
            className={`p-3 rounded-xl shrink-0 group-hover:scale-105 transition-transform ${
              osDrive
                ? 'bg-violet-500/15 text-violet-600 dark:text-violet-400 border border-violet-500/30'
                : 'bg-slate-100 dark:bg-slate-800 text-sky-600 dark:text-sky-400'
            }`}
          >
            <DriveTypeIcon type={drive.drive_type} className="w-6 h-6" />
          </div>

          <div className="min-w-0 flex-1 space-y-1.5">
            {/* Badges line */}
            <div className="flex items-center gap-1.5 flex-wrap">
              {driveLetters.length > 0 && (
                <span className="text-sm font-mono font-extrabold px-2.5 py-0.5 rounded-lg bg-sky-500/20 text-sky-600 dark:text-sky-300 border border-sky-500/40 shrink-0 tracking-tight max-w-full truncate">
                  {driveLetters.slice(0, 3).join(', ')}
                  {driveLetters.length > 3 ? ` +${driveLetters.length - 3}` : ''}
                </span>
              )}

              {osDrive && (
                <span className="inline-flex items-center gap-1 text-[11px] font-bold uppercase tracking-wide px-2 py-0.5 rounded-lg bg-violet-500/20 text-violet-600 dark:text-violet-300 border border-violet-500/40 shrink-0">
                  <Monitor className="w-3 h-3" />
                  Sistema Operativo
                </span>
              )}

              <span className="text-[11px] font-mono uppercase tracking-wider px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 shrink-0">
                {drive.drive_type.replace('_', ' ')}
              </span>

              <span
                className="text-[11px] font-mono uppercase font-semibold px-1.5 py-0.5 rounded bg-indigo-500/15 text-indigo-600 dark:text-indigo-300 border border-indigo-500/25 shrink-0"
                title="File System"
              >
                {fileSystems.length > 0 ? fileSystems.join(' / ') : 'N/D'}
              </span>

              {drive.node_id !== 'local' && (
                <span className="text-[11px] font-medium px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/25 shrink-0">
                  {drive.node_name}
                </span>
              )}

              {drive.last_defrag_at && (
                <span
                  className="inline-flex items-center gap-1 text-[11px] font-bold px-2 py-0.5 rounded-lg bg-emerald-500/15 text-emerald-600 dark:text-emerald-300 border border-emerald-500/35 shrink-0"
                  title={`Deframmentato con successo il ${formatDateTime(drive.last_defrag_at)}`}
                >
                  <CheckCircle2 className="w-3 h-3" />
                  Non frammentato
                </span>
              )}
            </div>

            {/* Vendor + Model */}
            <div className="flex items-baseline gap-2 flex-wrap">
              <span className="text-xs font-bold uppercase tracking-wide text-sky-600 dark:text-sky-400 shrink-0">
                {drive.vendor}
              </span>
              <span className="text-slate-300 dark:text-slate-700">•</span>
              <h3 className="font-bold text-sm sm:text-base text-slate-900 dark:text-white truncate" title={drive.model}>
                {drive.model}
              </h3>
            </div>

            {/* Device path + interface */}
            <div className="flex items-center gap-2 text-[11px] font-mono text-slate-400 flex-wrap">
              <span>{drive.device_path}</span>
              <span>•</span>
              <span>{drive.interface}</span>
              {drive.rpm && (
                <>
                  <span>•</span>
                  <span>{drive.rpm} RPM</span>
                </>
              )}
            </div>
          </div>
        </div>

        {/* 2. Health & Space Bars */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-1 gap-2.5 lg:w-60 shrink-0">
          <div>
            <div className="flex items-center justify-between text-xs mb-1">
              <span className="text-slate-500 dark:text-slate-400 font-medium">Salute Stimata</span>
              <span className="font-bold font-mono text-slate-900 dark:text-white">
                {drive.smart_available ? `${drive.health_percent}%` : 'S.M.A.R.T. N/D'}
              </span>
            </div>
            <div className="h-2 w-full rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
              <div
                className={`h-full rounded-full transition-all duration-500 ${style.bar}`}
                style={{
                  width: drive.smart_available ? `${drive.health_percent}%` : '100%',
                  opacity: drive.smart_available ? 1 : 0.35,
                }}
              />
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between text-[11px] text-slate-500 dark:text-slate-400 mb-1">
              <span>Spazio ({usedPct}%)</span>
              <span className="font-mono">
                {formatBytes(drive.used_bytes)} / {formatBytes(drive.capacity_bytes)}
              </span>
            </div>
            <div className="h-1.5 w-full rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
              <div
                className={`h-full rounded-full ${
                  usedPct > 90 ? 'bg-rose-500' : usedPct > 75 ? 'bg-amber-500' : 'bg-sky-500'
                }`}
                style={{ width: `${usedPct}%` }}
              />
            </div>
          </div>
        </div>

        {/* 3. Live Telemetry Metrics */}
        <div className="grid grid-cols-3 gap-2 lg:w-64 shrink-0">
          <div className="rounded-xl bg-indigo-50/70 dark:bg-[#221e42]/85 px-2.5 py-2 text-center border border-indigo-100 dark:border-indigo-500/15">
            <div className="text-[10px] text-slate-500 dark:text-indigo-200/65 flex items-center justify-center gap-0.5">
              <Thermometer className="w-3 h-3" /> Temp
            </div>
            <div className={`text-sm font-bold font-mono mt-0.5 ${tempColor}`}>
              {drive.temperature_c !== null ? `${drive.temperature_c}°C` : 'N/D'}
            </div>
          </div>
          <div className="rounded-xl bg-indigo-50/70 dark:bg-[#221e42]/85 px-2.5 py-2 text-center border border-indigo-100 dark:border-indigo-500/15">
            <div className="text-[10px] text-slate-500 dark:text-indigo-200/65">Capacità</div>
            <div className="text-sm font-bold font-mono text-slate-900 dark:text-white mt-0.5">
              {formatBytes(drive.capacity_bytes)}
            </div>
          </div>
          <div className="rounded-xl bg-indigo-50/70 dark:bg-[#221e42]/85 px-2.5 py-2 text-center border border-indigo-100 dark:border-indigo-500/15">
            <div className="text-[10px] text-slate-500 dark:text-indigo-200/65">Ore</div>
            <div className="text-sm font-bold font-mono text-slate-900 dark:text-white mt-0.5 truncate">
              {drive.power_on_hours > 0 ? `${drive.power_on_hours.toLocaleString('it-IT')}h` : 'N/D'}
            </div>
          </div>
        </div>

        {/* 4. Status Badge */}
        <div className="flex lg:justify-end lg:w-36 shrink-0">
          <span
            className={`inline-flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-bold border w-full lg:w-auto ${style.badge}`}
          >
            <StatusIcon className="w-3.5 h-3.5 shrink-0" />
            {style.label}
          </span>
        </div>
      </div>

      {/* Optional bottom alert strip */}
      {primaryIssue && (
        <div
          className={`text-xs px-3.5 py-2 rounded-xl border flex items-center gap-2 ${
            primaryIssue.severity === 'critical'
              ? 'bg-rose-500/10 border-rose-500/30 text-rose-600 dark:text-rose-300'
              : primaryIssue.severity === 'danger'
              ? 'bg-orange-500/10 border-orange-500/30 text-orange-600 dark:text-orange-300'
              : 'bg-slate-50 dark:bg-slate-800/80 border-slate-200/80 dark:border-slate-700/60 text-slate-700 dark:text-slate-300'
          }`}
        >
          <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
          <span className="font-medium">{primaryIssue.title}</span>
        </div>
      )}
    </button>
  );
};
