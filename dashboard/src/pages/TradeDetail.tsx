import { useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { api, type TradeFull } from '../api/client';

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

function Accordion({ title, children, defaultOpen = false }: { title: string; children: React.ReactNode; defaultOpen?: boolean }) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <div className="border border-[#2a2a3e] rounded-lg overflow-hidden">
      <button
        onClick={() => setOpen(!open)}
        className="w-full flex items-center justify-between px-4 py-3 bg-[#12121a] text-sm font-semibold text-zinc-300 hover:bg-[#1a1a2e] transition-colors"
      >
        {title}
        <span className={`text-zinc-500 transition-transform ${open ? 'rotate-180' : ''}`}>▾</span>
      </button>
      {open && <div className="p-4 bg-[#1a1a2e]">{children}</div>}
    </div>
  );
}

function KVRow({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex justify-between py-1 text-sm">
      <span className="text-zinc-500">{label}</span>
      <span className="text-white font-mono">{children}</span>
    </div>
  );
}

function JsonBlock({ data }: { data: unknown }) {
  return (
    <pre className="text-xs text-zinc-400 bg-[#12121a] rounded p-3 overflow-x-auto max-h-96">
      {JSON.stringify(data, null, 2)}
    </pre>
  );
}

export default function TradeDetail() {
  const { cycleId } = useParams<{ cycleId: string }>();

  const trade = useQuery({
    queryKey: ['trade-full', cycleId],
    queryFn: () => api.getTradeFull(cycleId!),
    enabled: !!cycleId,
  });

  if (trade.isLoading) {
    return <p className="text-zinc-500 text-sm">Loading trade details...</p>;
  }

  if (trade.error || !trade.data) {
    return (
      <div className="text-center py-12">
        <p className="text-red-400 mb-2">Failed to load trade</p>
        <Link to="/" className="text-blue-400 text-sm hover:underline">← Back to Overview</Link>
      </div>
    );
  }

  const d = trade.data as TradeFull;
  const transcript = d.tribunal_transcript as Record<string, unknown> | null;
  const prosecutor = transcript?.prosecutor_case as Record<string, unknown> | undefined;
  const defense = transcript?.defense_case as Record<string, unknown> | undefined;
  const risk = transcript?.risk_assessment as Record<string, unknown> | undefined;
  const judge = transcript?.judge_verdict as Record<string, unknown> | undefined;

  return (
    <div className="space-y-4">
      {/* Breadcrumb */}
      <div className="flex items-center gap-2 text-sm">
        <Link to="/" className="text-zinc-500 hover:text-zinc-300 transition-colors">Overview</Link>
        <span className="text-zinc-600">›</span>
        <span className="text-zinc-300 font-mono text-xs">{cycleId?.slice(0, 24)}</span>
      </div>

      {/* Summary Bar */}
      <div className="bg-[#1a1a2e] border border-[#2a2a3e] rounded-lg p-4">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-3">
            <h2 className="text-sm font-semibold text-zinc-300">Trade Cycle</h2>
            <VerdictBadge verdict={d.final_verdict} />
          </div>
          <span className="text-xs text-zinc-500">{new Date(d.timestamp).toLocaleString()}</span>
        </div>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
          <div>
            <span className="text-zinc-500 block text-xs">Scenario</span>
            <span className="text-white capitalize">{d.scenario}</span>
          </div>
          <div>
            <span className="text-zinc-500 block text-xs">Direction</span>
            <span className="text-white">
              {(d.research_dossier as Record<string, unknown>)?.direction as string ?? '—'}
            </span>
          </div>
          <div>
            <span className="text-zinc-500 block text-xs">Confidence</span>
            <span className="text-white">
              {(d.research_dossier as Record<string, unknown>)?.confidence != null
                ? `${((d.research_dossier as Record<string, unknown>).confidence as number * 100).toFixed(0)}%`
                : '—'}
            </span>
          </div>
          <div>
            <span className="text-zinc-500 block text-xs">Cycle ID</span>
            <span className="text-zinc-400 font-mono text-xs">{cycleId}</span>
          </div>
        </div>
      </div>

      {/* Tribunal Transcript — per-agent accordions */}
      <div className="space-y-2">
        <h3 className="text-xs font-semibold text-zinc-400 uppercase tracking-wider">Tribunal Transcript</h3>

        <Accordion title="Prosecutor" defaultOpen>
          {prosecutor ? (
            <div className="space-y-2">
              <KVRow label="Thesis">{prosecutor.thesis as string}</KVRow>
              <KVRow label="Direction">{prosecutor.direction as string}</KVRow>
              <KVRow label="Catalyst">{prosecutor.catalyst as string}</KVRow>
              <KVRow label="Invalidation">{prosecutor.invalidation as string}</KVRow>
              <KVRow label="Confidence">{((prosecutor.confidence as number) * 100).toFixed(0)}%</KVRow>
            </div>
          ) : (
            <p className="text-sm text-zinc-500">No prosecutor case</p>
          )}
        </Accordion>

        <Accordion title="Defense">
          {defense ? (
            <div className="space-y-2">
              <KVRow label="Recommendation">{defense.recommendation as string}</KVRow>
              <KVRow label="Hard Objections">{defense.has_hard_objections ? '⛔ Yes' : '✓ None'}</KVRow>
              {Array.isArray(defense.objections) && defense.objections.length > 0 && (
                <div>
                  <span className="text-xs text-zinc-500">Objections:</span>
                  <ul className="list-disc list-inside mt-1">
                    {(defense.objections as string[]).map((obj, i) => (
                      <li key={i} className="text-sm text-zinc-400">{obj}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          ) : (
            <p className="text-sm text-zinc-500">No defense case</p>
          )}
        </Accordion>

        <Accordion title="Risk Officer">
          {risk ? (
            <div className="space-y-2">
              <KVRow label="Position Size">{risk.position_size as number}</KVRow>
              <KVRow label="Stop Price">${(risk.stop_price as number)?.toLocaleString()}</KVRow>
              <KVRow label="Max Loss">${(risk.max_loss as number)?.toFixed(2)}</KVRow>
              <KVRow label="Tier Compliance">{risk.tier_compliance ? '✓ Yes' : '⛔ No'}</KVRow>
              <KVRow label="Daily Risk OK">{risk.daily_risk_ok ? '✓ Yes' : '⛔ No'}</KVRow>
              {Array.isArray(risk.vetoes) && risk.vetoes.length > 0 && (
                <div>
                  <span className="text-xs text-zinc-500">Vetoes:</span>
                  <ul className="list-disc list-inside mt-1">
                    {(risk.vetoes as string[]).map((v, i) => (
                      <li key={i} className="text-sm text-red-400">{v}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          ) : (
            <p className="text-sm text-zinc-500">No risk assessment</p>
          )}
        </Accordion>

        <Accordion title="Judge">
          {judge ? (
            <div className="space-y-2">
              <KVRow label="Verdict"><VerdictBadge verdict={judge.verdict as string} /></KVRow>
              <KVRow label="Confidence">{((judge.confidence as number) * 100).toFixed(0)}%</KVRow>
              <div className="pt-1">
                <span className="text-xs text-zinc-500">Reasoning:</span>
                <p className="text-sm text-zinc-300 mt-1">{judge.reasoning as string}</p>
              </div>
              {Array.isArray(judge.required_conditions) && judge.required_conditions.length > 0 && (
                <div>
                  <span className="text-xs text-zinc-500">Required Conditions:</span>
                  <ul className="list-disc list-inside mt-1">
                    {(judge.required_conditions as string[]).map((c, i) => (
                      <li key={i} className="text-sm text-zinc-400">{c}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          ) : (
            <p className="text-sm text-zinc-500">No judge verdict</p>
          )}
        </Accordion>
      </div>

      {/* Execution Details */}
      {d.trade_intent && (
        <Accordion title="Execution" defaultOpen>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <h4 className="text-xs font-semibold text-zinc-400 mb-2 uppercase">Trade Intent</h4>
              <div className="space-y-1">
                <KVRow label="Direction">{(d.trade_intent as Record<string, unknown>).direction as string}</KVRow>
                <KVRow label="Entry">${((d.trade_intent as Record<string, unknown>).entry_price as number)?.toLocaleString()}</KVRow>
                <KVRow label="Stop">${((d.trade_intent as Record<string, unknown>).stop_price as number)?.toLocaleString()}</KVRow>
                <KVRow label="Size">{(d.trade_intent as Record<string, unknown>).size as number} BTC</KVRow>
                <KVRow label="Hash">
                  <span className="text-xs break-all">
                    {((d.trade_intent as Record<string, unknown>).intent_hash as string)?.slice(0, 32)}...
                  </span>
                </KVRow>
              </div>
            </div>
            {d.execution_receipt && (
              <div>
                <h4 className="text-xs font-semibold text-zinc-400 mb-2 uppercase">Fill</h4>
                <div className="space-y-1">
                  <KVRow label="Fill Price">${((d.execution_receipt as Record<string, unknown>).fill_price as number)?.toLocaleString()}</KVRow>
                  <KVRow label="Fill Size">{(d.execution_receipt as Record<string, unknown>).fill_size as number} BTC</KVRow>
                  <KVRow label="Status">{(d.execution_receipt as Record<string, unknown>).status as string}</KVRow>
                  <KVRow label="Fees">${((d.execution_receipt as Record<string, unknown>).fees as number)?.toFixed(4)}</KVRow>
                </div>
              </div>
            )}
          </div>
        </Accordion>
      )}

      {/* Outcome */}
      {d.outcome && (
        <Accordion title="Outcome" defaultOpen>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
            <div>
              <span className="text-zinc-500 block text-xs">Entry</span>
              <span className="text-white font-mono">${((d.outcome as Record<string, unknown>).entry_price as number)?.toLocaleString()}</span>
            </div>
            <div>
              <span className="text-zinc-500 block text-xs">Exit</span>
              <span className="text-white font-mono">${((d.outcome as Record<string, unknown>).exit_price as number)?.toLocaleString()}</span>
            </div>
            <div>
              <span className="text-zinc-500 block text-xs">PnL</span>
              <span className={`font-mono font-semibold ${(d.outcome as Record<string, unknown>).pnl as number >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                ${((d.outcome as Record<string, unknown>).pnl as number)?.toFixed(4)}
                {' '}({((d.outcome as Record<string, unknown>).pnl_pct as number)?.toFixed(2)}%)
              </span>
            </div>
            <div>
              <span className="text-zinc-500 block text-xs">Duration</span>
              <span className="text-white font-mono">{((d.outcome as Record<string, unknown>).duration_seconds as number)}s</span>
            </div>
          </div>
        </Accordion>
      )}

      {/* Validation */}
      {d.validation && (
        <Accordion title="Validation">
          <div className="mb-3">
            <KVRow label="Overall Score">
              <span className={`font-semibold ${((d.validation as Record<string, unknown>).overall_score as number) >= 0.8 ? 'text-green-400' : 'text-yellow-400'}`}>
                {(((d.validation as Record<string, unknown>).overall_score as number) * 100).toFixed(0)}%
              </span>
            </KVRow>
          </div>
          <JsonBlock data={d.validation} />
        </Accordion>
      )}

      {/* Raw Data */}
      <Accordion title="Research Dossier (raw)">
        <JsonBlock data={d.research_dossier} />
      </Accordion>

      <Accordion title="Technical Confirmation (raw)">
        <JsonBlock data={d.technical_confirmation} />
      </Accordion>
    </div>
  );
}
