export type DriveType = 'HDD' | 'SSD_SATA' | 'NVME' | 'USB' | 'RAID' | 'NETWORK';
export type HealthLevel = 'OTTIMO' | 'ATTENZIONE' | 'PERICOLO' | 'CRITICO' | 'SCONOSCIUTO';
export type TestType = 'short' | 'long' | 'conveyance' | 'badblocks' | 'benchmark' | 'defrag';

export interface PartitionInfo {
  name: string;
  mountpoint: string | null;
  fstype: string | null;
  total_bytes: number;
  used_bytes: number;
  free_bytes: number;
  used_percent: number;
}

export interface SmartAttribute {
  id: number;
  name: string;
  value: number;
  worst: number;
  threshold: number;
  raw_value: number;
  raw_string: string;
  status: 'OK' | 'WARNING' | 'CRITICAL' | string;
  description_it?: string | null;
}

export interface AdvisorIssue {
  severity: 'info' | 'warning' | 'danger' | 'critical' | string;
  code: string;
  title: string;
  plain_explanation: string;
  icon: string;
}

export interface AdvisorRecommendation {
  priority: number;
  action: string;
  details: string;
  urgency: 'low' | 'medium' | 'high' | 'immediate' | string;
}

export interface ReplacementSuggestion {
  needed: boolean;
  reason: string;
  form_factor: string;
  interface: string;
  min_capacity_gb: number;
  recommended_capacity_gb: number;
  suggested_type: string;
  estimated_notes: string;
}

export interface DriveAdvisor {
  level: HealthLevel;
  score: number;
  summary_headline: string;
  summary_text: string;
  issues: AdvisorIssue[];
  recommendations: AdvisorRecommendation[];
  replacement: ReplacementSuggestion;
}

export interface DriveInfo {
  id: string;
  node_id: string;
  node_name: string;
  device_path: string;
  vendor: string;
  model: string;
  serial: string;
  firmware: string;
  drive_type: DriveType;
  interface: string;
  rpm: number | null;
  capacity_bytes: number;
  used_bytes: number;
  free_bytes: number;
  temperature_c: number | null;
  temp_min_c: number | null;
  temp_max_c: number | null;
  power_on_hours: number;
  power_on_human: string;
  power_cycle_count: number;
  health_percent: number;
  wear_percent: number | null;
  tbw_tb: number | null;
  tbr_tb: number | null;
  estimated_remaining_days: number | null;
  smart_available: boolean;
  smart_passed: boolean;
  reallocated_sectors: number;
  pending_sectors: number;
  offline_uncorrectable: number;
  udma_crc_errors: number;
  media_errors: number;
  partitions: PartitionInfo[];
  smart_attributes: SmartAttribute[];
  advisor: DriveAdvisor | null;
  last_scan_at: string;
  last_defrag_at?: string | null;
  is_mock: boolean;
}

export interface HistoryPoint {
  timestamp: string;
  temperature_c: number | null;
  health_percent: number;
  wear_percent: number | null;
  reallocated_sectors: number;
  pending_sectors: number;
}

export interface DashboardSummary {
  total_drives: number;
  total_capacity_bytes: number;
  total_used_bytes: number;
  healthy_count: number;
  warning_count: number;
  danger_count: number;
  critical_count: number;
  global_health_score: number;
  global_status: HealthLevel;
  demo_mode: boolean;
  platform: string;
  smartctl_available: boolean;
  nvme_cli_available: boolean;
  last_scan_at: string;
}

export interface TestJobStatus {
  job_id: string;
  drive_id: string;
  device_path: string;
  drive_model: string;
  test_type: TestType;
  status: 'running' | 'completed' | 'failed' | 'aborted' | string;
  progress_percent: number;
  eta_seconds: number | null;
  started_at: string;
  finished_at: string | null;
  summary: string | null;
  metrics: Record<string, number | string>;
  logs: string[];
}

export interface AlertSettings {
  enabled: boolean;
  hdd_temp_warn: number;
  hdd_temp_crit: number;
  ssd_temp_warn: number;
  ssd_temp_crit: number;
  nvme_temp_warn: number;
  nvme_temp_crit: number;
  alert_on_bad_sectors: boolean;
  alert_on_test_fail: boolean;
  smtp_enabled: boolean;
  smtp_host: string;
  smtp_port: number;
  smtp_user: string;
  smtp_password: string;
  smtp_to: string;
  smtp_tls: boolean;
  telegram_enabled: boolean;
  telegram_bot_token: string;
  telegram_chat_id: string;
  discord_enabled: boolean;
  discord_webhook_url: string;
  browser_push_enabled: boolean;
}

export interface AlertLogEntry {
  id: number;
  timestamp: string;
  drive_id: string;
  drive_model: string;
  severity: string;
  title: string;
  message: string;
  channels_sent: string[];
  acknowledged: boolean;
}

export interface ScheduledJob {
  id: number;
  name: string;
  drive_id: string;
  test_type: TestType;
  frequency: 'daily' | 'weekly' | 'monthly' | string;
  day_of_week: number | null;
  day_of_month: number | null;
  hour: number;
  minute: number;
  enabled: boolean;
  notify_telegram: boolean;
  last_run_at: string | null;
  next_run_at: string | null;
}

export interface DesktopSettings {
  autostart_windows: boolean;
  startup_mode: 'maximized' | 'minimized' | 'systray' | string;
  minimize_to_tray_on_close: boolean;
}

export interface RemoteNode {
  id: string;
  name: string;
  hostname: string;
  os_type: string;
  description: string;
  api_key: string;
  status: 'online' | 'offline' | string;
  last_seen_at: string | null;
  drive_count: number;
}

export interface SshNode {
  id: string;
  name: string;
  host: string;
  port: number;
  username: string;
  status: 'online' | 'error' | 'idle' | string;
  last_error: string | null;
  last_scan_at: string | null;
  drive_count: number;
}

export interface GlossaryItem {
  key: string;
  term: string;
  category: string;
  short: string;
  detail: string;
}
