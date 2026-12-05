import React, { useState } from 'react';
import { HelpCircle } from 'lucide-react';

interface TooltipHelpProps {
  title: string;
  text: string;
}

export const TooltipHelp: React.FC<TooltipHelpProps> = ({ title, text }) => {
  const [open, setOpen] = useState(false);

  return (
    <span
      className="relative inline-flex items-center align-middle ml-1.5"
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => setOpen(false)}
    >
      <button
        type="button"
        onClick={(e) => {
          e.stopPropagation();
          setOpen((v) => !v);
        }}
        className="text-slate-400 hover:text-sky-400 transition-colors focus:outline-none"
        aria-label={`Spiegazione: ${title}`}
      >
        <HelpCircle className="w-3.5 h-3.5" />
      </button>
      {open && (
        <div
          className="z-50 absolute bottom-full left-1/2 -translate-x-1/2 mb-2 w-64 p-3 rounded-lg bg-slate-900 dark:bg-slate-800 text-slate-100 text-xs shadow-xl border border-slate-700 pointer-events-none"
          role="tooltip"
        >
          <div className="font-semibold text-sky-400 mb-1">{title}</div>
          <p className="leading-relaxed text-slate-200">{text}</p>
        </div>
      )}
    </span>
  );
};
