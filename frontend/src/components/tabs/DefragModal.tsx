import React, { useEffect, useMemo, useState } from 'react';
import { CheckCircle2, Layers, Square, X, XCircle } from 'lucide-react';
import type { DriveInfo, TestJobStatus } from '../../types';

interface DefragModalProps {
  open: boolean;
  drive: DriveInfo;
  job: TestJobStatus | null;
  onAbort: () => void;
  onClose: () => void;
}

type BlockState = 'free' | 'fragmented' | 'moving' | 'optimized';

export const DefragModal: React.FC<DefragModalProps> = ({ open, drive, job, onAbort, onClose }) => {
  const [tick, setTick] = useState(0);
  const isRunning = job?.status === 'running';
  const progress = job?.progress_percent ?? 0;

  // Smooth animation tick while defrag is running
  useEffect(() => {
    if (!open || !isRunning) return;
    const id = window.setInterval(() => {
      setTick((t) => (t + 1) % 10000);
    }, 180);
    return () => window.clearInterval(id);
  }, [open, isRunning]);

  // 160-block (16x10) visual disk cluster map that progressively compacts & optimizes
  const blocks: BlockState[] = useMemo(() => {
    const total = 160;
    const usedRatio =
      drive.capacity_bytes > 0
        ? Math.max(0.25, Math.min(0.88, drive.used_bytes / drive.capacity_bytes))
        : 0.65;
    const usedCount = Math.round(total * usedRatio);
    const optimizedCount = Math.round((progress / 100) * usedCount);

    // Deterministic pseudo-random scattered fragmented blocks before optimization
    const arr: BlockState[] = new Array(total).fill('free');
    for (let i = 0; i < total; i++) {
      if (i < optimizedCount) {
        arr[i] = 'optimized';
      } else if (isRunning && i >= optimizedCount && i < optimizedCount + 4 && i < total) {
        arr[i] = 'moving';
      } else {
        // Scattered remaining fragmented clusters that shrink as progress rises
        const hash = (i * 37 + 13) % 100;
        const remainingRatio = Math.max(0, (usedCount - optimizedCount) / Math.max(1, total - optimizedCount));
        if (hash < remainingRatio * 100) {
          arr[i] = isRunning && (i + tick) % 17 === 0 ? 'moving' : 'fragmented';
        } else {
          arr[i] = 'free';
        }
      }
    }
    return arr;
  }, [drive.capacity_bytes, drive.used_bytes, progress, isRunning, tick]);

  if (!open || !job) return null;

  const blockClasses: Record<BlockState, string> = {
    optimized:
      'bg-gradient-to-br from-emerald-400 to-indigo-500 shadow-[0_0_8px_rgba(52,211,153,0.45)] scale-100',
    moving:
      'bg-gradient-to-br from-sky-300 to-violet-400 shadow-[0_0_12px_rgba(56,189,248,0.85)] scale-110 animate-pulse',
    fragmented: 'bg-amber-500/80 dark:bg-amber-400/75',
    free: 'bg-slate-200/80 dark:bg-[#231f45]/75',
  };

  const radius = 38;
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference - (progress / 100) * circumference;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-md p-4">
      <div className="w-full max-w-2xl rounded-3xl bg-white dark:bg-[#141129] border border-indigo-300/60 dark:border-indigo-500/30 shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="px-6 py-4 bg-gradient-to-r from-[#6366f1] via-[#6d5ce7] to-[#7c3aed] text-white flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-2xl bg-white/20 backdrop-blur-sm">
              <Layers className="w-5 h-5" />
            </div>
            <div>
              <h2 className="font-extrabold text-base tracking-tight">Deframmentazione Rapida HDD</h2>
              <p className="text-xs text-indigo-100 font-mono">
                {drive.vendor} {drive.model} • {drive.device_path}
              </p>
            </div>
          </div>
          {!isRunning && (
            <button
              onClick={onClose}
              className="p-1.5 rounded-xl bg-white/15 hover:bg-white/25 transition-colors"
              title="Chiudi"
            >
              <X className="w-5 h-5" />
            </button>
          )}
        </div>

        {/* Body */}
        <div className="p-6 space-y-5">
          {/* Progress Ring + Status */}
          <div className="flex flex-col sm:flex-row items-center gap-5">
            <div className="relative w-24 h-24 shrink-0">
              <svg className="w-24 h-24 -rotate-90" viewBox="0 0 96 96">
                <circle
                  cx="48"
                  cy="48"
                  r={radius}
                  stroke="currentColor"
                  strokeWidth="8"
                  fill="none"
                  className="text-indigo-100 dark:text-[#231f45]"
                />
                <circle
                  cx="48"
                  cy="48"
                  r={radius}
                  stroke="url(#defragRingGrad)"
                  strokeWidth="8"
                  strokeLinecap="round"
                  fill="none"
                  strokeDasharray={circumference}
                  strokeDashoffset={dashOffset}
                  className="transition-all duration-300"
                />
                <defs>
                  <linearGradient id="defragRingGrad" x1="0%" y1="0%" x2="100%" y2="0%">
                    <stop offset="0%" stopColor="#38bdf8" />
                    <stop offset="50%" stopColor="#6366f1" />
                    <stop offset="100%" stopColor="#10b981" />
                  </linearGradient>
                </defs>
              </svg>
              <div className="absolute inset-0 flex items-center justify-center font-mono font-extrabold text-lg">
                {progress}%
              </div>
            </div>

            <div className="flex-1 text-center sm:text-left space-y-1">
              <div className="flex items-center justify-center sm:justify-start gap-2">
                {job.status === 'completed' ? (
                  <span className="inline-flex items-center gap-1.5 text-xs font-bold px-3 py-1 rounded-full bg-emerald-500/15 text-emerald-500 border border-emerald-500/30">
                    <CheckCircle2 className="w-4 h-4" /> Deframmentazione Completata
                  </span>
                ) : job.status === 'failed' || job.status === 'aborted' ? (
                  <span className="inline-flex items-center gap-1.5 text-xs font-bold px-3 py-1 rounded-full bg-rose-500/15 text-rose-500 border border-rose-500/30">
                    <XCircle className="w-4 h-4" /> {job.status === 'aborted' ? 'Annullata' : 'Interrotta con Errore'}
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-2 text-xs font-bold px-3 py-1 rounded-full bg-indigo-500/15 text-indigo-600 dark:text-indigo-300 border border-indigo-500/30">
                    <span className="w-2 h-2 rounded-full bg-sky-400 animate-ping" />
                    Ottimizzazione Cluster Alta Priorità in corso...
                  </span>
                )}
              </div>
              <p className="text-xs text-slate-600 dark:text-indigo-200/75 leading-relaxed pt-1">
                {job.summary ||
                  job.logs[job.logs.length - 1] ||
                  'Compattazione dei settori frammentati per velocizzare l’accesso ai file...'}
              </p>
            </div>
          </div>

          {/* Animated Cluster Map */}
          <div className="rounded-2xl p-4 bg-indigo-50/60 dark:bg-[#0e0c1f] border border-indigo-200/70 dark:border-indigo-500/20 space-y-3">
            <div className="grid grid-cols-16 gap-1.5" style={{ gridTemplateColumns: 'repeat(16, minmax(0, 1fr))' }}>
              {blocks.map((st, idx) => (
                <div
                  key={idx}
                  className={`h-3.5 rounded-[4px] transition-all duration-300 ${blockClasses[st]}`}
                />
              ))}
            </div>

            {/* Legend */}
            <div className="flex flex-wrap items-center justify-center gap-4 pt-1 text-[11px] text-slate-500 dark:text-indigo-200/70">
              <span className="inline-flex items-center gap-1.5">
                <span className="w-3 h-3 rounded bg-gradient-to-br from-emerald-400 to-indigo-500" />
                Ottimizzati
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="w-3 h-3 rounded bg-gradient-to-br from-sky-300 to-violet-400" />
                In spostamento
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="w-3 h-3 rounded bg-amber-500/80" />
                Frammentati
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="w-3 h-3 rounded bg-slate-200 dark:bg-[#231f45]" />
                Spazio libero
              </span>
            </div>
          </div>

          {/* Compact Live Log */}
          <div className="rounded-xl bg-slate-950 text-slate-200 p-3 font-mono text-[11px] max-h-28 overflow-y-auto space-y-0.5 border border-slate-800">
            {job.logs.slice(-6).map((ln, idx) => (
              <div key={idx} className="truncate">
                {ln}
              </div>
            ))}
          </div>

          {/* Footer Actions */}
          <div className="flex items-center justify-end gap-3 pt-1">
            {isRunning ? (
              <button
                type="button"
                onClick={onAbort}
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-2xl text-xs font-bold bg-rose-500 hover:bg-rose-600 text-white shadow-md shadow-rose-500/25 transition-colors"
              >
                <Square className="w-3.5 h-3.5" />
                Annulla Defrag
              </button>
            ) : (
              <button
                type="button"
                onClick={onClose}
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-2xl text-xs font-bold bg-gradient-to-r from-[#6366f1] to-[#7c3aed] hover:from-[#5558e6] hover:to-[#6d28d9] text-white shadow-md"
              >
                Chiudi Finestra
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
