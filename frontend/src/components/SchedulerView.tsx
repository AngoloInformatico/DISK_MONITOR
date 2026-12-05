import React, { useEffect, useState } from 'react';
import { CalendarClock, Check, Pencil, Plus, Send, Trash2, X } from 'lucide-react';
import { api, formatDateTime } from '../api';
import type { DriveInfo, ScheduledJob, TestType } from '../types';

interface SchedulerViewProps {
  drives: DriveInfo[];
}

const WEEKDAYS = [
  { val: 0, label: 'Lunedì' },
  { val: 1, label: 'Martedì' },
  { val: 2, label: 'Mercoledì' },
  { val: 3, label: 'Giovedì' },
  { val: 4, label: 'Venerdì' },
  { val: 5, label: 'Sabato' },
  { val: 6, label: 'Domenica' },
];

function isoToLocalInputs(iso: string | null | undefined): { date: string; time: string } {
  const d = iso ? new Date(iso) : new Date();
  if (Number.isNaN(d.getTime())) {
    const now = new Date();
    return {
      date: now.toISOString().slice(0, 10),
      time: '02:00',
    };
  }
  const pad = (n: number) => String(n).padStart(2, '0');
  return {
    date: `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`,
    time: `${pad(d.getHours())}:${pad(d.getMinutes())}`,
  };
}

function localInputsToIso(dateStr: string, timeStr: string): { iso: string; utcHour: number; utcMinute: number } | null {
  if (!dateStr || !timeStr) return null;
  const local = new Date(`${dateStr}T${timeStr}:00`);
  if (Number.isNaN(local.getTime())) return null;
  return {
    iso: local.toISOString(),
    utcHour: local.getUTCHours(),
    utcMinute: local.getUTCMinutes(),
  };
}

