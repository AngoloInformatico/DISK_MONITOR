import React, { useMemo, useState } from 'react';
import { BookOpen, Search, X } from 'lucide-react';
import type { GlossaryItem } from '../types';

interface GlossaryModalProps {
  open: boolean;
  onClose: () => void;
  items: GlossaryItem[];
}

export const GlossaryModal: React.FC<GlossaryModalProps> = ({ open, onClose, items }) => {
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState('Tutte');

  const categories = useMemo(() => {
    const cats = Array.from(new Set(items.map((i) => i.category)));
    return ['Tutte', ...cats];
  }, [items]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return items.filter((item) => {
      if (category !== 'Tutte' && item.category !== category) return false;
      if (!q) return true;
      return (
        item.term.toLowerCase().includes(q) ||
        item.short.toLowerCase().includes(q) ||
        item.detail.toLowerCase().includes(q)
      );
    });
  }, [items, query, category]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4" onClick={onClose}>
      <div
        className="w-full max-w-3xl max-h-[85vh] flex flex-col rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-200 dark:border-slate-800">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-sky-500/15 text-sky-500">
              <BookOpen className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg font-bold">Glossario Interattivo S.M.A.R.T. & Storage</h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Tutti i termini tecnici spiegati in italiano semplice
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="px-6 py-3 border-b border-slate-200 dark:border-slate-800 flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[200px]">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Cerca termine (es. TBW, settori riallocati, CRC...)"
              className="w-full pl-9 pr-3 py-2 text-sm rounded-lg bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-2 focus:ring-sky-500"
            />
          </div>
          <div className="flex flex-wrap gap-1.5">
            {categories.map((cat) => (
              <button
                key={cat}
                onClick={() => setCategory(cat)}
                className={`px-2.5 py-1 text-xs rounded-full font-medium transition-colors ${
                  category === cat
                    ? 'bg-sky-500 text-white'
                    : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700'
                }`}
              >
                {cat}
              </button>
            ))}
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-6 space-y-3">
          {filtered.map((item) => (
            <div
              key={item.key}
              className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/60"
            >
              <div className="flex items-center justify-between gap-2 mb-1">
                <h3 className="font-semibold text-sm text-slate-900 dark:text-white">{item.term}</h3>
                <span className="text-[11px] px-2 py-0.5 rounded-full bg-sky-500/10 text-sky-600 dark:text-sky-400 font-medium">
                  {item.category}
                </span>
              </div>
              <p className="text-xs font-medium text-slate-700 dark:text-slate-300 mb-1.5">{item.short}</p>
              <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">{item.detail}</p>
            </div>
          ))}
          {filtered.length === 0 && (
            <div className="text-center py-10 text-sm text-slate-500">Nessun termine trovato per "{query}".</div>
          )}
        </div>
      </div>
    </div>
  );
};
