import React, { useEffect, useState } from 'react';
import { CheckCircle2, Maximize2, Minimize2, Monitor, Power, Save, Sliders } from 'lucide-react';
import { api } from '../api';
import type { DesktopSettings } from '../types';

export const SettingsView: React.FC = () => {
  const [desktop, setDesktop] = useState<DesktopSettings>({
    autostart_windows: false,
    startup_mode: 'maximized',
    minimize_to_tray_on_close: true,
  });
  const [scanMinutes, setScanMinutes] = useState(5);
  const [isWindows, setIsWindows] = useState(true);
  const [saving, setSaving] = useState(false);
  const [feedback, setFeedback] = useState<{ ok: boolean; text: string } | null>(null);

  useEffect(() => {
    api
      .getDesktopSettings()
      .then((res) => {
        setDesktop(res.desktop);
        setScanMinutes(Math.max(1, Math.round(res.scan_interval_seconds / 60)));
        setIsWindows(res.is_windows);
      })
      .catch(() => {});
  }, []);

  const handleSave = async () => {
    setSaving(true);
    setFeedback(null);
    try {
      const [res] = await Promise.all([
        api.saveDesktopSettings(desktop),
        api.updateAppSettings({ scan_interval_seconds: Math.max(1, scanMinutes) * 60 }),
      ]);
      setDesktop(res.desktop);
      setFeedback({ ok: res.ok, text: res.message || 'Impostazioni salvate con successo.' });
    } catch (e) {
      setFeedback({ ok: false, text: e instanceof Error ? e.message : 'Errore salvataggio impostazioni' });
    } finally {
      setSaving(false);
    }
  };

  const startupOptions: Array<{
    id: 'maximized' | 'minimized' | 'systray';
    title: string;
    desc: string;
    icon: React.FC<{ className?: string }>;
  }> = [
    {
      id: 'maximized',
      title: 'Massimizzato',
      desc: 'Apre subito Disk Monitor a tutto schermo all’avvio.',
      icon: Maximize2,
    },
    {
      id: 'minimized',
      title: 'Minimizzato nella Barra',
      desc: 'Avvia la finestra ridotta a icona sulla barra delle applicazioni.',
      icon: Minimize2,
    },
    {
      id: 'systray',
      title: 'System Tray (Background)',
      desc: 'Avvia silenziosamente nell’area di notifica: esegue test programmati e invia avvisi Telegram senza aprire finestre.',
      icon: Monitor,
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Impostazioni Applicazione & Avvio Windows 11</h1>
          <p className="text-sm text-slate-500 dark:text-indigo-200/70">
            Configura l'esecuzione automatica in background affinché i test pianificati e le notifiche Telegram funzionino sempre.
          </p>
        </div>

        <button
          onClick={handleSave}
          disabled={saving}
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-2xl text-xs font-bold bg-gradient-to-r from-[#6366f1] to-[#7c3aed] hover:from-[#5558e6] hover:to-[#6d28d9] text-white shadow-md shadow-indigo-500/25 disabled:opacity-60"
        >
          <Save className="w-4 h-4" />
          {saving ? 'Salvataggio...' : 'Salva Impostazioni'}
        </button>
      </div>

      {feedback && (
        <div
          className={`p-4 rounded-2xl border text-xs font-semibold flex items-center gap-2 ${
            feedback.ok
              ? 'bg-emerald-500/15 border-emerald-500/30 text-emerald-600 dark:text-emerald-400'
              : 'bg-rose-500/15 border-rose-500/30 text-rose-500'
          }`}
        >
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          {feedback.text}
        </div>
      )}

      {/* Windows 11 Autostart */}
      <div className="rounded-2xl p-5 bg-white/90 dark:bg-[#181530] border border-indigo-200/70 dark:border-indigo-500/20 shadow-sm space-y-4">
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-start gap-3">
            <div className="p-2.5 rounded-xl bg-indigo-500/15 text-indigo-600 dark:text-indigo-300">
              <Power className="w-5 h-5" />
            </div>
            <div>
              <h2 className="font-bold text-base">Avvia automaticamente con Windows 11</h2>
              <p className="text-xs text-slate-500 dark:text-indigo-200/70 mt-1 max-w-2xl leading-relaxed">
                Registra Disk Monitor nell'Utilità di pianificazione di Windows con privilegi elevati all'accesso utente (senza richiesta UAC manuale), così il monitoraggio S.M.A.R.T., lo Scheduler e il bot Telegram restano sempre operativi.
              </p>
              {!isWindows && (
                <p className="text-xs text-amber-500 mt-1">Nota: opzione applicabile solo su sistemi Windows.</p>
              )}
            </div>
          </div>

          <label className="relative inline-flex items-center cursor-pointer shrink-0 mt-1">
            <input
              type="checkbox"
              checked={desktop.autostart_windows}
              onChange={(e) => setDesktop({ ...desktop, autostart_windows: e.target.checked })}
              className="sr-only peer"
            />
            <div className="w-12 h-6 bg-slate-300 dark:bg-slate-700 rounded-full peer peer-checked:bg-indigo-600 transition-colors after:content-[''] after:absolute after:top-0.5 after:left-0.5 after:bg-white after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:after:translate-x-6" />
          </label>
        </div>
      </div>

      {/* Startup Window Mode */}
      <div className="rounded-2xl p-5 bg-white/90 dark:bg-[#181530] border border-indigo-200/70 dark:border-indigo-500/20 shadow-sm space-y-4">
        <div>
          <h2 className="font-bold text-base">Modalità di avvio dell'applicazione</h2>
          <p className="text-xs text-slate-500 dark:text-indigo-200/70 mt-0.5">
            Scegli come deve apparire Disk Monitor quando viene lanciato (o all'avvio di Windows 11).
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {startupOptions.map((opt) => {
            const Icon = opt.icon;
            const selected = desktop.startup_mode === opt.id;
            return (
              <button
                key={opt.id}
                type="button"
                onClick={() => setDesktop({ ...desktop, startup_mode: opt.id })}
                className={`text-left p-4 rounded-2xl border transition-all flex flex-col gap-2 ${
                  selected
                    ? 'bg-indigo-500/15 border-indigo-500 ring-1 ring-indigo-500/40'
                    : 'bg-indigo-50/40 dark:bg-[#221e42]/70 border-indigo-200/60 dark:border-indigo-500/20 hover:border-indigo-400'
                }`}
              >
                <div className="flex items-center justify-between">
                  <div
                    className={`p-2 rounded-xl ${
                      selected ? 'bg-indigo-600 text-white' : 'bg-white dark:bg-[#181530] text-indigo-500'
                    }`}
                  >
                    <Icon className="w-4 h-4" />
                  </div>
                  {selected && (
                    <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-indigo-600 text-white">
                      Selezionato
                    </span>
                  )}
                </div>
                <div className="font-bold text-sm mt-1">{opt.title}</div>
                <p className="text-xs text-slate-500 dark:text-indigo-200/70 leading-relaxed">{opt.desc}</p>
              </button>
            );
          })}
        </div>
      </div>

      {/* Background System Tray Behavior + Scan Interval */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="rounded-2xl p-5 bg-white/90 dark:bg-[#181530] border border-indigo-200/70 dark:border-indigo-500/20 shadow-sm flex items-start justify-between gap-4">
          <div>
            <h2 className="font-bold text-sm">Mantieni in System Tray alla chiusura finestra (X)</h2>
            <p className="text-xs text-slate-500 dark:text-indigo-200/70 mt-1 leading-relaxed">
              Consigliato: chiudendo la finestra con la <strong>X</strong> il server resta attivo nell'icona vicino all'orologio per continuare test pianificati e avvisi Telegram. Per spegnere completamente l'app usa <strong>Chiudi App</strong> o il menu dell'icona nella tray.
            </p>
          </div>
          <label className="relative inline-flex items-center cursor-pointer shrink-0 mt-1">
            <input
              type="checkbox"
              checked={desktop.minimize_to_tray_on_close}
              onChange={(e) => setDesktop({ ...desktop, minimize_to_tray_on_close: e.target.checked })}
              className="sr-only peer"
            />
            <div className="w-12 h-6 bg-slate-300 dark:bg-slate-700 rounded-full peer peer-checked:bg-indigo-600 transition-colors after:content-[''] after:absolute after:top-0.5 after:left-0.5 after:bg-white after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:after:translate-x-6" />
          </label>
        </div>

        <div className="rounded-2xl p-5 bg-white/90 dark:bg-[#181530] border border-indigo-200/70 dark:border-indigo-500/20 shadow-sm space-y-3">
          <div className="flex items-center gap-2 font-bold text-sm">
            <Sliders className="w-4 h-4 text-indigo-500" />
            Intervallo Scansione Automatica in Background
          </div>
          <div className="flex items-center gap-3 text-xs">
            <span className="text-slate-500 dark:text-indigo-200/70">Controlla tutti i dischi ogni</span>
            <select
              value={scanMinutes}
              onChange={(e) => setScanMinutes(Number(e.target.value))}
              className="px-3 py-1.5 rounded-xl bg-indigo-50/70 dark:bg-[#221e42] border border-indigo-200 dark:border-indigo-500/25 font-mono font-bold"
            >
              <option value={1}>1 minuto</option>
              <option value={5}>5 minuti</option>
              <option value={15}>15 minuti</option>
              <option value={30}>30 minuti</option>
              <option value={60}>60 minuti</option>
            </select>
          </div>
          <p className="text-[11px] text-slate-400">
            Aggiorna temperature, grafici storici e controlla eventuali nuovi settori danneggiati o soglie termiche.
          </p>
        </div>
      </div>
    </div>
  );
};
