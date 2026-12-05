import React, { useMemo, useState } from 'react';
import { Search } from 'lucide-react';
import type { DriveInfo } from '../../types';
import { TooltipHelp } from '../TooltipHelp';

interface SmartTableTabProps {
  drive: DriveInfo;
}

export const SmartTableTab: React.FC<SmartTableTabProps> = ({ drive }) => {
  const [query, setQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<'ALL' | 'OK' | 'WARNING' | 'CRITICAL'>('ALL');

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return drive.smart_attributes.filter((a) => {
      if (statusFilter !== 'ALL' && a.status !== statusFilter) return false;
      if (!q) return true;
      return (
        a.name.toLowerCase().includes(q) ||
        String(a.id).includes(q) ||
        (a.description_it || '').toLowerCase().includes(q)
      );
    });
  }, [drive.smart_attributes, query, statusFilter]);

  return (
    <div className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 overflow-hidden">
      <div className="p-4 border-b border-slate-200 dark:border-slate-800 flex flex-wrap items-center justify-between gap-3">
        <div className="relative flex-1 min-w-[220px] max-w-md">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Filtra per ID, nome attributo o descrizione..."
            className="w-full pl-9 pr-3 py-2 text-xs rounded-xl bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-sky-500"
          />
        </div>

        <div className="flex items-center gap-1.5">
          {(['ALL', 'OK', 'WARNING', 'CRITICAL'] as const).map((st) => (
            <button
              key={st}
              onClick={() => setStatusFilter(st)}
              className={`px-2.5 py-1 rounded-lg text-xs font-semibold transition-colors ${
                statusFilter === st
                  ? 'bg-sky-500 text-white'
                  : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700'
              }`}
            >
              {st === 'ALL' ? 'Tutti' : st}
            </button>
          ))}
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="bg-slate-50 dark:bg-slate-800/70 text-slate-500 dark:text-slate-400 uppercase text-[11px]">
            <tr>
              <th className="px-4 py-3">ID</th>
              <th className="px-4 py-3">Attributo S.M.A.R.T.</th>
              <th className="px-4 py-3 text-right">Valore</th>
              <th className="px-4 py-3 text-right">Peggiore</th>
              <th className="px-4 py-3 text-right">Soglia</th>
              <th className="px-4 py-3 text-right">Valore Grezzo</th>
              <th className="px-4 py-3 text-center">Stato</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
            {filtered.map((attr) => {
              const badge =
                attr.status === 'CRITICAL'
                  ? 'bg-rose-500/15 text-rose-500 border-rose-500/30'
                  : attr.status === 'WARNING'
                  ? 'bg-amber-500/15 text-amber-500 border-amber-500/30'
                  : 'bg-emerald-500/15 text-emerald-500 border-emerald-500/30';
              return (
                <tr key={`${attr.id}-${attr.name}`} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                  <td className="px-4 py-3 font-mono text-slate-400">{attr.id}</td>
                  <td className="px-4 py-3 font-medium text-slate-900 dark:text-white">
                    <span>{attr.name}</span>
                    {attr.description_it && <TooltipHelp title={attr.name} text={attr.description_it} />}
                  </td>
                  <td className="px-4 py-3 text-right font-mono">{attr.value}</td>
                  <td className="px-4 py-3 text-right font-mono">{attr.worst}</td>
                  <td className="px-4 py-3 text-right font-mono text-slate-400">{attr.threshold}</td>
                  <td className="px-4 py-3 text-right font-mono font-semibold text-slate-900 dark:text-white">
                    {attr.raw_string}
                  </td>
                  <td className="px-4 py-3 text-center">
                    <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${badge}`}>
                      {attr.status}
                    </span>
                  </td>
                </tr>
              );
            })}
            {filtered.length === 0 && (
              <tr>
                <td colSpan={7} className="px-4 py-10 text-center text-slate-500">
                  Nessun attributo S.M.A.R.T. corrispondente ai filtri selezionati.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
