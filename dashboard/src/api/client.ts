const API_BASE = '/api';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  if (!res.ok) {
    throw new Error(`API error: ${res.status} ${res.statusText}`);
  }
  return res.json();
}

export interface CycleSummary {
  cycle_id: string;
  scenario: string;
  final_verdict: string;
  timestamp: string;
}

export interface CycleDetail {
  cycle_id: string;
  scenario: string;
  final_verdict: string;
  research_dossier: Record<string, unknown>;
  technical_confirmation: Record<string, unknown>;
  tribunal_transcript: Record<string, unknown>;
  trade_intent: Record<string, unknown> | null;
  execution_receipt: Record<string, unknown> | null;
  outcome: Record<string, unknown> | null;
  reputation: Record<string, unknown> | null;
  treasury_snapshot: Record<string, unknown> | null;
  validation: Record<string, unknown> | null;
  errors: string[];
  timestamp: string;
}

export interface HealthStatus {
  status: string;
  treasury_tier: string;
  can_trade: boolean;
  total_outcomes: number;
  total_incidents: number;
  watchdog_healthy: boolean;
}

export interface Incident {
  id: string;
  type: string;
  severity: string;
  description: string;
  penalty: number;
  resolved: boolean;
  timestamp: string;
}

export interface ValidationSummary {
  id: string;
  cycle_id: string;
  overall_score: number;
  checkpoints_passed: number;
  checkpoints_total: number;
  timestamp: string;
}

export interface PerformanceStats {
  total_trades: number;
  win_rate: number;
  avg_pnl: number;
  total_pnl: number;
  max_drawdown_pct: number;
  best_trade: number;
  worst_trade: number;
  avg_win: number;
  avg_loss: number;
  max_consecutive_wins: number;
  max_consecutive_losses: number;
}

export interface PnlPoint {
  timestamp: string;
  pnl: number;
  cumulative_pnl: number;
}

export interface ScenarioStat {
  scenario: string;
  trades: number;
  win_rate: number;
  total_pnl: number;
  avg_pnl: number;
}

export interface TradeFull {
  cycle_id: string;
  scenario: string;
  final_verdict: string;
  timestamp: string;
  research_dossier: Record<string, unknown> | null;
  technical_confirmation: Record<string, unknown> | null;
  tribunal_transcript: Record<string, unknown> | null;
  trade_intent: Record<string, unknown> | null;
  execution_receipt: Record<string, unknown> | null;
  outcome: Record<string, unknown> | null;
  validation: Record<string, unknown> | null;
}

export const api = {
  runCycle: (scenario: string) =>
    request<CycleDetail>('/cycle/run', {
      method: 'POST',
      body: JSON.stringify({ scenario }),
    }),

  getTrades: () => request<CycleSummary[]>('/trades'),

  getTrade: (cycleId: string) => request<Record<string, unknown>>(`/trades/${cycleId}`),

  getTradeFull: (cycleId: string) => request<TradeFull>(`/trades/${cycleId}/full`),

  getTreasury: () => request<Record<string, unknown>>('/treasury'),

  getTreasuryHistory: (limit = 50) =>
    request<Record<string, unknown>[]>(`/treasury/tier-history?limit=${limit}`),

  getReputation: () => request<Record<string, unknown>[]>('/reputation'),

  getIncidents: (limit = 50) => request<Incident[]>(`/incidents?limit=${limit}`),

  resolveIncident: (id: string) =>
    request<{ status: string }>(`/incidents/${encodeURIComponent(id)}/resolve`, { method: 'POST' }),

  getHealth: () => request<HealthStatus>('/health'),

  getWatchdogStatus: () => request<Record<string, unknown>>('/watchdog/status'),

  getValidations: (limit = 50) => request<ValidationSummary[]>(`/validations?limit=${limit}`),

  getValidation: (cycleId: string) => request<Record<string, unknown>>(`/validations/${cycleId}`),

  getPerformance: () => request<PerformanceStats>('/analytics/performance'),

  getPnlChart: () => request<PnlPoint[]>('/analytics/pnl-chart'),

  getScenarios: () => request<ScenarioStat[]>('/analytics/scenarios'),
};
