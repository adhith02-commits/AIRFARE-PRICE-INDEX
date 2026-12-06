import React, { useEffect, useState } from 'react';
import { CheckCircle2, Lock, Radio, ShieldAlert, ShieldCheck } from 'lucide-react';
import { apiFetch } from '@/services/api';
import type { SourceItem } from '@/types';
import { ErrorState, LoadingSkeleton, StatusBadge } from '@/components/ui/StateViews';

export const SourcesPage: React.FC = () => {
  const [sources, setSources] = useState<SourceItem[]>([]);
  const [airlines, setAirlines] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      apiFetch<{ items: SourceItem[] }>('/sources'),
      apiFetch<{ items: any[] }>('/airlines'),
    ])
      .then(([s, a]) => {
        setSources(s.items || []);
        setAirlines(a.items || []);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSkeleton rows={6} />;
  if (error) return <ErrorState message={error} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold tracking-tight text-[#101B35] dark:text-white">
          Airline &amp; OTA Data Source Intelligence
        </h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Modular collection adapters with explicit integration verification, rate-limit controls, and zero anti-bot bypasses.
        </p>
      </div>

      {/* Compliance Banner */}
      <div className="apix-card border-blue-200/80 bg-blue-50/40 p-5 dark:border-blue-900/50 dark:bg-blue-950/20">
        <div className="flex items-start gap-3">
          <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-blue-600 dark:text-cyan-400" />
          <div className="space-y-1 text-xs leading-relaxed text-slate-700 dark:text-slate-300">
            <p className="text-sm font-bold text-[#101B35] dark:text-white">
              Strict Collection Compliance &amp; Honest Source Attribution
            </p>
            <p>
              Every adapter checks <code className="font-mono">robots.txt</code>, enforces exponential back-off, collects zero
              personal passenger information (PII), and immediately halts upon HTTP 403/429 or CAPTCHA challenges.
              Live airline/OTA adapters remain transparently marked <strong>Pending Live Permission</strong> until
              authorized partner credentials or official MoCA/DGCA endpoints are configured.
            </p>
          </div>
        </div>
      </div>

      {/* Source Adapter Cards */}
      <div className="grid gap-4 md:grid-cols-2">
        {sources.map((src) => {
          const isOperationalSyn = src.integration_status === 'operational_synthetic';
          const isLiveOp = src.integration_status === 'operational_live';
          const tone = isLiveOp
            ? 'success'
            : isOperationalSyn
            ? 'info'
            : src.integration_status === 'blocked_by_target'
            ? 'danger'
            : 'warning';

          const statusLabel =
            src.integration_status === 'operational_synthetic'
              ? 'Operational (Synthetic Demo)'
              : src.integration_status === 'operational_live'
              ? 'Operational (Live)'
              : src.integration_status === 'blocked_by_target'
              ? 'Blocked — Halted'
              : 'Pending Live Credentials';

          return (
            <div key={src.code} className="apix-card p-5">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <Radio className="h-4 w-4 text-blue-600 dark:text-cyan-400" />
                    <h3 className="text-base font-bold text-[#101B35] dark:text-white">{src.name}</h3>
                  </div>
                  <p className="mt-0.5 font-mono text-[11px] text-slate-500">
                    {src.code} · {src.adapter_class}
                  </p>
                </div>
                <StatusBadge label={statusLabel} tone={tone} />
              </div>

              <p className="mt-3 text-xs text-slate-600 dark:text-slate-300">{src.attribution_text}</p>

              <div className="mt-4 grid grid-cols-2 gap-3 rounded-xl bg-slate-50 p-3 text-xs sm:grid-cols-4 dark:bg-slate-900/70">
                <div>
                  <span className="text-slate-400">Observations</span>
                  <p className="tabular-nums font-bold text-[#101B35] dark:text-white">
                    {src.observations_count.toLocaleString('en-IN')}
                  </p>
                </div>
                <div>
                  <span className="text-slate-400">Availability</span>
                  <p className="tabular-nums font-bold text-[#101B35] dark:text-white">
                    {src.availability_pct.toFixed(1)}%
                  </p>
                </div>
                <div>
                  <span className="text-slate-400">Error Rate</span>
                  <p className="tabular-nums font-bold text-[#101B35] dark:text-white">
                    {src.error_rate_pct.toFixed(1)}%
                  </p>
                </div>
                <div>
                  <span className="text-slate-400">Avg Latency</span>
                  <p className="tabular-nums font-bold text-[#101B35] dark:text-white">
                    {src.avg_response_ms.toFixed(1)} ms
                  </p>
                </div>
              </div>

              <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500">
                <span className="inline-flex items-center gap-1">
                  {src.is_enabled ? (
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                  ) : (
                    <ShieldAlert className="h-3.5 w-3.5 text-red-500" />
                  )}
                  {src.is_enabled ? 'Enabled' : 'Disabled'} · Rate cap {src.rate_limit_rpm} req/min · robots.txt:{' '}
                  {src.robots_txt_policy}
                </span>
                <span>
                  Last success:{' '}
                  {src.last_success_at ? new Date(src.last_success_at).toLocaleString() : 'Awaiting live integration'}
                </span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Monitored Carriers Overview */}
      <div className="apix-card p-5">
        <h3 className="mb-3 text-base font-bold text-[#101B35] dark:text-white">
          Monitored Domestic Carriers
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                <th className="py-2 font-semibold">Carrier</th>
                <th className="py-2 font-semibold">Type</th>
                <th className="py-2 text-right font-semibold">Est. Market Share</th>
                <th className="py-2 text-right font-semibold">Avg Total Fare</th>
                <th className="py-2 text-right font-semibold">Tax Share</th>
                <th className="py-2 text-right font-semibold">Observations</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
              {airlines.map((al) => (
                <tr key={al.iata_code}>
                  <td className="py-2.5 font-bold text-[#101B35] dark:text-white">
                    {al.name} ({al.iata_code})
                  </td>
                  <td className="py-2.5">
                    <StatusBadge label={al.carrier_type} tone={al.carrier_type === 'FSC' ? 'info' : 'neutral'} />
                  </td>
                  <td className="tabular-nums py-2.5 text-right">{al.market_share_pct}%</td>
                  <td className="tabular-nums py-2.5 text-right font-semibold">
                    {al.stats ? `₹${al.stats.avg_total_fare.toLocaleString('en-IN')}` : '—'}
                  </td>
                  <td className="tabular-nums py-2.5 text-right">
                    {al.stats ? `${al.stats.tax_share_pct.toFixed(1)}%` : '—'}
                  </td>
                  <td className="tabular-nums py-2.5 text-right text-slate-500">
                    {al.stats?.observations?.toLocaleString('en-IN') ?? '0'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

