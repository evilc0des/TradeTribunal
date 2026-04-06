import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api, type Incident } from '../api/client';

const TIER_LADDER = [
  { tier: 'tier_0', label: 'TIER 0', color: 'gray', maxPos: 0, maxDaily: 0, desc: 'Paper only — no live capital' },
  { tier: 'tier_1', label: 'TIER 1', color: 'blue', maxPos: 0.001, maxDaily: 10, desc: '0.001 BTC, $10/day max' },
  { tier: 'tier_2', label: 'TIER 2', color: 'purple', maxPos: 0.01, maxDaily: 100, desc: '0.01 BTC, $100/day max' },
  { tier: 'tier_3', label: 'TIER 3', color: 'green', maxPos: 0.1, maxDaily: 1000, desc: '0.1 BTC, $1000/day max' },
] as const;

function SeverityBadge({ severity }: { severity: string }) {
  const colors: Record<string, string> = {
    low: 'bg-yellow-900/40 text-yellow-400 border-yellow-700/50',
    medium: 'bg-orange-900/40 text-orange-400 border-orange-700/50',
    high: 'bg-red-900/40 text-red-400 border-red-700/50',
    critical: 'bg-red-900/60 text-red-300 border-red-600',
  };
  return (
    <span className={`px-2 py-0.5 rounded text-xs font-semibold border ${colors[severity] ?? 'bg-gray-800 text-gray-400 border-gray-600'}`}>
      {severity.toUpperCase()}
    </span>
  );
}

