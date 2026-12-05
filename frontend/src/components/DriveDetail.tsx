import React, { useState } from 'react';
import {
  Activity,
  ArrowLeft,
  FileCode2,
  FileText,
  FlaskConical,
  ShieldCheck,
  Table2,
} from 'lucide-react';
import { api } from '../api';
import type { DriveInfo } from '../types';
import { DriveTypeIcon } from './DriveCard';
import { ChartsTab } from './tabs/ChartsTab';
import { OverviewTab } from './tabs/OverviewTab';
import { SmartTableTab } from './tabs/SmartTableTab';
import { TestsTab } from './tabs/TestsTab';

interface DriveDetailProps {
  drive: DriveInfo;
  onBack: () => void;
}

type TabId = 'overview' | 'tests' | 'charts' | 'smart';

export const DriveDetail: React.FC<DriveDetailProps> = ({ drive, onBack }) => {
  const [activeTab, setActiveTab] = useState<TabId>('overview');

  const tabs: Array<{ id: TabId; label: string; icon: React.FC<{ className?: string }> }> = [
    { id: 'overview', label: 'Panoramica & Consigli', icon: ShieldCheck },
    { id: 'tests', label: 'Esegui Test', icon: FlaskConical },
    { id: 'charts', label: 'Grafici & Storico', icon: Activity },
    { id: 'smart', label: 'Dati Tecnici S.M.A.R.T.', icon: Table2 },
  ];

  return (
    <div className="space-y-6">
      {/* Top Bar */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <button
            onClick={onBack}
            className="p-2 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
            title="Torna alla Dashboard"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div className="p-2.5 rounded-xl bg-sky-500/10 text-sky-500">
            <DriveTypeIcon type={drive.drive_type} className="w-6 h-6" />
          </div>
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h1 className="text-xl font-bold text-slate-900 dark:text-white">{drive.model}</h1>
              {drive.partitions
                .map((p) => (p.name || '').trim())
                .filter((n) => /^[A-Za-z]:\\?$/.test(n))
                .map((letter) => (
                  <span
                    key={letter}
                    className="text-sm font-mono font-extrabold px-2.5 py-0.5 rounded-lg bg-sky-500/20 text-sky-600 dark:text-sky-300 border border-sky-500/40"
                  >
                    Disco {letter.slice(0, 2).toUpperCase()}\
                  </span>
                ))}
              {Array.from(
                new Set(
                  drive.partitions
                    .map((p) => (p.fstype || '').trim().toUpperCase())
                    .filter(Boolean)
                )
              ).map((fs) => (
                <span
                  key={fs}
                  className="text-xs font-mono font-semibold px-2 py-0.5 rounded-lg bg-indigo-500/15 text-indigo-600 dark:text-indigo-300 border border-indigo-500/30"
                >
                  FS: {fs}
                </span>
              ))}
            </div>
            <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500 dark:text-slate-400 font-mono">
              <span>{drive.device_path}</span>
              <span>•</span>
              <span>S/N: {drive.serial}</span>
              <span>•</span>
              <span>{drive.vendor}</span>
              <span>•</span>
              <span>Nodo: {drive.node_name}</span>
            </div>
          </div>
        </div>

        {/* Export buttons */}
        <div className="flex items-center gap-2">
          <a
            href={api.exportPdfUrl(drive.id)}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold bg-rose-500 hover:bg-rose-600 text-white shadow-sm transition-colors"
          >
            <FileText className="w-4 h-4" />
            Report PDF
          </a>
          <a
            href={api.exportJsonUrl(drive.id)}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors"
          >
            <FileCode2 className="w-4 h-4 text-sky-500" />
            Esporta JSON
          </a>
        </div>
      </div>

      {/* 4 Tabs Navigation */}
      <div className="flex flex-wrap gap-2 border-b border-indigo-200/70 dark:border-indigo-500/20 pb-3">
        {tabs.map((tab) => {
          const Icon = tab.icon;
          const active = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`inline-flex items-center gap-2 px-4 py-2.5 rounded-2xl text-xs font-bold transition-all ${
                active
                  ? 'bg-gradient-to-r from-[#6366f1] to-[#7c3aed] text-white shadow-md shadow-indigo-500/25'
                  : 'bg-white/90 dark:bg-[#181530] border border-indigo-200/70 dark:border-indigo-500/20 text-slate-600 dark:text-indigo-200/80 hover:bg-indigo-50 dark:hover:bg-[#231f45]'
              }`}
            >
              <Icon className="w-4 h-4" />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Active Tab Content */}
      {activeTab === 'overview' && <OverviewTab drive={drive} />}
      {activeTab === 'tests' && <TestsTab drive={drive} />}
      {activeTab === 'charts' && <ChartsTab drive={drive} />}
      {activeTab === 'smart' && <SmartTableTab drive={drive} />}
    </div>
  );
};
