import type {
  AlertLogEntry,
  AlertSettings,
  DashboardSummary,
  DesktopSettings,
  DriveInfo,
  GlossaryItem,
  HistoryPoint,
  RemoteNode,
  ScheduledJob,
  SshNode,
  TestJobStatus,
  TestType,
} from './types';

const API_BASE = '';

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${url}`, {
    headers: { 'Content-Type': 'application/json', ...(options?.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    const errText = await res.text();
    throw new Error(errText || `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getDashboard: (nodeId?: string) =>
    request<DashboardSummary>(`/api/dashboard${nodeId && nodeId !== 'ALL' ? `?node_id=${encodeURIComponent(nodeId)}` : ''}`),

  getDrives: (nodeId?: string) =>
    request<DriveInfo[]>(`/api/drives${nodeId && nodeId !== 'ALL' ? `?node_id=${encodeURIComponent(nodeId)}` : ''}`),

  triggerScan: (nodeId?: string) =>
    request<DriveInfo[]>(`/api/drives/scan${nodeId && nodeId !== 'ALL' ? `?node_id=${encodeURIComponent(nodeId)}` : ''}`, {
      method: 'POST',
    }),

  getDrive: (driveId: string) => request<DriveInfo>(`/api/drives/${encodeURIComponent(driveId)}`),

  getDriveHistory: (driveId: string, days = 7) =>
    request<HistoryPoint[]>(`/api/drives/${encodeURIComponent(driveId)}/history?days=${days}`),

  exportPdfUrl: (driveId: string) => `${API_BASE}/api/drives/${encodeURIComponent(driveId)}/export/pdf`,
  exportJsonUrl: (driveId: string) => `${API_BASE}/api/drives/${encodeURIComponent(driveId)}/export/json`,
  exportCsvUrl: (nodeId?: string) =>
    `${API_BASE}/api/export/csv${nodeId && nodeId !== 'ALL' ? `?node_id=${encodeURIComponent(nodeId)}` : ''}`,

  getGlossary: () => request<GlossaryItem[]>('/api/glossary'),

  // Tests
  startTest: (driveId: string, testType: TestType) =>
    request<TestJobStatus>('/api/tests/start', {
      method: 'POST',
      body: JSON.stringify({ drive_id: driveId, test_type: testType }),
    }),

  abortTest: (jobId: string) =>
    request<TestJobStatus>(`/api/tests/${encodeURIComponent(jobId)}/abort`, { method: 'POST' }),

  getActiveTests: (driveId?: string) =>
    request<TestJobStatus[]>(`/api/tests/active${driveId ? `?drive_id=${encodeURIComponent(driveId)}` : ''}`),

  getTestHistory: (driveId?: string) =>
    request<TestJobStatus[]>(`/api/tests/history${driveId ? `?drive_id=${encodeURIComponent(driveId)}` : ''}`),

  clearTestHistory: (driveId?: string) =>
    request<{ ok: boolean; deleted: number }>(
      `/api/tests/history${driveId ? `?drive_id=${encodeURIComponent(driveId)}` : ''}`,
      { method: 'DELETE' }
    ),

  testStreamUrl: (jobId: string) => `${API_BASE}/api/tests/${encodeURIComponent(jobId)}/stream`,

  // Settings & Alerts
  updateAppSettings: (payload: { demo_mode?: boolean; scan_interval_seconds?: number }) =>
    request<{ demo_mode: boolean; scan_interval_seconds: number }>('/api/settings', {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),

  getAlertSettings: () => request<AlertSettings>('/api/settings/alerts'),

  saveAlertSettings: (settings: AlertSettings) =>
    request<AlertSettings>('/api/settings/alerts', {
      method: 'PUT',
      body: JSON.stringify(settings),
    }),

  sendTestAlert: () =>
    request<{ ok: boolean; channels_sent: string[]; entry: AlertLogEntry }>('/api/settings/alerts/test', {
      method: 'POST',
    }),

  sendFullReportAlert: () =>
    request<{ ok: boolean; channels_sent: string[]; drives_count: number; entry: AlertLogEntry }>(
      '/api/settings/alerts/report',
      { method: 'POST' }
    ),

  getAlertLogs: () => request<AlertLogEntry[]>('/api/settings/alerts/logs'),

  ackAlert: (alertId: number) =>
    request<{ ok: boolean }>(`/api/settings/alerts/logs/${alertId}/ack`, { method: 'POST' }),

  clearAlertLogs: () =>
    request<{ ok: boolean; deleted: number }>('/api/settings/alerts/logs', { method: 'DELETE' }),

  // Scheduler
  getScheduledJobs: () => request<ScheduledJob[]>('/api/scheduler/jobs'),

  createScheduledJob: (job: Omit<ScheduledJob, 'id' | 'last_run_at'>) =>
    request<ScheduledJob>('/api/scheduler/jobs', {
      method: 'POST',
      body: JSON.stringify(job),
    }),

  updateScheduledJob: (jobId: number, job: Omit<ScheduledJob, 'id' | 'last_run_at'>) =>
    request<ScheduledJob>(`/api/scheduler/jobs/${jobId}`, {
      method: 'PUT',
      body: JSON.stringify(job),
    }),

  toggleScheduledJob: (jobId: number, enabled: boolean) =>
    request<{ ok: boolean }>(`/api/scheduler/jobs/${jobId}/toggle`, {
      method: 'PATCH',
      body: JSON.stringify({ enabled }),
    }),

  toggleScheduledJobNotify: (jobId: number, notifyTelegram: boolean) =>
    request<{ ok: boolean; notify_telegram: boolean }>(`/api/scheduler/jobs/${jobId}/notify`, {
      method: 'PATCH',
      body: JSON.stringify({ notify_telegram: notifyTelegram }),
    }),

  getDesktopSettings: () =>
    request<{ desktop: DesktopSettings; scan_interval_seconds: number; is_windows: boolean }>('/api/settings/desktop'),

  saveDesktopSettings: (payload: DesktopSettings) =>
    request<{ ok: boolean; message: string; desktop: DesktopSettings }>('/api/settings/desktop', {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),

  deleteScheduledJob: (jobId: number) =>
    request<{ ok: boolean }>(`/api/scheduler/jobs/${jobId}`, { method: 'DELETE' }),

  // Remote Nodes
  getNodes: () => request<RemoteNode[]>('/api/nodes'),

  createNode: (payload: { name: string; hostname: string; os_type: string; description: string }) =>
    request<RemoteNode>('/api/nodes', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  deleteNode: (nodeId: string) =>
    request<{ ok: boolean }>(`/api/nodes/${encodeURIComponent(nodeId)}`, { method: 'DELETE' }),

  // Direct SSH Nodes (ZimaOS / NAS Linux)
  getSshNodes: () => request<SshNode[]>('/api/nodes/ssh'),

  createSshNode: (payload: { name: string; host: string; port: number; username: string; password: string }) =>
    request<SshNode>('/api/nodes/ssh', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  scanSshNode: (nodeId: string) =>
    request<DriveInfo[]>(`/api/nodes/ssh/${encodeURIComponent(nodeId)}/scan`, { method: 'POST' }),

  deleteSshNode: (nodeId: string) =>
    request<{ ok: boolean }>(`/api/nodes/ssh/${encodeURIComponent(nodeId)}`, { method: 'DELETE' }),

  shutdownApp: () =>
    request<{ ok: boolean }>('/api/system/shutdown', { method: 'POST' }),
};

export function formatBytes(bytes: number): string {
  if (!bytes || bytes <= 0) return '0 GB';
  const tb = bytes / 1024 ** 4;
  if (tb >= 1) return `${tb.toFixed(2)} TB`;
  const gb = bytes / 1024 ** 3;
  if (gb >= 1) return `${gb.toFixed(1)} GB`;
  return `${(bytes / 1024 ** 2).toFixed(0)} MB`;
}

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString('it-IT', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}