export const SchedulerView: React.FC<SchedulerViewProps> = ({ drives }) => {
  const [jobs, setJobs] = useState<ScheduledJob[]>([]);
  const [name, setName] = useState('');
  const [driveId, setDriveId] = useState('ALL');
  const [testType, setTestType] = useState<TestType>('short');
  const [frequency, setFrequency] = useState<'daily' | 'weekly' | 'monthly'>('weekly');
  const [dayOfWeek, setDayOfWeek] = useState<number>(6);
  const [dayOfMonth, setDayOfMonth] = useState<number>(1);
  const [createDate, setCreateDate] = useState<string>('');
  const [createTime, setCreateTime] = useState<string>('02:00');
  const [notifyTelegram, setNotifyTelegram] = useState(true);

  // Editing state
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editName, setEditName] = useState('');
  const [editDriveId, setEditDriveId] = useState('ALL');
  const [editTestType, setEditTestType] = useState<TestType>('short');
  const [editFrequency, setEditFrequency] = useState<'daily' | 'weekly' | 'monthly'>('weekly');
  const [editDayOfWeek, setEditDayOfWeek] = useState<number>(6);
  const [editDayOfMonth, setEditDayOfMonth] = useState<number>(1);
  const [editDate, setEditDate] = useState('');
  const [editTime, setEditTime] = useState('02:00');
  const [editEnabled, setEditEnabled] = useState(true);
  const [editNotifyTelegram, setEditNotifyTelegram] = useState(true);
  const [savingEdit, setSavingEdit] = useState(false);

  const load = () => {
    api.getScheduledJobs().then(setJobs).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    const parsed = createDate ? localInputsToIso(createDate, createTime) : null;
    const [hStr, mStr] = (createTime || '02:00').split(':');
    const tmpLocal = new Date();
    tmpLocal.setHours(Number(hStr) || 0, Number(mStr) || 0, 0, 0);

    await api.createScheduledJob({
      name: name.trim(),
      drive_id: driveId,
      test_type: testType,
      frequency,
      day_of_week: frequency === 'weekly' ? dayOfWeek : null,
      day_of_month: frequency === 'monthly' ? dayOfMonth : null,
      hour: parsed ? parsed.utcHour : tmpLocal.getUTCHours(),
      minute: parsed ? parsed.utcMinute : tmpLocal.getUTCMinutes(),
      enabled: true,
      notify_telegram: notifyTelegram,
      next_run_at: parsed ? parsed.iso : null,
    });
    setName('');
    setCreateDate('');
    load();
  };

  const openEditor = (job: ScheduledJob) => {
    if (editingId === job.id) {
      setEditingId(null);
      return;
    }
    const { date, time } = isoToLocalInputs(job.next_run_at);
    setEditingId(job.id);
    setEditName(job.name);
    setEditDriveId(job.drive_id);
    setEditTestType(job.test_type);
    setEditFrequency((job.frequency as 'daily' | 'weekly' | 'monthly') || 'weekly');
    setEditDayOfWeek(job.day_of_week ?? 6);
    setEditDayOfMonth(job.day_of_month ?? 1);
    setEditDate(date);
    setEditTime(time);
    setEditEnabled(job.enabled);
    setEditNotifyTelegram(job.notify_telegram);
  };

  const handleSaveEdit = async (e: React.FormEvent, jobId: number) => {
    e.preventDefault();
    if (!editName.trim()) return;
    setSavingEdit(true);
    try {
      const parsed = localInputsToIso(editDate, editTime);
      const updated = await api.updateScheduledJob(jobId, {
        name: editName.trim(),
        drive_id: editDriveId,
        test_type: editTestType,
        frequency: editFrequency,
        day_of_week: editFrequency === 'weekly' ? editDayOfWeek : null,
        day_of_month: editFrequency === 'monthly' ? editDayOfMonth : null,
        hour: parsed ? parsed.utcHour : 2,
        minute: parsed ? parsed.utcMinute : 0,
        enabled: editEnabled,
        notify_telegram: editNotifyTelegram,
        next_run_at: parsed ? parsed.iso : null,
      });
      setJobs((prev) => prev.map((j) => (j.id === jobId ? updated : j)));
      setEditingId(null);
    } finally {
      setSavingEdit(false);
    }
  };

  const handleToggle = async (e: React.MouseEvent, job: ScheduledJob) => {
    e.stopPropagation();
    await api.toggleScheduledJob(job.id, !job.enabled);
    setJobs((prev) => prev.map((j) => (j.id === job.id ? { ...j, enabled: !j.enabled } : j)));
  };

  const handleToggleNotify = async (job: ScheduledJob) => {
    const nextVal = !job.notify_telegram;
    await api.toggleScheduledJobNotify(job.id, nextVal);
    setJobs((prev) => prev.map((j) => (j.id === job.id ? { ...j, notify_telegram: nextVal } : j)));
  };

  const handleDelete = async (e: React.MouseEvent, id: number) => {
    e.stopPropagation();
    await api.deleteScheduledJob(id);
    if (editingId === id) setEditingId(null);
    setJobs((prev) => prev.filter((j) => j.id !== id));
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Pianificatore Automatico Test</h1>
        <p className="text-sm text-slate-500 dark:text-indigo-200/70">
          Programma test automatici e clicca su qualsiasi pianificazione per modificarne data, orario, frequenza o invio su Telegram.
        </p>
      </div>

      {/* Create Form */}
      <form
        onSubmit={handleCreate}
        className="rounded-2xl p-5 bg-white/90 dark:bg-[#181530] border border-indigo-200/70 dark:border-indigo-500/20 shadow-sm space-y-4"
      >
        <div className="flex items-center gap-2 font-bold text-sm text-indigo-600 dark:text-indigo-300">
          <Plus className="w-4 h-4" /> Nuova Pianificazione Automatica
        </div>
        <div className="grid grid-cols-1 md:grid-cols-5 gap-3 text-xs">
          <input
            required
            placeholder="Nome attività (es. Controllo Notturno SSD)"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="md:col-span-2 px-3 py-2 rounded-xl bg-indigo-50/50 dark:bg-[#221e42] border border-indigo-200 dark:border-indigo-500/25"
          />
          <select
            value={driveId}
            onChange={(e) => setDriveId(e.target.value)}
            className="px-3 py-2 rounded-xl bg-indigo-50/50 dark:bg-[#221e42] border border-indigo-200 dark:border-indigo-500/25"
          >
            <option value="ALL">Tutti i Dischi</option>
            {drives.map((d) => (
              <option key={d.id} value={d.id}>
                {d.vendor} {d.model} ({d.device_path})
              </option>
            ))}
          </select>
          <select
            value={testType}
            onChange={(e) => setTestType(e.target.value as TestType)}
            className="px-3 py-2 rounded-xl bg-indigo-50/50 dark:bg-[#221e42] border border-indigo-200 dark:border-indigo-500/25"
          >
            <option value="short">Test Rapido (Short)</option>
            <option value="long">Test Approfondito (Long)</option>
            <option value="benchmark">Benchmark Lettura</option>
          </select>
          <select
            value={frequency}
            onChange={(e) => setFrequency(e.target.value as 'daily' | 'weekly' | 'monthly')}
            className="px-3 py-2 rounded-xl bg-indigo-50/50 dark:bg-[#221e42] border border-indigo-200 dark:border-indigo-500/25"
          >
            <option value="daily">Giornaliero</option>
            <option value="weekly">Settimanale</option>
            <option value="monthly">Mensile</option>
          </select>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-4 text-xs pt-1">
          <div className="flex flex-wrap items-center gap-3">
            {frequency === 'weekly' && (
              <label className="flex items-center gap-1.5">
                <span className="text-slate-500 dark:text-indigo-200/70">Giorno:</span>
                <select
                  value={dayOfWeek}
                  onChange={(e) => setDayOfWeek(Number(e.target.value))}
                  className="px-2.5 py-1.5 rounded-lg bg-indigo-50/50 dark:bg-[#221e42] border border-indigo-200 dark:border-indigo-500/25"
                >
                  {WEEKDAYS.map((w) => (
                    <option key={w.val} value={w.val}>
                      {w.label}
                    </option>
                  ))}
                </select>
              </label>
            )}
            {frequency === 'monthly' && (
              <label className="flex items-center gap-1.5">
                <span className="text-slate-500 dark:text-indigo-200/70">Giorno mese:</span>
                <input
                  type="number"
                  min={1}
                  max={28}
                  value={dayOfMonth}
                  onChange={(e) => setDayOfMonth(Number(e.target.value))}
                  className="w-16 px-2.5 py-1.5 rounded-lg bg-indigo-50/50 dark:bg-[#221e42] border border-indigo-200 dark:border-indigo-500/25 font-mono"
                />
              </label>
            )}

            <label className="flex items-center gap-1.5">
              <span className="text-slate-500 dark:text-indigo-200/70">Data (opz.):</span>
              <input
                type="date"
                value={createDate}
                onChange={(e) => setCreateDate(e.target.value)}
                className="px-2.5 py-1.5 rounded-lg bg-indigo-50/50 dark:bg-[#221e42] border border-indigo-200 dark:border-indigo-500/25 font-mono"
              />
            </label>

            <label className="flex items-center gap-1.5">
              <span className="text-slate-500 dark:text-indigo-200/70">Ora:</span>
              <input
                type="time"
                value={createTime}
                onChange={(e) => setCreateTime(e.target.value)}
                className="px-2.5 py-1.5 rounded-lg bg-indigo-50/50 dark:bg-[#221e42] border border-indigo-200 dark:border-indigo-500/25 font-mono"
              />
            </label>

            <label className="inline-flex items-center gap-2 cursor-pointer font-semibold text-slate-700 dark:text-indigo-100 ml-1">
              <input
                type="checkbox"
                checked={notifyTelegram}
                onChange={(e) => setNotifyTelegram(e.target.checked)}
                className="w-4 h-4 rounded accent-indigo-600"
              />
              <Send className="w-3.5 h-3.5 text-sky-500" />
              Invia su Telegram
            </label>
          </div>

          <button
            type="submit"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-bold bg-gradient-to-r from-[#6366f1] to-[#7c3aed] hover:from-[#5558e6] hover:to-[#6d28d9] text-white shadow-md shadow-indigo-500/25"
          >
            <CalendarClock className="w-4 h-4" /> Aggiungi Pianificazione
          </button>
        </div>
      </form>

      {/* Jobs List (Clickable to Edit) */}
      <div className="space-y-3">
        {jobs.map((job) => {
          const isEditing = editingId === job.id;
          return (
            <div
              key={job.id}
              className={`rounded-2xl bg-white/90 dark:bg-[#181530] border transition-all shadow-sm overflow-hidden ${
                isEditing
                  ? 'border-indigo-500 ring-1 ring-indigo-500/40'
                  : 'border-indigo-200/70 dark:border-indigo-500/20 hover:border-indigo-400/70'
              }`}
            >
              {/* Summary Row (click to open/close editor) */}
              <div
                onClick={() => openEditor(job)}
                className="p-4 flex flex-wrap items-center justify-between gap-4 cursor-pointer select-none"
                title="Clicca per modificare data, orario e opzioni"
              >
                <div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-bold text-sm">{job.name}</span>
                    <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-indigo-500/15 text-indigo-600 dark:text-indigo-300">
                      {job.test_type}
                    </span>
                    <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-slate-100 dark:bg-[#221e42] text-slate-500 dark:text-indigo-200/70">
                      {job.frequency}
                    </span>
                    <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-indigo-500 dark:text-indigo-300/80 ml-1">
                      <Pencil className="w-3 h-3" /> {isEditing ? 'In modifica' : 'Clicca per modificare'}
                    </span>
                  </div>
                  <div className="text-xs text-slate-500 dark:text-indigo-200/65 mt-1 font-mono">
                    Target: {job.drive_id} • Prossima esecuzione: {formatDateTime(job.next_run_at)}
                  </div>
                </div>

                <div className="flex items-center gap-2.5 flex-wrap">
                  <label
                    onClick={(e) => e.stopPropagation()}
                    className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-xl text-xs font-semibold cursor-pointer border transition-colors ${
                      job.notify_telegram
                        ? 'bg-sky-500/15 text-sky-600 dark:text-sky-300 border-sky-500/30'
                        : 'bg-slate-100 dark:bg-[#221e42] text-slate-500 dark:text-slate-400 border-transparent'
                    }`}
                    title="Invia automaticamente i dati di questo test al bot Telegram al termine"
                  >
                    <input
                      type="checkbox"
                      checked={job.notify_telegram}
                      onChange={() => handleToggleNotify(job)}
                      className="w-3.5 h-3.5 rounded accent-sky-500"
                    />
                    <Send className="w-3.5 h-3.5" />
                    Telegram
                  </label>

                  <button
                    type="button"
                    onClick={(e) => handleToggle(e, job)}
                    className={`px-3 py-1.5 rounded-xl text-xs font-bold transition-colors ${
                      job.enabled
                        ? 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400'
                        : 'bg-slate-100 dark:bg-[#221e42] text-slate-500'
                    }`}
                  >
                    {job.enabled ? 'Attivo' : 'Disattivato'}
                  </button>
                  <button
                    type="button"
                    onClick={(e) => handleDelete(e, job.id)}
                    className="p-2 rounded-xl text-slate-400 hover:text-rose-500 hover:bg-rose-500/10 transition-colors"
                    title="Elimina pianificazione"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>

              {/* Inline Edit Panel */}
              {isEditing && (
                <form
                  onSubmit={(e) => handleSaveEdit(e, job.id)}
                  className="px-4 pb-4 pt-3 border-t border-indigo-200/60 dark:border-indigo-500/20 bg-indigo-50/40 dark:bg-[#141129]/70 space-y-3 text-xs"
                >
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                    <label className="space-y-1">
                      <span className="text-[11px] font-semibold text-slate-500 dark:text-indigo-200/70">Nome</span>
                      <input
                        required
                        value={editName}
                        onChange={(e) => setEditName(e.target.value)}
                        className="w-full px-3 py-2 rounded-xl bg-white dark:bg-[#221e42] border border-indigo-200 dark:border-indigo-500/25"
                      />
                    </label>
                    <label className="space-y-1">
                      <span className="text-[11px] font-semibold text-slate-500 dark:text-indigo-200/70">Disco Target</span>
                      <select
                        value={editDriveId}
                        onChange={(e) => setEditDriveId(e.target.value)}
                        className="w-full px-3 py-2 rounded-xl bg-white dark:bg-[#221e42] border border-indigo-200 dark:border-indigo-500/25"
                      >
                        <option value="ALL">Tutti i Dischi</option>
                        {drives.map((d) => (
                          <option key={d.id} value={d.id}>
                            {d.vendor} {d.model} ({d.device_path})
                          </option>
                        ))}
                      </select>
                    </label>
                    <label className="space-y-1">
                      <span className="text-[11px] font-semibold text-slate-500 dark:text-indigo-200/70">Tipo Test</span>
                      <select
                        value={editTestType}
                        onChange={(e) => setEditTestType(e.target.value as TestType)}
                        className="w-full px-3 py-2 rounded-xl bg-white dark:bg-[#221e42] border border-indigo-200 dark:border-indigo-500/25"
                      >
                        <option value="short">Test Rapido (Short)</option>
                        <option value="long">Test Approfondito (Long)</option>
                        <option value="benchmark">Benchmark Lettura</option>
                      </select>
                    </label>
                    <label className="space-y-1">
                      <span className="text-[11px] font-semibold text-slate-500 dark:text-indigo-200/70">Frequenza</span>
                      <select
                        value={editFrequency}
                        onChange={(e) => setEditFrequency(e.target.value as 'daily' | 'weekly' | 'monthly')}
                        className="w-full px-3 py-2 rounded-xl bg-white dark:bg-[#221e42] border border-indigo-200 dark:border-indigo-500/25"
                      >
                        <option value="daily">Giornaliero</option>
                        <option value="weekly">Settimanale</option>
                        <option value="monthly">Mensile</option>
                      </select>
                    </label>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 items-end">
                    <label className="space-y-1">
                      <span className="text-[11px] font-semibold text-slate-500 dark:text-indigo-200/70">
                        Data prossima esecuzione
                      </span>
                      <input
                        type="date"
                        required
                        value={editDate}
                        onChange={(e) => setEditDate(e.target.value)}
                        className="w-full px-3 py-2 rounded-xl bg-white dark:bg-[#221e42] border border-indigo-200 dark:border-indigo-500/25 font-mono"
                      />
                    </label>

                    <label className="space-y-1">
                      <span className="text-[11px] font-semibold text-slate-500 dark:text-indigo-200/70">
                        Orario esecuzione (ora locale)
                      </span>
                      <input
                        type="time"
                        required
                        value={editTime}
                        onChange={(e) => setEditTime(e.target.value)}
                        className="w-full px-3 py-2 rounded-xl bg-white dark:bg-[#221e42] border border-indigo-200 dark:border-indigo-500/25 font-mono"
                      />
                    </label>

                    {editFrequency === 'weekly' && (
                      <label className="space-y-1">
                        <span className="text-[11px] font-semibold text-slate-500 dark:text-indigo-200/70">
                          Giorno settimana
                        </span>
                        <select
                          value={editDayOfWeek}
                          onChange={(e) => setEditDayOfWeek(Number(e.target.value))}
                          className="w-full px-3 py-2 rounded-xl bg-white dark:bg-[#221e42] border border-indigo-200 dark:border-indigo-500/25"
                        >
                          {WEEKDAYS.map((w) => (
                            <option key={w.val} value={w.val}>
                              {w.label}
                            </option>
                          ))}
                        </select>
                      </label>
                    )}

                    {editFrequency === 'monthly' && (
                      <label className="space-y-1">
                        <span className="text-[11px] font-semibold text-slate-500 dark:text-indigo-200/70">
                          Giorno del mese (1–28)
                        </span>
                        <input
                          type="number"
                          min={1}
                          max={28}
                          value={editDayOfMonth}
                          onChange={(e) => setEditDayOfMonth(Number(e.target.value))}
                          className="w-full px-3 py-2 rounded-xl bg-white dark:bg-[#221e42] border border-indigo-200 dark:border-indigo-500/25 font-mono"
                        />
                      </label>
                    )}

                    <div className="flex items-center justify-end gap-2 lg:col-start-4">
                      <button
                        type="button"
                        onClick={() => setEditingId(null)}
                        className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl font-semibold bg-white dark:bg-[#221e42] border border-indigo-200 dark:border-indigo-500/25 hover:bg-slate-100 dark:hover:bg-[#2d2856]"
                      >
                        <X className="w-3.5 h-3.5" /> Annulla
                      </button>
                      <button
                        type="submit"
                        disabled={savingEdit}
                        className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl font-bold bg-gradient-to-r from-[#6366f1] to-[#7c3aed] hover:from-[#5558e6] hover:to-[#6d28d9] text-white shadow-md shadow-indigo-500/25 disabled:opacity-50"
                      >
                        <Check className="w-3.5 h-3.5" /> {savingEdit ? 'Salvataggio...' : 'Salva'}
                      </button>
                    </div>
                  </div>
                </form>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
