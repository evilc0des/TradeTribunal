import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api, type CycleDetail, type CycleSummary, type HealthStatus } from '../api/client';

const SCENARIOS = ['bullish', 'bearish', 'blackout', 'conflicting'] as const;

function VerdictBadge({ verdict }: { verdict: string }) {
  const colors: Record<string, string> = {
    approve: 'bg-green-900/50 text-green-400 border-green-700',
    reject: 'bg-red-900/50 text-red-400 border-red-700',
    defer: 'bg-yellow-900/50 text-yellow-400 border-yellow-700',
  };
  return (
    <span className={`px-2 py-0.5 rounded text-xs font-semibold border ${colors[verdict] ?? 'bg-gray-800 text-gray-400 border-gray-600'}`}>
      {verdict.toUpperCase()}
    </span>
  );
}

function TierBadge({ tier }: { tier: string }) {
  const colors: Record<string, string> = {
    tier_0: 'bg-gray-800 text-gray-400',
    tier_1: 'bg-blue-900/50 text-blue-400',
    tier_2: 'bg-purple-900/50 text-purple-400',
    tier_3: 'bg-green-900/50 text-green-400',
  };
  return (
    <span className={`px-2 py-0.5 rounded text-xs font-semibold ${colors[tier] ?? 'bg-gray-800'}`}>
      {tier.replace('_', ' ').toUpperCase()}
    </span>
  );
}

