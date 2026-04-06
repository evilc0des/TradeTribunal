import { useQuery } from '@tanstack/react-query';
import { api, type PerformanceStats, type PnlPoint, type ScenarioStat } from '../api/client';

function StatCard({ label, value, subtext, color }: { label: string; value: string; subtext?: string; color?: string }) {
  return (
    <div className="bg-[#12121a] rounded-lg p-4">
      <span className="text-xs text-zinc-500 block mb-1">{label}</span>
      <span className={`text-lg font-bold font-mono ${color ?? 'text-white'}`}>{value}</span>
      {subtext && <span className="text-xs text-zinc-500 block mt-0.5">{subtext}</span>}
    </div>
  );
}

function PnlChart({ data }: { data: PnlPoint[] }) {
  if (data.length === 0) return <p className="text-sm text-zinc-500">No data yet.</p>;

  const values = data.map((d) => d.cumulative_pnl);
  const maxVal = Math.max(...values, 0.01);
  const minVal = Math.min(...values, 0);
  const range = maxVal - minVal || 1;
  const chartH = 160;
  const chartW = 100; // percentage

  const zeroY = ((maxVal - 0) / range) * chartH;

  const points = data.map((d, i) => {
    const x = (i / Math.max(data.length - 1, 1)) * chartW;
    const y = ((maxVal - d.cumulative_pnl) / range) * chartH;
    return `${x},${y}`;
  }).join(' ');

  return (
    <div className="relative">
      <svg viewBox={`0 0 ${chartW} ${chartH}`} className="w-full h-40" preserveAspectRatio="none">
        {/* Zero line */}
        <line x1="0" y1={zeroY} x2={chartW} y2={zeroY} stroke="#3f3f46" strokeWidth="0.3" strokeDasharray="1,1" />
        {/* Area fill */}
        <polygon
          points={`0,${zeroY} ${points} ${chartW},${zeroY}`}
          fill={values[values.length - 1] >= 0 ? 'rgba(34,197,94,0.1)' : 'rgba(239,68,68,0.1)'}
        />
        {/* Line */}
        <polyline
          points={points}
          fill="none"
          stroke={values[values.length - 1] >= 0 ? '#22c55e' : '#ef4444'}
          strokeWidth="0.5"
          vectorEffect="non-scaling-stroke"
        />
      </svg>
      <div className="flex justify-between text-xs text-zinc-600 mt-1">
        <span>{new Date(data[0].timestamp).toLocaleDateString()}</span>
        <span className={`font-mono ${values[values.length - 1] >= 0 ? 'text-green-400' : 'text-red-400'}`}>
          ${values[values.length - 1].toFixed(4)}
        </span>
        <span>{new Date(data[data.length - 1].timestamp).toLocaleDateString()}</span>
      </div>
    </div>
  );
}

