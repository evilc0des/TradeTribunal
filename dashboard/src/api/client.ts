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
  errors: string[];
  timestamp: string;
}

export interface HealthStatus {
  status: string;
  treasury_tier: string;
  can_trade: boolean;
  total_outcomes: number;
  total_incidents: number;
}

export const api = {
  runCycle: (scenario: string) =>
    request<CycleDetail>('/cycle/run', {
      method: 'POST',
      body: JSON.stringify({ scenario }),
    }),

  getTrades: () => request<CycleSummary[]>('/trades'),

  getTrade: (cycleId: string) => request<Record<string, unknown>>(`/trades/${cycleId}`),

  getTreasury: () => request<Record<string, unknown>>('/treasury'),

  getReputation: () => request<Record<string, unknown>[]>('/reputation'),

  getIncidents: () =>
    request<{ id: string; type: string; severity: string; description: string; penalty: number; timestamp: string }[]>(
      '/incidents'
    ),

  getHealth: () => request<HealthStatus>('/health'),
};
