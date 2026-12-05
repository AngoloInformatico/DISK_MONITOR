import React, { useEffect, useState } from 'react';
import {
  Bell,
  BookOpen,
  CalendarClock,
  Copyright,
  Cpu,
  LayoutDashboard,
  Moon,
  Power,
  Server,
  Settings,
  ShieldCheck,
  Sun,
} from 'lucide-react';
import { api } from './api';
import { AlertsView } from './components/AlertsView';
import { CopyrightView } from './components/CopyrightView';
import { Dashboard } from './components/Dashboard';
import { DriveDetail } from './components/DriveDetail';
import { GlossaryModal } from './components/GlossaryModal';
import { NodesView } from './components/NodesView';
import { SchedulerView } from './components/SchedulerView';
import { SettingsView } from './components/SettingsView';
import type { DashboardSummary, DriveInfo, GlossaryItem, RemoteNode, SshNode } from './types';
import { APP_VERSION } from './version';

type ViewId = 'dashboard' | 'alerts' | 'scheduler' | 'nodes' | 'settings' | 'copyright';

export default function App() {
  const [darkMode, setDarkMode] = useState<boolean>(() => {
    try {
      const saved = window.localStorage.getItem('disk_monitor_theme');
      if (saved === 'light') return false;
      if (saved === 'dark') return true;
    } catch {
      // ignore
    }
    return true;
  });
  const [view, setView] = useState<ViewId>('dashboard');
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [drives, setDrives] = useState<DriveInfo[]>([]);
  const [selectedDrive, setSelectedDrive] = useState<DriveInfo | null>(null);
  const [nodes, setNodes] = useState<RemoteNode[]>([]);
  const [sshNodes, setSshNodes] = useState<SshNode[]>([]);
  const [selectedNode, setSelectedNode] = useState<string>('ALL');
  const [glossary, setGlossary] = useState<GlossaryItem[]>([]);
  const [glossaryOpen, setGlossaryOpen] = useState(false);
  const [scanning, setScanning] = useState(false);
  const [switchingMode, setSwitchingMode] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const root = document.documentElement;
    if (darkMode) root.classList.add('dark');
    else root.classList.remove('dark');
    try {
      window.localStorage.setItem('disk_monitor_theme', darkMode ? 'dark' : 'light');
    } catch {
      // ignore
    }
  }, [darkMode]);

  const loadAll = async (nodeId = selectedNode) => {
    try {
      setError(null);
      const [sum, drvs, nds, sshNds] = await Promise.all([
        api.getDashboard(nodeId),
        api.getDrives(nodeId),
        api.getNodes(),
        api.getSshNodes(),
      ]);
      setSummary(sum);
      setDrives(drvs);
      setNodes(nds);
      setSshNodes(sshNds);
      setSelectedDrive((prev) => (prev ? drvs.find((d) => d.id === prev.id) || null : null));
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Impossibile contattare il backend API');
    }
  };

  useEffect(() => {
    loadAll(selectedNode);
    api.getGlossary().then(setGlossary).catch(() => {});
  }, [selectedNode]);

  const handleScan = async () => {
    setScanning(true);
    try {
      await api.triggerScan(selectedNode);
      await loadAll(selectedNode);
    } finally {
      setScanning(false);
    }
  };

  const handleToggleDemoMode = async () => {
    if (!summary) return;
    setSwitchingMode(true);
    try {
      await api.updateAppSettings({ demo_mode: !summary.demo_mode });
      setSelectedDrive(null);
      await loadAll(selectedNode);
    } finally {
      setSwitchingMode(false);
    }
  };

  const navItems: Array<{ id: ViewId; label: string; icon: React.FC<{ className?: string }>; badge?: number }> = [
    { id: 'dashboard', label: 'Dashboard Dischi', icon: LayoutDashboard, badge: drives.length || undefined },
    { id: 'alerts', label: 'Avvisi & Notifiche', icon: Bell },
    { id: 'scheduler', label: 'Pianificatore Test', icon: CalendarClock },
    { id: 'nodes', label: 'Multi-Nodo LAN', icon: Server },
    { id: 'settings', label: 'Impostazioni', icon: Settings },
    { id: 'copyright', label: 'Copyright & Info', icon: Copyright },
  ];

  return (
    <div className="min-h-screen flex flex-col lg:flex-row bg-gradient-to-br from-[#f2f0ff] via-[#f6f5ff] to-[#ebe8ff] dark:from-[#0e0c1f] dark:via-[#131129] dark:to-[#1a1636] text-slate-900 dark:text-slate-100 lg:p-3 lg:gap-4">
      {/* Floating Rounded Indigo-Violet Sidebar (CineStream Style) */}
      <aside className="lg:w-64 shrink-0 bg-gradient-to-b from-[#6366f1] via-[#6255e5] to-[#4f46e5] dark:from-[#4338ca] dark:via-[#3730a3] dark:to-[#2a2170] text-white lg:rounded-3xl shadow-xl shadow-indigo-900/20 dark:shadow-black/40 flex flex-col lg:sticky lg:top-3 lg:h-[calc(100vh-1.5rem)] overflow-hidden">
        {/* Brand Logo */}
        <div className="px-5 py-5 flex items-center gap-3">
          <img
            src="/icon.png"
            alt="Disk Monitor Logo"
            className="w-10 h-10 rounded-2xl shadow-lg ring-2 ring-white/25 shrink-0"
          />
          <div>
            <div className="font-extrabold text-base tracking-tight text-white">DiskMonitor</div>
            <div className="text-[10px] uppercase tracking-widest text-indigo-100/80 font-semibold">
              STORAGE SUITE • v{APP_VERSION}
            </div>
          </div>
        </div>

        {/* Navigation Pills */}
        <nav className="px-3.5 py-2 flex lg:flex-col gap-1.5 overflow-x-auto">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = view === item.id && !selectedDrive;
            return (
              <button
                key={item.id}
                onClick={() => {
                  setView(item.id);
                  setSelectedDrive(null);
                }}
                className={`flex items-center justify-between gap-2.5 px-4 py-2.5 rounded-2xl text-xs font-bold whitespace-nowrap transition-all ${
                  active
                    ? 'bg-white text-[#4f46e5] dark:text-[#3730a3] shadow-md shadow-indigo-950/20'
                    : 'text-indigo-50/85 hover:bg-white/15 hover:text-white'
                }`}
              >
                <span className="flex items-center gap-2.5">
                  <Icon className="w-4 h-4 shrink-0" />
                  {item.label}
                </span>
                {item.badge !== undefined && (
                  <span
                    className={`text-[10px] font-mono px-2 py-0.5 rounded-full ${
                      active ? 'bg-indigo-100 text-[#4f46e5]' : 'bg-white/20 text-white'
                    }`}
                  >
                    {item.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        {/* Bottom Frosted Status Card + Theme Switch */}
        <div className="mt-auto hidden lg:flex flex-col gap-3 p-4">
          <div className="rounded-2xl p-3.5 bg-white/12 backdrop-blur-md border border-white/20 space-y-2.5">
            <div className="flex items-center justify-between">
              <div className="p-1.5 rounded-xl bg-white/20">
                <ShieldCheck className="w-4 h-4 text-white" />
              </div>
              <span className="inline-flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wider text-emerald-200">
                <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
                Motore Attivo
              </span>
            </div>
            <div>
              <div className="text-xs font-bold text-white">Motore S.M.A.R.T. Pro</div>
              <p className="text-[11px] text-indigo-100/80 leading-relaxed mt-0.5">
                Monitoraggio dischi locali, temperature reali e nodi NAS ZimaOS via SSH.
              </p>
            </div>
            <button
              onClick={() => setGlossaryOpen(true)}
              className="w-full flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-xl text-[11px] font-bold bg-white/20 hover:bg-white/30 text-white transition-colors"
            >
              <BookOpen className="w-3.5 h-3.5" />
              Glossario S.M.A.R.T.
            </button>
          </div>

          {/* Theme Toggle Pill + Footer */}
          <div className="flex items-center justify-between px-1">
            <button
              onClick={() => setDarkMode((d) => !d)}
              className="inline-flex items-center gap-1.5 p-1 rounded-full bg-white/15 border border-white/20"
              title={darkMode ? 'Passa a Light Mode' : 'Passa a Dark Mode'}
            >
              <span
                className={`p-1.5 rounded-full transition-colors ${
                  !darkMode ? 'bg-white text-indigo-600 shadow' : 'text-white/70'
                }`}
              >
                <Sun className="w-3.5 h-3.5" />
              </span>
              <span
                className={`p-1.5 rounded-full transition-colors ${
                  darkMode ? 'bg-white text-indigo-700 shadow' : 'text-white/70'
                }`}
              >
                <Moon className="w-3.5 h-3.5" />
              </span>
            </button>
            <span className="text-[10px] font-mono text-indigo-100/75">
              {summary?.demo_mode ? 'DEMO' : 'LIVE HW'}
            </span>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Utility Bar */}
        <header className="sticky top-0 z-30 bg-white/75 dark:bg-[#17142e]/85 backdrop-blur-md border-b lg:border border-indigo-200/70 dark:border-indigo-500/20 lg:rounded-2xl px-4 sm:px-5 py-2.5 flex flex-wrap items-center justify-between gap-3 shadow-sm">
          <div className="flex items-center gap-2.5">
            <span className="text-xs font-semibold text-slate-500 dark:text-indigo-200/70">Nodo:</span>
            <select
              value={selectedNode}
              onChange={(e) => {
                setSelectedNode(e.target.value);
                setSelectedDrive(null);
              }}
              className="text-xs font-semibold px-3 py-1.5 rounded-xl bg-indigo-50/80 dark:bg-[#231f45] border border-indigo-200 dark:border-indigo-500/30 text-slate-800 dark:text-slate-100 focus:outline-none focus:ring-2 focus:ring-indigo-500"
            >
              <option value="ALL">Tutti i Nodi</option>
              <option value="local">Locale (Questo PC/Server)</option>
              {sshNodes.map((n) => (
                <option key={n.id} value={n.id}>
                  {n.name} — {n.host} (SSH)
                </option>
              ))}
              {nodes.map((n) => (
                <option key={n.id} value={n.id}>
                  {n.name} ({n.status})
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-center gap-2">
            {/* Demo / Live Hardware Toggle */}
            <button
              onClick={handleToggleDemoMode}
              disabled={switchingMode || !summary}
              title="Passa tra Modalità Demo (dati simulati) e Modalità Hardware Reale"
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-bold border transition-colors ${
                summary?.demo_mode
                  ? 'bg-amber-500/15 text-amber-600 dark:text-amber-300 border-amber-500/30 hover:bg-amber-500/25'
                  : 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-300 border-emerald-500/30 hover:bg-emerald-500/25'
              }`}
            >
              <Cpu className="w-3.5 h-3.5" />
              {switchingMode ? 'Cambio...' : summary?.demo_mode ? 'Modalità DEMO' : 'Hardware REALE'}
            </button>

            <button
              onClick={() => setGlossaryOpen(true)}
              className="lg:hidden p-2 rounded-xl bg-indigo-100 dark:bg-[#231f45] text-indigo-600 dark:text-indigo-300"
              title="Glossario S.M.A.R.T."
            >
              <BookOpen className="w-4 h-4" />
            </button>

            <button
              onClick={() => setDarkMode((d) => !d)}
              className="p-2 rounded-xl bg-indigo-50 dark:bg-[#231f45] hover:bg-indigo-100 dark:hover:bg-[#2e2959] text-indigo-600 dark:text-indigo-300 border border-indigo-200/70 dark:border-indigo-500/25 transition-colors"
              title={darkMode ? 'Passa a Light Mode' : 'Passa a Dark Mode'}
            >
              {darkMode ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4 text-indigo-600" />}
            </button>

            <button
              onClick={async () => {
                try {
                  await api.shutdownApp();
                } catch {
                  // ignore network abort on exit
                }
                window.close();
              }}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-bold bg-rose-500/15 hover:bg-rose-500 text-rose-600 dark:text-rose-400 hover:text-white border border-rose-500/30 transition-colors"
              title="Chiudi Disk Monitor e arresta il server locale"
            >
              <Power className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Chiudi App</span>
            </button>
          </div>
        </header>

        {/* Body */}
        <main className="flex-1 p-4 sm:py-5 sm:px-2 w-full">
          {error && (
            <div className="mb-5 p-4 rounded-2xl bg-rose-500/10 border border-rose-500/30 text-rose-500 text-sm">
              <strong>Errore di connessione al Backend:</strong> {error}.
            </div>
          )}

          {selectedDrive ? (
            <DriveDetail
              drive={selectedDrive}
              onBack={() => {
                setSelectedDrive(null);
                loadAll(selectedNode);
              }}
            />
          ) : view === 'dashboard' ? (
            <Dashboard
              summary={summary}
              drives={drives}
              scanning={scanning}
              selectedNode={selectedNode}
              onScan={handleScan}
              onSelectDrive={(d) => setSelectedDrive(d)}
            />
          ) : view === 'alerts' ? (
            <AlertsView />
          ) : view === 'scheduler' ? (
            <SchedulerView drives={drives} />
          ) : view === 'nodes' ? (
            <NodesView onNodesChanged={() => loadAll(selectedNode)} />
          ) : view === 'copyright' ? (
            <CopyrightView />
          ) : (
            <SettingsView />
          )}
        </main>
      </div>

      <GlossaryModal open={glossaryOpen} onClose={() => setGlossaryOpen(false)} items={glossary} />
    </div>
  );
}