export default function Analytics() {
  const perf = useQuery({ queryKey: ['performance'], queryFn: api.getPerformance });
  const pnl = useQuery({ queryKey: ['pnl-chart'], queryFn: api.getPnlChart });
  const scenarios = useQuery({ queryKey: ['scenarios'], queryFn: api.getScenarios });

  const p = perf.data as PerformanceStats | undefined;

  return (
    <div className="space-y-6">
      {/* Key Stats Grid */}
      <div className="bg-[#1a1a2e] border border-[#2a2a3e] rounded-lg p-5">
        <h2 className="text-sm font-semibold text-zinc-300 mb-4">Performance Overview</h2>
        {p ? (
          <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
            <StatCard label="Total Trades" value={String(p.total_trades)} />
            <StatCard
              label="Win Rate"
              value={`${(p.win_rate * 100).toFixed(1)}%`}
              color={p.win_rate >= 0.5 ? 'text-green-400' : 'text-red-400'}
            />
            <StatCard
              label="Total PnL"
              value={`$${p.total_pnl.toFixed(4)}`}
              color={p.total_pnl >= 0 ? 'text-green-400' : 'text-red-400'}
            />
            <StatCard
              label="Avg PnL"
              value={`$${p.avg_pnl.toFixed(4)}`}
              color={p.avg_pnl >= 0 ? 'text-green-400' : 'text-red-400'}
            />
            <StatCard
              label="Max Drawdown"
              value={`${(p.max_drawdown_pct * 100).toFixed(1)}%`}
              color={p.max_drawdown_pct > 0.1 ? 'text-red-400' : 'text-zinc-300'}
            />
          </div>
        ) : (
          <p className="text-sm text-zinc-500">Loading...</p>
        )}
      </div>

      {/* Detailed Stats */}
      {p && p.total_trades > 0 && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <StatCard label="Best Trade" value={`$${p.best_trade.toFixed(4)}`} color="text-green-400" />
          <StatCard label="Worst Trade" value={`$${p.worst_trade.toFixed(4)}`} color="text-red-400" />
          <StatCard label="Avg Win" value={`$${p.avg_win.toFixed(4)}`} color="text-green-400" />
          <StatCard label="Avg Loss" value={`$${p.avg_loss.toFixed(4)}`} color="text-red-400" />
          <StatCard label="Max Win Streak" value={String(p.max_consecutive_wins)} />
          <StatCard label="Max Loss Streak" value={String(p.max_consecutive_losses)} />
        </div>
      )}

      {/* PnL Chart */}
      <div className="bg-[#1a1a2e] border border-[#2a2a3e] rounded-lg p-5">
        <h2 className="text-sm font-semibold text-zinc-300 mb-4">Cumulative PnL</h2>
        {pnl.data ? <PnlChart data={pnl.data} /> : <p className="text-sm text-zinc-500">Loading...</p>}
      </div>

      {/* Per-trade PnL Bar Chart */}
      {pnl.data && pnl.data.length > 0 && (
        <div className="bg-[#1a1a2e] border border-[#2a2a3e] rounded-lg p-5">
          <h2 className="text-sm font-semibold text-zinc-300 mb-4">Per-Trade PnL</h2>
          <div className="flex items-end gap-1 h-24">
            {pnl.data.map((point, i) => {
              const maxAbs = Math.max(...pnl.data!.map((d) => Math.abs(d.pnl)), 0.001);
              const h = (Math.abs(point.pnl) / maxAbs) * 100;
              return (
                <div
                  key={i}
                  className="flex-1 min-w-1 transition-all"
                  title={`$${point.pnl.toFixed(4)} @ ${new Date(point.timestamp).toLocaleString()}`}
                >
                  <div
                    className={`rounded-sm ${point.pnl >= 0 ? 'bg-green-500/70' : 'bg-red-500/70'}`}
                    style={{
                      height: `${Math.max(h, 4)}%`,
                      marginTop: point.pnl >= 0 ? 'auto' : undefined,
                    }}
                  />
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Scenario Breakdown */}
      <div className="bg-[#1a1a2e] border border-[#2a2a3e] rounded-lg p-5">
        <h2 className="text-sm font-semibold text-zinc-300 mb-4">Scenario Breakdown</h2>
        {scenarios.data && scenarios.data.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead>
                <tr className="text-xs text-zinc-500 uppercase border-b border-[#2a2a3e]">
                  <th className="pb-2 pr-4">Scenario</th>
                  <th className="pb-2 pr-4">Trades</th>
                  <th className="pb-2 pr-4">Win Rate</th>
                  <th className="pb-2 pr-4">Total PnL</th>
                  <th className="pb-2">Avg PnL</th>
                </tr>
              </thead>
              <tbody>
                {(scenarios.data as ScenarioStat[]).map((s) => (
                  <tr key={s.scenario} className="border-b border-[#2a2a3e]/50 last:border-0">
                    <td className="py-2 pr-4 capitalize text-white">{s.scenario}</td>
                    <td className="py-2 pr-4 font-mono text-zinc-400">{s.trades}</td>
                    <td className="py-2 pr-4">
                      <span className={`font-mono ${s.win_rate >= 0.5 ? 'text-green-400' : 'text-red-400'}`}>
                        {(s.win_rate * 100).toFixed(0)}%
                      </span>
                    </td>
                    <td className="py-2 pr-4">
                      <span className={`font-mono ${s.total_pnl >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                        ${s.total_pnl.toFixed(4)}
                      </span>
                    </td>
                    <td className="py-2">
                      <span className={`font-mono ${s.avg_pnl >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                        ${s.avg_pnl.toFixed(4)}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-sm text-zinc-500">No scenario data yet. Run some cycles first.</p>
        )}
      </div>
    </div>
  );
}
