import React, { useEffect, useState } from 'react';
import { Bell, Check, Mail, MessageSquare, Save, Send, ShieldAlert, Trash2 } from 'lucide-react';
import { api, formatDateTime } from '../api';
import type { AlertLogEntry, AlertSettings } from '../types';

export const AlertsView: React.FC = () => {
  const [settings, setSettings] = useState<AlertSettings | null>(null);
  const [logs, setLogs] = useState<AlertLogEntry[]>([]);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [sendingReport, setSendingReport] = useState(false);
  const [clearingLogs, setClearingLogs] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  const load = async () => {
    const [s, l] = await Promise.all([api.getAlertSettings(), api.getAlertLogs()]);
    setSettings(s);
    setLogs(l);
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const showToast = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(null), 3500);
  };

  const handleSave = async () => {
    if (!settings) return;
    setSaving(true);
    try {
      const saved = await api.saveAlertSettings(settings);
      setSettings(saved);
      showToast('Impostazioni notifiche salvate correttamente.');
    } finally {
      setSaving(false);
    }
  };

  const handleTest = async () => {
    setTesting(true);
    try {
      const res = await api.sendTestAlert();
      setLogs((prev) => [res.entry, ...prev]);
      showToast(`Notifica di test inviata (${res.channels_sent.join(', ') || 'log locale'}).`);
    } finally {
      setTesting(false);
    }
  };

  const handleSendReport = async () => {
    setSendingReport(true);
    try {
      const res = await api.sendFullReportAlert();
      setLogs((prev) => [res.entry, ...prev]);
      showToast(
        `Report completo di ${res.drives_count} dischi inviato su: ${res.channels_sent.join(', ') || 'log locale'}.`
      );
    } finally {
      setSendingReport(false);
    }
  };

  const handleAck = async (id: number) => {
    await api.ackAlert(id);
    setLogs((prev) => prev.map((a) => (a.id === id ? { ...a, acknowledged: true } : a)));
  };

  if (!settings) {
    return <div className="p-8 text-sm text-slate-500">Caricamento configurazione notifiche...</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Notifiche & Alerting Proattivo</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Ricevi avvisi automatici su Email, Telegram, Discord o Browser in caso di anomalie o surriscaldamento.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <button
            onClick={handleSendReport}
            disabled={sendingReport}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-bold bg-gradient-to-r from-[#6366f1] to-[#7c3aed] hover:from-[#5558e6] hover:to-[#6d28d9] text-white shadow-md shadow-indigo-500/25 disabled:opacity-50"
          >
            <Send className="w-4 h-4" />
            {sendingReport ? 'Invio report...' : 'Invia Report Dischi Ora'}
          </button>
          <button
            onClick={handleTest}
            disabled={testing}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-semibold bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 hover:bg-slate-50 dark:hover:bg-slate-800"
          >
            <Send className="w-4 h-4 text-sky-500" />
            {testing ? 'Invio...' : 'Invia Test'}
          </button>
          <button
            onClick={handleSave}
            disabled={saving}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold bg-emerald-500 hover:bg-emerald-600 text-white"
          >
            <Save className="w-4 h-4" />
            {saving ? 'Salvataggio...' : 'Salva Configurazione'}
          </button>
        </div>
      </div>

      {toast && (
        <div className="p-3.5 rounded-xl bg-emerald-500/15 border border-emerald-500/30 text-emerald-600 dark:text-emerald-400 text-xs font-semibold">
          {toast}
        </div>
      )}

      {/* Thermal Thresholds */}
      <div className="rounded-2xl p-5 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <ShieldAlert className="w-5 h-5 text-amber-500" />
            <h2 className="font-bold text-base">Soglie Termiche & Condizioni di Allarme</h2>
          </div>
          <label className="inline-flex items-center gap-2 text-xs font-semibold cursor-pointer">
            <input
              type="checkbox"
              checked={settings.enabled}
              onChange={(e) => setSettings({ ...settings, enabled: e.target.checked })}
              className="rounded text-sky-500"
            />
            Sistema Alerting Attivo
          </label>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
          <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 space-y-2">
            <div className="font-bold">HDD Meccanici (°C)</div>
            <div className="flex gap-2">
              <label className="flex-1">
                <span className="text-slate-400">Avviso</span>
                <input
                  type="number"
                  value={settings.hdd_temp_warn}
                  onChange={(e) => setSettings({ ...settings, hdd_temp_warn: Number(e.target.value) })}
                  className="mt-1 w-full px-2.5 py-1.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 font-mono"
                />
              </label>
              <label className="flex-1">
                <span className="text-slate-400">Critico</span>
                <input
                  type="number"
                  value={settings.hdd_temp_crit}
                  onChange={(e) => setSettings({ ...settings, hdd_temp_crit: Number(e.target.value) })}
                  className="mt-1 w-full px-2.5 py-1.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 font-mono"
                />
              </label>
            </div>
          </div>

          <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 space-y-2">
            <div className="font-bold">SSD SATA (°C)</div>
            <div className="flex gap-2">
              <label className="flex-1">
                <span className="text-slate-400">Avviso</span>
                <input
                  type="number"
                  value={settings.ssd_temp_warn}
                  onChange={(e) => setSettings({ ...settings, ssd_temp_warn: Number(e.target.value) })}
                  className="mt-1 w-full px-2.5 py-1.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 font-mono"
                />
              </label>
              <label className="flex-1">
                <span className="text-slate-400">Critico</span>
                <input
                  type="number"
                  value={settings.ssd_temp_crit}
                  onChange={(e) => setSettings({ ...settings, ssd_temp_crit: Number(e.target.value) })}
                  className="mt-1 w-full px-2.5 py-1.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 font-mono"
                />
              </label>
            </div>
          </div>

          <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 space-y-2">
            <div className="font-bold">SSD NVMe M.2 (°C)</div>
            <div className="flex gap-2">
              <label className="flex-1">
                <span className="text-slate-400">Avviso</span>
                <input
                  type="number"
                  value={settings.nvme_temp_warn}
                  onChange={(e) => setSettings({ ...settings, nvme_temp_warn: Number(e.target.value) })}
                  className="mt-1 w-full px-2.5 py-1.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 font-mono"
                />
              </label>
              <label className="flex-1">
                <span className="text-slate-400">Critico</span>
                <input
                  type="number"
                  value={settings.nvme_temp_crit}
                  onChange={(e) => setSettings({ ...settings, nvme_temp_crit: Number(e.target.value) })}
                  className="mt-1 w-full px-2.5 py-1.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 font-mono"
                />
              </label>
            </div>
          </div>
        </div>
      </div>

      {/* Channels Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 text-xs">
        {/* Email SMTP */}
        <div className="rounded-2xl p-5 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 font-bold text-sm">
              <Mail className="w-4 h-4 text-sky-500" /> Email (SMTP)
            </div>
            <input
              type="checkbox"
              checked={settings.smtp_enabled}
              onChange={(e) => setSettings({ ...settings, smtp_enabled: e.target.checked })}
            />
          </div>
          <input
            placeholder="Host SMTP (es. smtp.gmail.com)"
            value={settings.smtp_host}
            onChange={(e) => setSettings({ ...settings, smtp_host: e.target.value })}
            className="w-full px-3 py-2 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700"
          />
          <div className="flex gap-2">
            <input
              placeholder="Utente / Email"
              value={settings.smtp_user}
              onChange={(e) => setSettings({ ...settings, smtp_user: e.target.value })}
              className="flex-1 px-3 py-2 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700"
            />
            <input
              type="number"
              placeholder="Porta"
              value={settings.smtp_port}
              onChange={(e) => setSettings({ ...settings, smtp_port: Number(e.target.value) })}
              className="w-20 px-3 py-2 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 font-mono"
            />
          </div>
          <input
            type="password"
            placeholder="Password / App Password"
            value={settings.smtp_password}
            onChange={(e) => setSettings({ ...settings, smtp_password: e.target.value })}
            className="w-full px-3 py-2 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700"
          />
          <input
            placeholder="Destinatario avvisi (es. admin@dominio.it)"
            value={settings.smtp_to}
            onChange={(e) => setSettings({ ...settings, smtp_to: e.target.value })}
            className="w-full px-3 py-2 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700"
          />
        </div>

        {/* Telegram */}
        <div className="rounded-2xl p-5 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 font-bold text-sm">
              <MessageSquare className="w-4 h-4 text-sky-400" /> Telegram Bot
            </div>
            <input
              type="checkbox"
              checked={settings.telegram_enabled}
              onChange={(e) => setSettings({ ...settings, telegram_enabled: e.target.checked })}
            />
          </div>
          <input
            type="password"
            placeholder="Bot Token (@BotFather)"
            value={settings.telegram_bot_token}
            onChange={(e) => setSettings({ ...settings, telegram_bot_token: e.target.value })}
            className="w-full px-3 py-2 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 font-mono"
          />
          <input
            placeholder="Chat ID (es. 123456789)"
            value={settings.telegram_chat_id}
            onChange={(e) => setSettings({ ...settings, telegram_chat_id: e.target.value })}
            className="w-full px-3 py-2 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 font-mono"
          />
          <p className="text-[11px] text-slate-400 leading-relaxed">
            Crea un bot con @BotFather su Telegram e inserisci qui token e Chat ID per ricevere notifiche istantanee su smartphone.
          </p>
        </div>

        {/* Discord & Browser Push */}
        <div className="rounded-2xl p-5 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 font-bold text-sm">
              <Bell className="w-4 h-4 text-indigo-400" /> Discord & Browser
            </div>
            <input
              type="checkbox"
              checked={settings.discord_enabled}
              onChange={(e) => setSettings({ ...settings, discord_enabled: e.target.checked })}
            />
          </div>
          <input
            placeholder="Discord Webhook URL"
            value={settings.discord_webhook_url}
            onChange={(e) => setSettings({ ...settings, discord_webhook_url: e.target.value })}
            className="w-full px-3 py-2 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 font-mono"
          />
          <label className="flex items-center gap-2 pt-2 cursor-pointer">
            <input
              type="checkbox"
              checked={settings.browser_push_enabled}
              onChange={(e) => setSettings({ ...settings, browser_push_enabled: e.target.checked })}
            />
            <span>Abilita notifiche in-app & Browser Push</span>
          </label>
          <label className="flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={settings.alert_on_bad_sectors}
              onChange={(e) => setSettings({ ...settings, alert_on_bad_sectors: e.target.checked })}
            />
            <span>Avvisa su nuovi settori danneggiati</span>
          </label>
        </div>
      </div>

      {/* Alert Logs */}
      <div className="rounded-2xl p-5 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="font-bold text-base">Registro Avvisi Recenti</h2>
          {logs.length > 0 && (
            <button
              type="button"
              disabled={clearingLogs}
              onClick={async () => {
                if (!window.confirm('Vuoi eliminare tutta la cronologia del registro avvisi recenti?')) return;
                setClearingLogs(true);
                try {
                  await api.clearAlertLogs();
                  setLogs([]);
                  showToast('Cronologia del registro avvisi eliminata.');
                } finally {
                  setClearingLogs(false);
                }
              }}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-bold bg-rose-500/10 hover:bg-rose-500 text-rose-600 dark:text-rose-400 hover:text-white border border-rose-500/25 disabled:opacity-50 transition-colors"
            >
              <Trash2 className="w-3.5 h-3.5" />
              {clearingLogs ? 'Eliminazione...' : 'Elimina Cronologia'}
            </button>
          )}
        </div>
        {logs.length === 0 ? (
          <p className="text-xs text-slate-500">Nessun avviso registrato finora.</p>
        ) : (
          <div className="space-y-2">
            {logs.map((a) => (
              <div
                key={a.id}
                className={`p-3.5 rounded-xl border flex flex-wrap items-center justify-between gap-3 ${
                  a.acknowledged
                    ? 'bg-slate-50/50 dark:bg-slate-800/30 border-slate-200 dark:border-slate-800 opacity-65'
                    : 'bg-slate-50 dark:bg-slate-800/70 border-slate-200 dark:border-slate-700'
                }`}
              >
                <div>
                  <div className="flex items-center gap-2 text-xs">
                    <span
                      className={`px-2 py-0.5 rounded-full font-bold uppercase text-[10px] ${
                        a.severity === 'critical'
                          ? 'bg-rose-500/15 text-rose-500'
                          : a.severity === 'danger'
                          ? 'bg-orange-500/15 text-orange-500'
                          : 'bg-amber-500/15 text-amber-500'
                      }`}
                    >
                      {a.severity}
                    </span>
                    <span className="font-bold text-slate-900 dark:text-white">{a.title}</span>
                    <span className="text-slate-400 font-mono">{formatDateTime(a.timestamp)}</span>
                  </div>
                  <p className="text-xs text-slate-600 dark:text-slate-300 mt-1">{a.message}</p>
                </div>
                {!a.acknowledged && (
                  <button
                    onClick={() => handleAck(a.id)}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs font-semibold bg-emerald-500/15 text-emerald-500 hover:bg-emerald-500/25"
                  >
                    <Check className="w-3.5 h-3.5" /> Presa visione
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