export default function Overview() {
  const queryClient = useQueryClient();
  const [lastResult, setLastResult] = useState<CycleDetail | null>(null);

  const health = useQuery({ queryKey: ['health'], queryFn: api.getHealth, refetchInterval: 5000 });
  const trades = useQuery({ queryKey: ['trades'], queryFn: api.getTrades });

  const runCycle = useMutation({
    mutationFn: (scenario: string) => api.runCycle(scenario),
    onSuccess: (data) => {
      setLastResult(data);
      queryClient.invalidateQueries({ queryKey: ['trades'] });
      queryClient.invalidateQueries({ queryKey: ['health'] });
    },
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Trade Tribunal</h1>
          <p className="text-sm text-zinc-400">Trust-gated autonomous trading agent</p>
        </div>
        {health.data && (
          <div className="flex items-center gap-4 text-sm">
            <div className="flex items-center gap-2">
              <div className={`w-2 h-2 rounded-full ${health.data.status === 'ok' ? 'bg-green-500' : 'bg-red-500'}`} />
              <span className="text-zinc-400">System</span>
            </div>
            <TierBadge tier={health.data.treasury_tier} />
            <span className="text-zinc-500">{health.data.total_outcomes} trades</span>
          </div>
        )}
      </div>

      {/* Run Cycle Controls */}
      <div className="bg-[#1a1a2e] border border-[#2a2a3e] rounded-lg p-4">
        <h2 className="text-sm font-semibold text-zinc-300 mb-3">Run Trade Cycle</h2>
        <div className="flex gap-2 flex-wrap">
          {SCENARIOS.map((s) => (
            <button
              key={s}
              onClick={() => runCycle.mutate(s)}
              disabled={runCycle.isPending}
              className="px-4 py-2 rounded-md text-sm font-medium bg-[#12121a] border border-[#2a2a3e] text-zinc-300 hover:border-blue-500 hover:text-blue-400 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {runCycle.isPending ? '...' : s.charAt(0).toUpperCase() + s.slice(1)}
            </button>
          ))}
        </div>
      </div>

      {/* Last Result */}
      {lastResult && (
        <div className="bg-[#1a1a2e] border border-[#2a2a3e] rounded-lg p-4 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-zinc-300">Latest Cycle Result</h2>
            <VerdictBadge verdict={lastResult.final_verdict} />
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
            <div>
              <span className="text-zinc-500 block">Scenario</span>
              <span className="text-white font-medium">{lastResult.scenario}</span>
            </div>
            <div>
              <span className="text-zinc-500 block">Direction</span>
              <span className="text-white font-medium">
                {(lastResult.research_dossier as Record<string, unknown>).direction as string}
              </span>
            </div>
            <div>
              <span className="text-zinc-500 block">Confidence</span>
              <span className="text-white font-medium">
                {((lastResult.research_dossier as Record<string, unknown>).confidence as number * 100).toFixed(0)}%
              </span>
            </div>
            <div>
              <span className="text-zinc-500 block">Cycle ID</span>
              <span className="text-zinc-400 font-mono text-xs">{lastResult.cycle_id}</span>
            </div>
          </div>

          {/* Tribunal Summary */}
          <div className="border-t border-[#2a2a3e] pt-3">
            <h3 className="text-xs font-semibold text-zinc-400 mb-2 uppercase tracking-wider">Tribunal</h3>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-3 text-sm">
              <div className="bg-[#12121a] rounded p-2">
                <span className="text-zinc-500 block text-xs">Prosecutor</span>
                <span className="text-white">
                  {(((lastResult.tribunal_transcript as Record<string, unknown>).prosecutor_case as Record<string, unknown>)?.confidence as number * 100).toFixed(0)}% confidence
                </span>
              </div>
              <div className="bg-[#12121a] rounded p-2">
                <span className="text-zinc-500 block text-xs">Defense</span>
                <span className="text-white">
                  {((lastResult.tribunal_transcript as Record<string, unknown>).defense_case as Record<string, unknown>)?.has_hard_objections ? '⛔ Hard objections' : '✓ No hard objections'}
                </span>
              </div>
              <div className="bg-[#12121a] rounded p-2">
                <span className="text-zinc-500 block text-xs">Risk</span>
                <span className="text-white">
                  {((lastResult.tribunal_transcript as Record<string, unknown>).risk_assessment as Record<string, unknown>)?.tier_compliance ? '✓ Compliant' : '⛔ Non-compliant'}
                </span>
              </div>
              <div className="bg-[#12121a] rounded p-2">
                <span className="text-zinc-500 block text-xs">Judge</span>
                <span className="text-white">
                  {((lastResult.tribunal_transcript as Record<string, unknown>).judge_verdict as Record<string, unknown>)?.verdict as string}
                </span>
              </div>
            </div>
          </div>

          {/* Execution Details */}
          {lastResult.trade_intent && (
            <div className="border-t border-[#2a2a3e] pt-3">
              <h3 className="text-xs font-semibold text-zinc-400 mb-2 uppercase tracking-wider">Execution</h3>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
                <div>
                  <span className="text-zinc-500 block text-xs">Fill Price</span>
                  <span className="text-white font-mono">
                    ${(lastResult.execution_receipt as Record<string, unknown>)?.fill_price as number
                      ? ((lastResult.execution_receipt as Record<string, unknown>).fill_price as number).toLocaleString(undefined, { minimumFractionDigits: 2 })
                      : '-'}
                  </span>
                </div>
                <div>
                  <span className="text-zinc-500 block text-xs">Size</span>
                  <span className="text-white font-mono">
                    {(lastResult.execution_receipt as Record<string, unknown>)?.fill_size as number} BTC
                  </span>
                </div>
                <div>
                  <span className="text-zinc-500 block text-xs">PnL</span>
                  <span className={`font-mono ${(lastResult.outcome as Record<string, unknown>)?.pnl as number >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                    ${((lastResult.outcome as Record<string, unknown>)?.pnl as number)?.toFixed(4)}
                    {' '}({((lastResult.outcome as Record<string, unknown>)?.pnl_pct as number)?.toFixed(2)}%)
                  </span>
                </div>
                <div>
                  <span className="text-zinc-500 block text-xs">Intent Hash</span>
                  <span className="text-zinc-400 font-mono text-xs break-all">
                    {((lastResult.trade_intent as Record<string, unknown>)?.intent_hash as string)?.slice(0, 20)}...
                  </span>
                </div>
              </div>
            </div>
          )}

          {/* Reputation & Treasury */}
          {lastResult.reputation && (
            <div className="border-t border-[#2a2a3e] pt-3">
              <h3 className="text-xs font-semibold text-zinc-400 mb-2 uppercase tracking-wider">Trust</h3>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
                <div>
                  <span className="text-zinc-500 block text-xs">Reputation</span>
                  <span className="text-white font-semibold">
                    {(lastResult.reputation as Record<string, unknown>)?.total_score as number}/100
                  </span>
                </div>
                <div>
                  <span className="text-zinc-500 block text-xs">Win Rate</span>
                  <span className="text-white">
                    {((lastResult.reputation as Record<string, unknown>)?.win_rate as number * 100).toFixed(0)}%
                  </span>
                </div>
                <div>
                  <span className="text-zinc-500 block text-xs">Treasury Tier</span>
                  <TierBadge tier={(lastResult.treasury_snapshot as Record<string, unknown>)?.current_tier as string} />
                </div>
                <div>
                  <span className="text-zinc-500 block text-xs">Max Position</span>
                  <span className="text-white font-mono">
                    {(lastResult.treasury_snapshot as Record<string, unknown>)?.max_position_size as number} BTC
                  </span>
                </div>
              </div>
            </div>
          )}

          {lastResult.errors.length > 0 && (
            <div className="border-t border-red-900 pt-3">
              <h3 className="text-xs font-semibold text-red-400 mb-1">Errors</h3>
              {lastResult.errors.map((e, i) => (
                <p key={i} className="text-sm text-red-300">{e}</p>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Trade History */}
      <div className="bg-[#1a1a2e] border border-[#2a2a3e] rounded-lg p-4">
        <h2 className="text-sm font-semibold text-zinc-300 mb-3">Trade History</h2>
        {trades.data && trades.data.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead>
                <tr className="text-xs text-zinc-500 uppercase border-b border-[#2a2a3e]">
                  <th className="pb-2 pr-4">Cycle</th>
                  <th className="pb-2 pr-4">Scenario</th>
                  <th className="pb-2 pr-4">Verdict</th>
                  <th className="pb-2">Time</th>
                </tr>
              </thead>
              <tbody>
                {trades.data.map((t: CycleSummary) => (
                  <tr key={t.cycle_id} className="border-b border-[#2a2a3e]/50 last:border-0">
                    <td className="py-2 pr-4 font-mono text-xs text-zinc-400">{t.cycle_id.slice(0, 20)}</td>
                    <td className="py-2 pr-4 capitalize">{t.scenario}</td>
                    <td className="py-2 pr-4"><VerdictBadge verdict={t.final_verdict} /></td>
                    <td className="py-2 text-zinc-500 text-xs">{new Date(t.timestamp).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-zinc-500 text-sm">No trades yet. Run a cycle to get started.</p>
        )}
      </div>
    </div>
  );
}
