import React from 'react';
import { Copyright, ExternalLink, FolderGit2, Github, ShieldCheck, Youtube } from 'lucide-react';
import { APP_COPYRIGHT, APP_NAME, APP_VERSION } from '../version';

export const CopyrightView: React.FC = () => {
  const getLinkIcon = (url: string) => {
    const lower = url.toLowerCase();
    if (lower.includes('youtube.com')) return <Youtube className="w-5 h-5 text-rose-500" />;
    if (lower.includes('tab=repositories')) return <FolderGit2 className="w-5 h-5 text-indigo-500 dark:text-indigo-400" />;
    return <Github className="w-5 h-5 text-slate-800 dark:text-white" />;
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div className="rounded-3xl bg-white/85 dark:bg-[#17142e]/90 border border-indigo-200/70 dark:border-indigo-500/25 shadow-lg p-6 sm:p-8 space-y-6">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-indigo-100 dark:border-indigo-500/20 pb-5">
          <div className="flex items-center gap-4">
            <img
              src="/icon.png"
              alt="Disk Monitor Logo"
              className="w-14 h-14 rounded-2xl shadow-md ring-2 ring-indigo-500/25"
            />
            <div>
              <h1 className="text-2xl font-extrabold tracking-tight text-slate-900 dark:text-white">
                {APP_NAME}
              </h1>
              <p className="text-xs font-semibold uppercase tracking-widest text-indigo-600 dark:text-indigo-300 mt-0.5">
                Storage &amp; S.M.A.R.T. Diagnostics Suite
              </p>
            </div>
          </div>
          <span className="inline-flex items-center gap-1.5 self-start sm:self-center px-3.5 py-1.5 rounded-full text-xs font-mono font-bold bg-indigo-500/15 text-indigo-700 dark:text-indigo-300 border border-indigo-500/30">
            <ShieldCheck className="w-4 h-4" />
            v{APP_VERSION}
          </span>
        </div>

        {/* Copyright Box */}
        <div className="rounded-2xl bg-gradient-to-br from-indigo-50 via-white to-violet-50 dark:from-[#211d42] dark:via-[#1a1735] dark:to-[#241e49] border border-indigo-200/80 dark:border-indigo-500/30 p-5 space-y-2">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-indigo-600 dark:text-indigo-300">
            <Copyright className="w-4 h-4" />
            Copyright &amp; Autore
          </div>
          <p className="text-base sm:text-lg font-bold text-slate-900 dark:text-white">
            {APP_COPYRIGHT.notice}
          </p>
        </div>

        {/* Official Links */}
        <div className="space-y-3">
          <h2 className="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-indigo-200/70">
            Canali Ufficiali &amp; Repository
          </h2>
          <div className="grid gap-3">
            {APP_COPYRIGHT.links.map((link) => (
              <a
                key={link.url}
                href={link.url}
                target="_blank"
                rel="noopener noreferrer"
                className="group flex items-center justify-between gap-4 p-4 rounded-2xl bg-slate-50/90 dark:bg-[#221e42]/80 hover:bg-indigo-50 dark:hover:bg-[#2b2654] border border-slate-200/80 dark:border-indigo-500/20 hover:border-indigo-400/60 transition-all"
              >
                <div className="flex items-center gap-3.5 min-w-0">
                  <div className="p-2.5 rounded-xl bg-white dark:bg-[#17142e] shadow-sm border border-slate-200/70 dark:border-indigo-500/20 shrink-0">
                    {getLinkIcon(link.url)}
                  </div>
                  <div className="min-w-0">
                    <div className="text-sm font-bold text-slate-900 dark:text-white group-hover:text-indigo-600 dark:group-hover:text-indigo-300 transition-colors">
                      {link.label}
                    </div>
                    <div className="text-xs font-mono text-slate-500 dark:text-indigo-200/70 truncate">
                      {link.url}
                    </div>
                  </div>
                </div>
                <ExternalLink className="w-4 h-4 text-slate-400 group-hover:text-indigo-500 shrink-0 transition-colors" />
              </a>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
