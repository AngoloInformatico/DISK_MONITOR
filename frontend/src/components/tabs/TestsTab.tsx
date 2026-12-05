import React, { useEffect, useRef, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Gauge,
  Layers,
  Play,
  ScanLine,
  ShieldCheck,
  Square,
  Terminal,
  Trash2,
  Truck,
  XCircle,
  Zap,
} from 'lucide-react';
import { api, formatDateTime } from '../../api';
import type { DriveInfo, TestJobStatus, TestType } from '../../types';
import { DefragModal } from './DefragModal';

interface TestsTabProps {
  drive: DriveInfo;
}

const TEST_CARDS: Array<{
  type: TestType;
  title: string;
  duration: string;
  command: string;
  description: string;
  icon: React.FC<{ className?: string }>;
  ataOnly?: boolean;
}> = [
  {
    type: 'short',
    title: 'Test Rapido (Short Self-Test)',
    duration: '~2 minuti',
    command: 'smartctl -t short',
    description: 'Controlla elettronica, testine/controller e una porzione campionaria del disco.',
    icon: Zap,
  },
  {
    type: 'long',
    title: 'Test Approfondito (Extended)',
    duration: '1–4 ore',
    command: 'smartctl -t long',
    description: 'Scansiona l’intera superficie alla ricerca di settori danneggiati o instabili.',
    icon: ShieldCheck,
  },
  {
    type: 'conveyance',
    title: 'Test di Trasporto (Conveyance)',
    duration: '~5 minuti',
    command: 'smartctl -t conveyance',
    description: 'Verifica eventuali danni meccanici subiti durante il trasporto (solo ATA/SATA).',
    icon: Truck,
    ataOnly: true,
  },
  {
    type: 'badblocks',
    title: 'Scansione Superficie (Read-Only)',
    duration: 'Lungo (Non distruttivo)',
    command: 'badblocks -sv',
    description: 'Verifica la leggibilità di ogni singolo blocco senza cancellare alcun dato.',
    icon: ScanLine,
  },
  {
    type: 'benchmark',
    title: 'Benchmark Prestazioni Lettura',
    duration: '~15 secondi',
    command: 'hdparm -tT / fio',
    description: 'Misura velocità sequenziale (MB/s) e IOPS casuali 4K rispetto alle specifiche.',
    icon: Gauge,
  },
  {
    type: 'defrag',
    title: 'Deframmentazione Rapida HDD',
    duration: 'Alta Priorità',
    command: 'defrag /H / btrfs / e4defrag',
    description: 'Compatta e riordina i cluster frammentati su HDD meccanici locali e ZimaOS. Disabilitato su SSD/NVMe.',
    icon: Layers,
  },
];

