import React, { useEffect, useMemo, useState } from 'react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Activity, Thermometer } from 'lucide-react';
import { api } from '../../api';
import type { DriveInfo, HistoryPoint } from '../../types';

interface ChartsTabProps {
  drive: DriveInfo;
}

export const ChartsTab: React.FC<ChartsTabProps> = ({ drive }) => {
  const [days, setDays] = useState<1 | 7 | 30>(7);
  const [points, setPoints] = useState<HistoryPoint[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api
      .getDriveHistory(drive.id, days)
      .then(setPoints)
      .catch(() => setPoints([]))
      .finally(() => setLoading(false));
  }, [drive.id, days]);

  const chartData = useMemo(() => {
    return points.map((p) => {
      const d = new Date(p.timestamp);
      const label =
        days === 1
          ? d.toLocaleTimeString('it-IT', { hour: '2-digit', minute: '2-digit' })
          : d.toLocaleDateString('it-IT', { day: '2-digit', month: '2-digit' });
      return {
        ...p,
        label,
        fullDate: d.toLocaleString('it-IT'),
      };
    });
  }, [points, days]);

  const tempStats = useMemo(() => {
    const vals = points.map((p) => p.temperature_c).filter((v): v is number => v !== null);
    if (!vals.length) return { min: drive.temp_min_c ?? '—', avg: '—', max: drive.temp_max_c ?? '—' };
    return {
      min: Math.min(...vals),
      avg: (vals.reduce((a, b) => a + b, 0) / vals.length).toFixed(1),
      max: Math.max(...vals),
    };
  }, [points, drive.temp_min_c, drive.temp_max_c]);

  return (
    <div className="space-y-6">
      {/* Range selector + Thermal summary */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-2">
          {([1, 7, 30] as const).map((d) => (
            <button
              key={d}
              onClick={() => setDays(d)}
              className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold transition-colors ${
                days === d
                  ? 'bg-sky-500 text-white shadow-sm'
                  : 'bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'
              }`}
            >
              {d === 1 ? 'Ultime 24 ore' : `Ultimi ${d} giorni`}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-4 text-xs font-mono bg-white dark:bg-slate-900 px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-800">
          <span className="text-sky-500">Min: {tempStats.min}°C</span>
          <span className="text-slate-400">|</span>
          <span className="text-amber-500">Media: {tempStats.avg}°C</span>
          <span className="text-slate-400">|</span>
          <span className="text-rose-500">Max: {tempStats.max}°C</span>
        </div>
      </div>

      {loading ? (
        <div className="p-12 text-center text-sm text-slate-500">Caricamento storico in corso...</div>
      ) : chartData.length === 0 ? (
        <div className="p-12 text-center text-sm text-slate-500 bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800">
          Ancora nessun punto storico salvato in questo intervallo.
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Temperature Chart */}
          <div className="rounded-2xl p-5 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
            <div className="flex items-center gap-2 mb-4">
              <Thermometer className="w-5 h-5 text-amber-500" />
              <h3 className="font-bold text-sm">Andamento Temperatura (°C)</h3>
            </div>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={chartData}>
                  <defs>
                    <linearGradient id="tempGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#f59e0b" stopOpacity={0.35} />
                      <stop offset="95%" stopColor="#f59e0b" stopOpacity={0.0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                  <XAxis dataKey="label" tick={{ fontSize: 11, fill: '#94a3b8' }} />
                  <YAxis domain={['auto', 'auto']} unit="°C" tick={{ fontSize: 11, fill: '#94a3b8' }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0f172a',
                      border: '1px solid #334155',
                      borderRadius: '12px',
                      fontSize: '12px',
                      color: '#f8fafc',
                    }}
                    labelFormatter={(_, payload) => payload?.[0]?.payload?.fullDate || ''}
                  />
                  <Area
                    type="monotone"
                    dataKey="temperature_c"
                    name="Temperatura"
                    stroke="#f59e0b"
                    strokeWidth={2.5}
                    fillOpacity={1}
                    fill="url(#tempGrad)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Health Chart */}
          <div className="rounded-2xl p-5 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
            <div className="flex items-center gap-2 mb-4">
              <Activity className="w-5 h-5 text-emerald-500" />
              <h3 className="font-bold text-sm">Andamento Salute (%)</h3>
            </div>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                  <XAxis dataKey="label" tick={{ fontSize: 11, fill: '#94a3b8' }} />
                  <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 11, fill: '#94a3b8' }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0f172a',
                      border: '1px solid #334155',
                      borderRadius: '12px',
                      fontSize: '12px',
                      color: '#f8fafc',
                    }}
                    labelFormatter={(_, payload) => payload?.[0]?.payload?.fullDate || ''}
                  />
                  <Line
                    type="monotone"
                    dataKey="health_percent"
                    name="Salute"
                    stroke="#10b981"
                    strokeWidth={2.5}
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