export default function Treasury() {
  const queryClient = useQueryClient();
  const treasury = useQuery({ queryKey: ['treasury'], queryFn: api.getTreasury });
  const history = useQuery({ queryKey: ['treasuryHistory'], queryFn: () => api.getTreasuryHistory() });
  const incidents = useQuery({ queryKey: ['incidents'], queryFn: () => api.getIncidents() });
  const reputation = useQuery({ queryKey: ['reputation'], queryFn: api.getReputation });
  const validations = useQuery({ queryKey: ['validations'], queryFn: () => api.getValidations() });

  const resolveIncident = useMutation({
    mutationFn: (id: string) => api.resolveIncident(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['incidents'] });
    },
  });

  const currentTier = (treasury.data as Record<string, unknown>)?.current_tier as string ?? 'tier_0';
  const currentIdx = TIER_LADDER.findIndex((t) => t.tier === currentTier);

  const latestRep = reputation.data?.[0] as Record<string, unknown> | undefined;
  const totalScore = (latestRep?.total_score as number) ?? 0;

  // Promotion thresholds (from treasury.py)
  const promoThreshold = currentIdx < 3 ? [0, 70, 80, 0][currentIdx] : 0;
  const demoThreshold = currentIdx > 0 ? [0, 40, 50, 60][currentIdx] : 0;

  return (
    <div className="space-y-6">
      {/* Tier Ladder */}
      <div className="bg-[#1a1a2e] border border-[#2a2a3e] rounded-lg p-5">
        <h2 className="text-sm font-semibold text-zinc-300 mb-4">Treasury Tier Ladder</h2>
        <div className="flex gap-3">
          {TIER_LADDER.map((t, i) => {
            const isCurrent = i === currentIdx;
            const borderColor = isCurrent
              ? `border-${t.color}-500`
              : 'border-[#2a2a3e]';
            return (
              <div
                key={t.tier}
                className={`flex-1 rounded-lg border-2 p-4 transition-all ${
                  isCurrent
                    ? `${borderColor} bg-${t.color}-900/20 ring-1 ring-${t.color}-500/30`
                    : `${borderColor} bg-[#12121a] opacity-60`
                }`}
              >
                <div className="flex items-center justify-between mb-2">
                  <span className={`text-xs font-bold ${isCurrent ? `text-${t.color}-400` : 'text-zinc-500'}`}>
                    {t.label}
                  </span>
                  {isCurrent && (
                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-white/10 text-white font-medium">
                      CURRENT
                    </span>
                  )}
                </div>
                <p className="text-xs text-zinc-400">{t.desc}</p>
                <div className="mt-2 text-xs text-zinc-500">
                  Max: {t.maxPos} BTC · ${t.maxDaily}/day
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Promotion / Demotion Progress */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="bg-[#1a1a2e] border border-[#2a2a3e] rounded-lg p-4">
          <h3 className="text-xs font-semibold text-zinc-400 mb-3 uppercase tracking-wider">Promotion Progress</h3>
          {promoThreshold > 0 ? (
            <>
              <div className="flex justify-between text-sm mb-1">
                <span className="text-zinc-400">Reputation Score</span>
                <span className="text-white font-mono">{totalScore} / {promoThreshold}</span>
              </div>
              <div className="w-full h-2 rounded-full bg-[#12121a] overflow-hidden">
                <div
                  className="h-full rounded-full bg-green-500 transition-all"
                  style={{ width: `${Math.min(100, (totalScore / promoThreshold) * 100)}%` }}
                />
              </div>
              <p className="text-xs text-zinc-500 mt-2">
                {totalScore >= promoThreshold
                  ? '✓ Eligible for promotion'
                  : `${promoThreshold - totalScore} points needed to reach next tier`}
              </p>
            </>
          ) : (
            <p className="text-sm text-zinc-500">
              {currentIdx === 3 ? 'Already at maximum tier' : 'Start trading to build reputation'}
            </p>
          )}
        </div>

        <div className="bg-[#1a1a2e] border border-[#2a2a3e] rounded-lg p-4">
          <h3 className="text-xs font-semibold text-zinc-400 mb-3 uppercase tracking-wider">Demotion Risk</h3>
          {demoThreshold > 0 ? (
            <>
              <div className="flex justify-between text-sm mb-1">
                <span className="text-zinc-400">Current Score</span>
                <span className={`font-mono ${totalScore <= demoThreshold ? 'text-red-400' : 'text-white'}`}>
                  {totalScore}
                </span>
              </div>
              <div className="flex justify-between text-xs text-zinc-500 mb-1">
                <span>Demotion threshold: {demoThreshold}</span>
              </div>
              <div className="w-full h-2 rounded-full bg-[#12121a] overflow-hidden">
                <div
                  className={`h-full rounded-full transition-all ${
                    totalScore <= demoThreshold ? 'bg-red-500' : 'bg-zinc-600'
                  }`}
                  style={{ width: `${Math.min(100, (demoThreshold / Math.max(totalScore, 1)) * 100)}%` }}
                />
              </div>
              <p className="text-xs text-zinc-500 mt-2">
                {totalScore <= demoThreshold
                  ? '⚠ Score at or below demotion threshold'
                  : `${totalScore - demoThreshold} points above demotion threshold`}
              </p>
            </>
          ) : (
            <p className="text-sm text-zinc-500">At lowest tier — cannot be demoted</p>
          )}
        </div>
      </div>

      {/* Validation History */}
      <div className="bg-[#1a1a2e] border border-[#2a2a3e] rounded-lg p-4">
        <h3 className="text-xs font-semibold text-zinc-400 mb-3 uppercase tracking-wider">Validation History</h3>
        {validations.data && validations.data.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead>
                <tr className="text-xs text-zinc-500 uppercase border-b border-[#2a2a3e]">
                  <th className="pb-2 pr-4">Cycle</th>
                  <th className="pb-2 pr-4">Score</th>
                  <th className="pb-2 pr-4">Checkpoints</th>
                  <th className="pb-2">Time</th>
                </tr>
              </thead>
              <tbody>
                {validations.data.map((v) => (
                  <tr key={v.id} className="border-b border-[#2a2a3e]/50 last:border-0">
                    <td className="py-2 pr-4 font-mono text-xs text-zinc-400">{v.cycle_id.slice(0, 20)}</td>
                    <td className="py-2 pr-4">
                      <span className={`font-mono font-semibold ${v.overall_score >= 0.8 ? 'text-green-400' : v.overall_score >= 0.5 ? 'text-yellow-400' : 'text-red-400'}`}>
                        {(v.overall_score * 100).toFixed(0)}%
                      </span>
                    </td>
                    <td className="py-2 pr-4 text-zinc-400">
                      {v.checkpoints_passed}/{v.checkpoints_total} passed
                    </td>
                    <td className="py-2 text-zinc-500 text-xs">{new Date(v.timestamp).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-sm text-zinc-500">No validations recorded yet.</p>
        )}
      </div>

      {/* Tier History */}
      <div className="bg-[#1a1a2e] border border-[#2a2a3e] rounded-lg p-4">
        <h3 className="text-xs font-semibold text-zinc-400 mb-3 uppercase tracking-wider">Tier History</h3>
        {history.data && history.data.length > 0 ? (
          <div className="space-y-2">
            {history.data.map((entry, i) => (
              <div key={i} className="flex items-center gap-3 text-sm">
                <span className="text-zinc-500 text-xs w-40 shrink-0">
                  {new Date((entry as Record<string, unknown>).timestamp as string).toLocaleString()}
                </span>
                <span className="px-2 py-0.5 rounded text-xs font-semibold bg-blue-900/40 text-blue-400">
                  {((entry as Record<string, unknown>).current_tier as string)?.replace('_', ' ').toUpperCase()}
                </span>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-sm text-zinc-500">No tier changes recorded.</p>
        )}
      </div>

      {/* Incidents */}
      <div className="bg-[#1a1a2e] border border-[#2a2a3e] rounded-lg p-4">
        <h3 className="text-xs font-semibold text-zinc-400 mb-3 uppercase tracking-wider">Incidents</h3>
        {incidents.data && incidents.data.length > 0 ? (
          <div className="space-y-2">
            {incidents.data.map((inc: Incident) => (
              <div key={inc.id} className="flex items-center justify-between bg-[#12121a] rounded p-3">
                <div className="flex items-center gap-3">
                  <SeverityBadge severity={inc.severity} />
                  <span className="text-sm text-zinc-300">{inc.description}</span>
                  <span className="text-xs text-zinc-500">{inc.type}</span>
                </div>
                <div className="flex items-center gap-3">
                  <span className="text-xs text-red-400 font-mono">-{inc.penalty}</span>
                  {!inc.resolved ? (
                    <button
                      onClick={() => resolveIncident.mutate(inc.id)}
                      disabled={resolveIncident.isPending}
                      className="px-2 py-1 rounded text-xs bg-zinc-800 text-zinc-300 hover:bg-zinc-700 transition-colors"
                    >
                      Resolve
                    </button>
                  ) : (
                    <span className="text-xs text-green-500">Resolved</span>
                  )}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-sm text-zinc-500">No incidents recorded.</p>
        )}
      </div>
    </div>
  );
}