export const TestsTab: React.FC<TestsTabProps> = ({ drive }) => {
  const [activeJob, setActiveJob] = useState<TestJobStatus | null>(null);
  const [history, setHistory] = useState<TestJobStatus[]>([]);
  const [starting, setStarting] = useState<TestType | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [defragWarningOpen, setDefragWarningOpen] = useState(false);
  const [defragModalOpen, setDefragModalOpen] = useState(false);
  const esRef = useRef<EventSource | null>(null);
  const logEndRef = useRef<HTMLDivElement | null>(null);

  const isSsdOrNvme = drive.drive_type === 'SSD_SATA' || drive.drive_type === 'NVME';
  const isCompromised =
    !drive.smart_passed ||
    drive.pending_sectors > 0 ||
    drive.offline_uncorrectable > 0 ||
    drive.advisor?.level === 'CRITICO' ||
    drive.advisor?.level === 'PERICOLO';

  const loadHistory = async () => {
    try {
      const [act, hist] = await Promise.all([
        api.getActiveTests(drive.id),
        api.getTestHistory(drive.id),
      ]);
      setHistory(hist);
      const running = act.find((j) => j.status === 'running');
      if (running) {
        setActiveJob(running);
        subscribeToJob(running.job_id);
      }
    } catch {
      // ignore
    }
  };

  const subscribeToJob = (jobId: string) => {
    if (esRef.current) {
      esRef.current.close();
    }
    const es = new EventSource(api.testStreamUrl(jobId));
    esRef.current = es;
    es.onmessage = (evt) => {
      try {
        const updated = JSON.parse(evt.data) as TestJobStatus;
        setActiveJob(updated);
        if (updated.status !== 'running') {
          es.close();
          esRef.current = null;
          api.getTestHistory(drive.id).then(setHistory).catch(() => {});
        }
      } catch {
        // ignore parse errors
      }
    };
    es.onerror = () => {
      es.close();
      esRef.current = null;
    };
  };

  useEffect(() => {
    loadHistory();
    return () => {
      if (esRef.current) {
        esRef.current.close();
        esRef.current = null;
      }
    };
  }, [drive.id]);

  useEffect(() => {
    logEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [activeJob?.logs.length]);

  const handleStart = async (testType: TestType, bypassDefragWarn = false) => {
    if (testType === 'defrag') {
      if (isSsdOrNvme) return;
      if (isCompromised && !bypassDefragWarn) {
        setDefragWarningOpen(true);
        return;
      }
    }
    setDefragWarningOpen(false);
    setError(null);
    setStarting(testType);
    try {
      const job = await api.startTest(drive.id, testType);
      setActiveJob(job);
      if (testType === 'defrag') {
        setDefragModalOpen(true);
      }
      subscribeToJob(job.job_id);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Errore avvio test');
    } finally {
      setStarting(null);
    }
  };

  const handleAbort = async () => {
    if (!activeJob) return;
    try {
      const aborted = await api.abortTest(activeJob.job_id);
      setActiveJob(aborted);
      api.getTestHistory(drive.id).then(setHistory).catch(() => {});
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Errore interruzione test');
    }
  };

  const isRunning = activeJob?.status === 'running';

  return (
    <div className="space-y-6">
      {error && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-500 text-sm">
          {error}
        </div>
      )}

      {/* Test Launchers */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {TEST_CARDS.map((card) => {
          const Icon = card.icon;
          const isDefrag = card.type === 'defrag';
          const disabledByType = (card.ataOnly && drive.drive_type === 'NVME') || (isDefrag && isSsdOrNvme);
          return (
            <div
              key={card.type}
              className="rounded-2xl p-5 bg-white/90 dark:bg-[#181530] border border-indigo-200/70 dark:border-indigo-500/20 flex flex-col justify-between gap-4 shadow-sm"
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <div className={`p-2 rounded-xl ${isDefrag ? 'bg-violet-500/15 text-violet-500' : 'bg-indigo-500/15 text-indigo-500'}`}>
                    <Icon className="w-5 h-5" />
                  </div>
                  <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-slate-100 dark:bg-[#221e42] text-slate-500 dark:text-indigo-200/75">
                    {card.duration}
                  </span>
                </div>
                <h3 className="font-bold text-sm text-slate-900 dark:text-white mt-3">{card.title}</h3>
                <p className="text-xs text-slate-500 dark:text-indigo-200/70 mt-1 leading-relaxed">
                  {card.description}
                </p>
                <div className="mt-2 text-[11px] font-mono text-slate-400">
                  $ {card.command} {drive.device_path}
                </div>
              </div>

              <button
                onClick={() => handleStart(card.type)}
                disabled={isRunning || starting !== null || disabledByType}
                className={`w-full inline-flex items-center justify-center gap-2 px-4 py-2 rounded-xl text-xs font-bold text-white disabled:opacity-40 disabled:cursor-not-allowed transition-all ${
                  isDefrag
                    ? 'bg-gradient-to-r from-[#6366f1] to-[#7c3aed] hover:from-[#5558e6] hover:to-[#6d28d9] shadow-md shadow-indigo-500/25'
                    : 'bg-sky-500 hover:bg-sky-600'
                }`}
              >
                <Play className="w-3.5 h-3.5" />
                {isDefrag && isSsdOrNvme
                  ? 'Disabilitato su SSD / NVMe'
                  : disabledByType
                  ? 'Solo Dischi ATA/SATA'
                  : starting === card.type
                  ? 'Avvio...'
                  : isDefrag
                  ? 'Avvia Defrag'
                  : 'Avvia Test'}
              </button>
            </div>
          );
        })}
      </div>

      {/* Live Progress & Terminal Log */}
      {activeJob && (
        <div className="rounded-2xl p-5 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <Terminal className="w-5 h-5 text-sky-500" />
              <div>
                <h3 className="font-bold text-sm">
                  Esecuzione Live: <span className="uppercase">{activeJob.test_type}</span>
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Job ID: <span className="font-mono">{activeJob.job_id}</span>
                  {activeJob.eta_seconds ? ` • Stima rimanente: ~${activeJob.eta_seconds}s` : ''}
                </p>
              </div>
            </div>

            <div className="flex items-center gap-3">
              <span
                className={`text-xs font-bold uppercase px-2.5 py-1 rounded-full ${
                  activeJob.status === 'running'
                    ? 'bg-sky-500/15 text-sky-500'
                    : activeJob.status === 'completed'
                    ? 'bg-emerald-500/15 text-emerald-500'
                    : 'bg-rose-500/15 text-rose-500'
                }`}
              >
                {activeJob.status}
              </span>
              {isRunning && (
                <button
                  onClick={handleAbort}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold bg-rose-500 hover:bg-rose-600 text-white transition-colors"
                >
                  <Square className="w-3.5 h-3.5" />
                  Interrompi (Abort)
                </button>
              )}
            </div>
          </div>

          {/* Progress Bar */}
          <div>
            <div className="flex justify-between text-xs mb-1 font-mono">
              <span>Avanzamento</span>
              <span>{activeJob.progress_percent}%</span>
            </div>
            <div className="h-3 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
              <div
                className={`h-full rounded-full transition-all duration-300 ${
                  activeJob.status === 'failed'
                    ? 'bg-rose-500'
                    : activeJob.status === 'completed'
                    ? 'bg-emerald-500'
                    : 'bg-sky-500'
                }`}
                style={{ width: `${activeJob.progress_percent}%` }}
              />
            </div>
          </div>

          {/* Benchmark metrics if present */}
          {activeJob.metrics && Object.keys(activeJob.metrics).length > 0 && (
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              {activeJob.metrics.sequential_read_mb_s !== undefined && (
                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800">
                  <div className="text-[11px] text-slate-400">Lettura Sequenziale</div>
                  <div className="text-lg font-bold font-mono text-sky-500">
                    {activeJob.metrics.sequential_read_mb_s} MB/s
                  </div>
                </div>
              )}
              {activeJob.metrics.random_4k_iops !== undefined && (
                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800">
                  <div className="text-[11px] text-slate-400">Casuale 4K</div>
                  <div className="text-lg font-bold font-mono text-indigo-500">
                    {Number(activeJob.metrics.random_4k_iops).toLocaleString('it-IT')} IOPS
                  </div>
                </div>
              )}
              {activeJob.metrics.nominal_mb_s !== undefined && (
                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800">
                  <div className="text-[11px] text-slate-400">Specifica Nominale</div>
                  <div className="text-lg font-bold font-mono">{activeJob.metrics.nominal_mb_s} MB/s</div>
                </div>
              )}
              {activeJob.metrics.efficiency_percent !== undefined && (
                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800">
                  <div className="text-[11px] text-slate-400">Efficienza</div>
                  <div className="text-lg font-bold font-mono text-emerald-500">
                    {activeJob.metrics.efficiency_percent}%
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Terminal output */}
          <div className="rounded-xl bg-slate-950 text-slate-200 p-4 font-mono text-xs max-h-56 overflow-y-auto space-y-1 border border-slate-800">
            {activeJob.logs.map((line, i) => (
              <div key={i} className="leading-relaxed">
                {line}
              </div>
            ))}
            <div ref={logEndRef} />
          </div>
        </div>
      )}

      {/* Historical Tests */}
      <div className="rounded-2xl p-5 bg-white/90 dark:bg-[#181530] border border-indigo-200/70 dark:border-indigo-500/20 space-y-3">
        <div className="flex items-center justify-between gap-3">
          <h3 className="font-bold text-base">Storico Test Eseguiti</h3>
          {history.length > 0 && (
            <button
              type="button"
              onClick={async () => {
                await api.clearTestHistory(drive.id);
                setHistory([]);
              }}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold bg-rose-500/10 hover:bg-rose-500 text-rose-500 hover:text-white border border-rose-500/25 transition-colors"
              title="Cancella tutta la cronologia dei test per questo disco"
            >
              <Trash2 className="w-3.5 h-3.5" />
              Cancella Cronologia
            </button>
          )}
        </div>
        {history.length === 0 ? (
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Nessun test registrato per questo disco. Avviane uno qui sopra per iniziare.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-slate-800">
                <tr>
                  <th className="py-2 pr-3">Data</th>
                  <th className="py-2 pr-3">Tipo Test</th>
                  <th className="py-2 pr-3">Esito</th>
                  <th className="py-2">Riepilogo & Spiegazione</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {history.map((h) => {
                  const raw = h.summary || '';
                  const alreadyExplained = raw.includes('—') || raw.toLowerCase().includes('testina');
                  const extraPlain =
                    h.status === 'failed' && !alreadyExplained
                      ? raw.toLowerCase().includes('read test element') || raw.toLowerCase().includes('read failure')
                        ? 'Spiegazione: la testina non riesce a leggere una zona fisica della superficie del disco. Salva subito i file importanti su un altro disco ed evita test lunghi finché non hai fatto il backup.'
                        : raw.toLowerCase().includes('servo') || raw.toLowerCase().includes('seek')
                        ? 'Spiegazione: problema meccanico di posizionamento delle testine. Esegui subito un backup.'
                        : raw.toLowerCase().includes('error') || raw.toLowerCase().includes('fallito')
                        ? 'Spiegazione: il disco ha segnalato un errore durante il controllo. Verifica lo stato in Panoramica & Consigli e fai una copia di sicurezza.'
                        : null
                      : null;

                  return (
                    <tr key={h.job_id}>
                      <td className="py-2.5 pr-3 font-mono whitespace-nowrap align-top">{formatDateTime(h.started_at)}</td>
                      <td className="py-2.5 pr-3 uppercase font-semibold align-top">{h.test_type}</td>
                      <td className="py-2.5 pr-3 align-top">
                        <span
                          className={`inline-flex items-center gap-1 font-semibold ${
                            h.status === 'completed'
                              ? 'text-emerald-500'
                              : h.status === 'running'
                              ? 'text-sky-500'
                              : 'text-rose-500'
                          }`}
                        >
                          {h.status === 'completed' ? (
                            <CheckCircle2 className="w-3.5 h-3.5" />
                          ) : (
                            <XCircle className="w-3.5 h-3.5" />
                          )}
                          {h.status}
                        </span>
                      </td>
                      <td className="py-2.5 text-slate-600 dark:text-slate-300 space-y-1">
                        <div>{raw || '—'}</div>
                        {extraPlain && (
                          <div className="text-[11px] px-2.5 py-1.5 rounded-lg bg-rose-500/10 border border-rose-500/25 text-rose-600 dark:text-rose-300 leading-relaxed">
                            {extraPlain}
                          </div>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Warning Modal for Compromised HDDs before Defrag */}
      {defragWarningOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
          <div className="w-full max-w-lg rounded-3xl bg-white dark:bg-[#181530] border border-rose-500/50 shadow-2xl p-6 space-y-4">
            <div className="flex items-start gap-3">
              <div className="p-3 rounded-2xl bg-rose-500/15 text-rose-500 shrink-0">
                <AlertTriangle className="w-7 h-7" />
              </div>
              <div>
                <h3 className="text-lg font-extrabold text-rose-600 dark:text-rose-400">
                  Attenzione: Disco Compromesso!
                </h3>
                <p className="text-xs text-slate-600 dark:text-indigo-100/80 mt-1.5 leading-relaxed">
                  Il disco <strong>{drive.vendor} {drive.model}</strong> presenta gravi errori fisici o settori danneggiati
                  ({drive.pending_sectors} pendenti, {drive.reallocated_sectors} riallocati).
                </p>
                <p className="text-xs font-semibold text-rose-600 dark:text-rose-300 mt-2 leading-relaxed">
                  Avviare la deframmentazione sottopone le testine a riscritture intense e potrebbe compromettere definitivamente il funzionamento del disco, causando la perdita irreversibile dei dati. Esegui prima un backup!
                </p>
              </div>
            </div>

            <div className="flex flex-wrap items-center justify-end gap-2.5 pt-2">
              <button
                type="button"
                onClick={() => setDefragWarningOpen(false)}
                className="px-4 py-2 rounded-xl text-xs font-bold bg-gradient-to-r from-[#6366f1] to-[#7c3aed] text-white shadow-md"
              >
                Annulla (Consigliato)
              </button>
              <button
                type="button"
                onClick={() => handleStart('defrag', true)}
                className="px-4 py-2 rounded-xl text-xs font-bold bg-rose-500/15 hover:bg-rose-500 text-rose-500 hover:text-white border border-rose-500/35 transition-colors"
              >
                Procedi comunque a mio rischio
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Modern Animated Defrag Window */}
      <DefragModal
        open={defragModalOpen}
        drive={drive}
        job={activeJob?.test_type === 'defrag' ? activeJob : null}
        onAbort={handleAbort}
        onClose={() => setDefragModalOpen(false)}
      />
    </div>
  );
};
