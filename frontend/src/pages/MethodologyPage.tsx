import React, { useEffect, useState } from 'react';
import { AlertTriangle, BookOpen, Calculator, Layers, Scale } from 'lucide-react';
import { apiFetch } from '@/services/api';
import { ErrorState, LoadingSkeleton, StatusBadge } from '@/components/ui/StateViews';

export const MethodologyPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<any>('/methodology')
      .then(setData)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSkeleton rows={6} />;
  if (error) return <ErrorState message={error} />;

  const sens = data.sensitivity_analysis;

  return (
    <div className="space-y-6">
      <div>
        <div className="flex flex-wrap items-center gap-2.5">
          <h1 className="text-2xl font-extrabold tracking-tight text-[#101B35] dark:text-white">
            Index Construction &amp; Statistical Methodology
          </h1>
          <StatusBadge label={data.active_methodology.version_code} tone="info" />
        </div>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Transparent, reproducible formulas, booking-window comparability rules, and sensitivity checks.
        </p>
      </div>

      {/* Experimental Disclaimer */}
      <div className="apix-card border-amber-200 bg-amber-50/70 p-5 dark:border-amber-900/50 dark:bg-amber-950/25">
        <div className="flex items-start gap-3">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" />
          <div className="text-xs leading-relaxed text-amber-950 dark:text-amber-200">
            <p className="text-sm font-bold">Important Official Methodology Distinction</p>
            <p className="mt-1">{data.disclaimer}</p>
          </div>
        </div>
      </div>

      {/* Active Configuration Summary */}
      <div className="grid gap-4 md:grid-cols-3">
        <div className="apix-card p-5">
          <span className="text-xs font-bold uppercase text-slate-500">Active Base Period</span>
          <p className="mt-2 text-lg font-extrabold text-[#101B35] dark:text-white">
            {data.active_base_period.code} (= {data.active_base_period.base_index_value})
          </p>
          <p className="mt-1 text-xs text-slate-500">
            {data.active_base_period.start_date} to {data.active_base_period.end_date}
          </p>
        </div>
        <div className="apix-card p-5">
          <span className="text-xs font-bold uppercase text-slate-500">Aggregation Specification</span>
          <p className="mt-2 text-lg font-extrabold text-[#101B35] dark:text-white">
            {data.active_methodology.name}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Missing-data policy: {data.active_methodology.missing_data_policy}
          </p>
        </div>
        <div className="apix-card p-5">
          <span className="text-xs font-bold uppercase text-slate-500">Verified Weight Sum</span>
          <p className="tabular-nums mt-2 text-lg font-extrabold text-emerald-600">
            Σ w_i = {data.weight_sum.toFixed(4)}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Across {data.route_weights.length} active passenger-weighted corridors
          </p>
        </div>
      </div>

      {/* Formulas & Worked Examples */}
      <div className="space-y-4">
        <h2 className="flex items-center gap-2 text-lg font-bold text-[#101B35] dark:text-white">
          <Calculator className="h-5 w-5 text-blue-600" />
          <span>Core Mathematical Formulas (With Worked Examples)</span>
        </h2>

        <div className="grid gap-4 lg:grid-cols-3">
          {data.formulas.map((f: any) => (
            <div key={f.id} className="apix-card flex flex-col justify-between p-5">
              <div>
                <h3 className="text-base font-bold text-[#101B35] dark:text-white">{f.title}</h3>
                <div className="mt-3 rounded-xl bg-[#101B35] p-3 font-mono text-xs text-cyan-300">
                  {f.formula}
                </div>
                <p className="mt-3 text-xs leading-relaxed text-slate-600 dark:text-slate-300">
                  {f.plain_language}
                </p>
              </div>
              <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs dark:border-slate-800 dark:bg-slate-900/70">
                <span className="font-bold text-[#101B35] dark:text-white">Worked Example: </span>
                <span className="text-slate-600 dark:text-slate-300">{f.worked_example}</span>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Comparability & Missing Data Rules */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="apix-card p-6">
          <h3 className="flex items-center gap-2 text-base font-bold text-[#101B35] dark:text-white">
            <Layers className="h-4 w-4 text-blue-600" />
            <span>Booking-Window Comparability &amp; Tax Separation</span>
          </h3>
          <p className="mt-2 text-xs leading-relaxed text-slate-600 dark:text-slate-300">
            To prevent day-to-day shifts in ticket lead-time availability from distorting the index, daily route fares
            are averaged within each of 5 booking windows and combined using fixed basket weights:
          </p>
          <div className="mt-4 grid grid-cols-5 gap-2 text-center text-xs">
            {Object.entries(data.booking_window_weights).map(([win, w]: any) => (
              <div key={win} className="rounded-xl bg-slate-50 p-2.5 dark:bg-slate-900/70">
                <p className="font-bold text-[#101B35] dark:text-white">{win}d</p>
                <p className="tabular-nums text-blue-600 dark:text-cyan-400">{(w * 100).toFixed(0)}%</p>
              </div>
            ))}
          </div>
          <ul className="mt-4 space-y-2 text-xs text-slate-600 dark:text-slate-300">
            <li>
              <strong>Tax-Inclusive vs Tax-Exclusive:</strong> Both series are computed separately from{' '}
              <code className="font-mono">total_fare</code> and <code className="font-mono">base_fare</code> so policy
              analysts can isolate GST/UDF changes from airline pricing.
            </li>
            <li>
              <strong>Missing Prices &amp; Route Composition:</strong> If a route yields zero valid quotes on day t, the
              most recent comparable price is carried forward (marked <code className="font-mono">imputed=true</code>); if
              unavailable, active route weights are proportionally re-normalized so Σ w_i = 1.0.
            </li>
            <li>
              <strong>Year-over-Year Guardrail:</strong> YoY % change is suppressed until at least 365 days of historical
              index observations are recorded.
            </li>
          </ul>
        </div>

        <div className="apix-card p-6">
          <h3 className="flex items-center gap-2 text-base font-bold text-[#101B35] dark:text-white">
            <Scale className="h-4 w-4 text-cyan-600" />
            <span>Live Sensitivity &amp; Route Weight Table</span>
          </h3>
          {sens?.available && (
            <div className="mt-3 grid grid-cols-2 gap-3 rounded-xl bg-slate-50 p-3 text-xs dark:bg-slate-900/70">
              <div>
                <span className="text-slate-400">Arithmetic vs Geometric Spread</span>
                <p className="tabular-nums font-bold text-[#101B35] dark:text-white">
                  {sens.aggregation_spread >= 0 ? '+' : ''}
                  {sens.aggregation_spread.toFixed(4)} pts
                </p>
              </div>
              <div>
                <span className="text-slate-400">Tax-Incl vs Tax-Excl Gap</span>
                <p className="tabular-nums font-bold text-[#101B35] dark:text-white">
                  {sens.tax_inclusive_vs_exclusive_gap >= 0 ? '+' : ''}
                  {sens.tax_inclusive_vs_exclusive_gap.toFixed(4)} pts
                </p>
              </div>
              <div>
                <span className="text-slate-400">Equal-Weighted Index</span>
                <p className="tabular-nums font-bold text-[#101B35] dark:text-white">
                  {sens.equal_weight_index.toFixed(2)}
                </p>
              </div>
              <div>
                <span className="text-slate-400">+5% Weight Shift ({sens.top_route_code})</span>
                <p className="tabular-nums font-bold text-blue-600 dark:text-cyan-400">
                  {sens.perturbed_top_route_plus_5pct.toFixed(2)} ({sens.sensitivity_delta >= 0 ? '+' : ''}
                  {sens.sensitivity_delta.toFixed(3)})
                </p>
              </div>
            </div>
          )}

          <div className="mt-4 max-h-56 overflow-y-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                  <th className="py-1.5 font-semibold">Corridor</th>
                  <th className="py-1.5 text-right font-semibold">Weight</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                {data.route_weights.map((rw: any) => (
                  <tr key={rw.route_code}>
                    <td className="py-1.5 font-medium">
                      <span className="font-bold">{rw.route_code}</span> · {rw.route_name}
                    </td>
                    <td className="tabular-nums py-1.5 text-right font-semibold">
                      {(rw.weight * 100).toFixed(2)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
};

