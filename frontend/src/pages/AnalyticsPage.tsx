import React, { useEffect, useState } from 'react';
import { BarChart3, Info, TrendingUp } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { apiFetch } from '@/services/api';
import { ErrorState, LoadingSkeleton, StatCard } from '@/components/ui/StateViews';

export const AnalyticsPage: React.FC = () => {
  const [analytics, setAnalytics] = useState<any>(null);
  const [quality, setQuality] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([apiFetch<any>('/analytics'), apiFetch<any>('/data-quality')])
      .then(([a, q]) => {
        setAnalytics(a);
        setQuality(q);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSkeleton rows={6} />;
  if (error) return <ErrorState message={error} />;
  if (!analytics?.has_data) return <ErrorState message="No cleaned observations available for analytics." />;

  const decomp = analytics.fare_decomposition;
  const corr = analytics.correlations;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold tracking-tight text-[#101B35] dark:text-white">
          Advanced Statistical &amp; Econometric Analytics
        </h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Moving averages, lead-time elasticity, weekend premiums, volatility rankings, dispersion, and outlier audits.
        </p>
      </div>

      {/* Statistical KPIs */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          label="Mean Payable Fare"
          value={`₹${decomp.avg_total_fare.toLocaleString('en-IN')}`}
          subtext={`Base ₹${decomp.avg_base_fare.toLocaleString('en-IN')} · Taxes ₹${decomp.avg_taxes.toLocaleString('en-IN')}`}
        />
        <StatCard
          label="Effective Tax Contribution"
          value={`${decomp.tax_share_pct.toFixed(1)}%`}
          subtext={`Mandatory carrier charges avg ₹${decomp.avg_mandatory_charges.toFixed(0)}`}
        />
        <StatCard
          label="Lead-Time Correlation (r)"
          value={corr.lead_days_vs_total_fare.toFixed(3)}
          subtext="Pearson r: advance booking days vs fare"
          icon={<TrendingUp className="h-4 w-4" />}
        />
        <StatCard
          label="Distance Correlation (r)"
          value={corr.distance_km_vs_total_fare.toFixed(3)}
          subtext="Pearson r: corridor distance vs fare"
          icon={<BarChart3 className="h-4 w-4" />}
        />
      </div>

      {/* Observational non-causal notice */}
      <div className="apix-card flex items-start gap-2.5 p-4 text-xs text-slate-600 dark:text-slate-300">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-blue-600" />
        <span>
          <strong>Statistical Scope:</strong> {corr.statistical_note} Trend decomposition (7-day &amp; 14-day moving
          averages and short-run residuals) is {analytics.trend_decomposition_available ? 'active' : 'limited due to short history'}.
        </span>
      </div>

      {/* Moving Averages & Trend Decomposition + Weekend vs Weekday */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="apix-card p-5 lg:col-span-8">
          <h3 className="text-base font-bold text-[#101B35] dark:text-white">
            Daily Fare Trend with 7-Day &amp; 14-Day Moving Averages
          </h3>
          <p className="mb-4 text-xs text-slate-500">
            Smoothed moving averages separate persistent fare drift from daily booking noise
          </p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={analytics.daily_moving_averages}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.25} />
                <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                <YAxis domain={['auto', 'auto']} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Line type="monotone" dataKey="avg_total_fare" name="Daily Avg (₹)" stroke="#94A3B8" strokeWidth={1.5} dot={false} />
                <Line type="monotone" dataKey="ma_7d" name="7-Day MA (₹)" stroke="#2563EB" strokeWidth={2.5} dot={false} />
                <Line type="monotone" dataKey="ma_14d" name="14-Day MA (₹)" stroke="#06B6D4" strokeWidth={2.5} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="apix-card p-5 lg:col-span-4">
          <h3 className="text-base font-bold text-[#101B35] dark:text-white">
            Weekend vs Weekday Comparison
          </h3>
          <p className="mb-4 text-xs text-slate-500">Mon–Thu vs Fri–Sun fare structure</p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics.weekend_vs_weekday}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.25} />
                <XAxis dataKey="segment" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey="avg_base_fare" name="Base (₹)" stackId="a" fill="#101B35" />
                <Bar dataKey="avg_taxes" name="Taxes (₹)" stackId="a" fill="#06B6D4" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Booking Window Elasticity + Outlier Breakdown */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="apix-card p-5">
          <h3 className="text-base font-bold text-[#101B35] dark:text-white">
            Booking-Window Elasticity (% Premium vs 15–30d Baseline)
          </h3>
          <p className="mb-4 text-xs text-slate-500">Quantifies close-in fare escalation relative to advance purchases</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics.booking_window_curve}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.25} />
                <XAxis dataKey="booking_window" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="premium_vs_baseline_pct" name="Premium vs 15-30d (%)" fill="#2563EB" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="apix-card p-5">
          <h3 className="text-base font-bold text-[#101B35] dark:text-white">
            Data Cleaning &amp; Exclusion Audit Breakdown
          </h3>
          <p className="mb-4 text-xs text-slate-500">
            Total excluded records preserved for audit: {quality?.total_excluded_quotes ?? 0}
          </p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={quality?.exclusion_breakdown || []}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.25} />
                <XAxis dataKey="reason" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" name="Flagged Records" fill="#F59E0B" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Route Volatility & Inflation Ranking Table */}
      <div className="apix-card p-5">
        <h3 className="mb-3 text-base font-bold text-[#101B35] dark:text-white">
          Route Volatility, Dispersion &amp; Period Inflation Ranking
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                <th className="py-2 font-semibold">Route</th>
                <th className="py-2 text-right font-semibold">Mean Fare</th>
                <th className="py-2 text-right font-semibold">Median</th>
                <th className="py-2 text-right font-semibold">IQR Dispersion</th>
                <th className="py-2 text-right font-semibold">Std Dev</th>
                <th className="py-2 text-right font-semibold">Volatility (CV)</th>
                <th className="py-2 text-right font-semibold">Period Inflation</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
              {analytics.route_comparison.map((rc: any) => (
                <tr key={rc.route_code}>
                  <td className="py-2.5 font-bold text-[#101B35] dark:text-white">
                    {rc.route_code} <span className="font-normal text-slate-500">({rc.route_name})</span>
                  </td>
                  <td className="tabular-nums py-2.5 text-right font-semibold">₹{rc.avg_total_fare.toLocaleString('en-IN')}</td>
                  <td className="tabular-nums py-2.5 text-right">₹{rc.median_fare.toLocaleString('en-IN')}</td>
                  <td className="tabular-nums py-2.5 text-right">₹{rc.iqr_dispersion.toLocaleString('en-IN')}</td>
                  <td className="tabular-nums py-2.5 text-right">₹{rc.std_dev.toLocaleString('en-IN')}</td>
                  <td className="tabular-nums py-2.5 text-right font-semibold text-blue-600 dark:text-cyan-400">
                    {rc.volatility_cv.toFixed(2)}%
                  </td>
                  <td
                    className={`tabular-nums py-2.5 text-right font-bold ${
                      rc.period_inflation_pct >= 0 ? 'text-red-600' : 'text-emerald-600'
                    }`}
                  >
                    {rc.period_inflation_pct >= 0 ? '+' : ''}
                    {rc.period_inflation_pct.toFixed(2)}%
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

