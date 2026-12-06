import React, { useEffect, useState } from 'react';
import {
  Activity,
  Calendar,
  Download,
  FileSpreadsheet,
  FileText,
  Filter,
  Info,
  Plane,
  Radio,
  ShieldCheck,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { apiFetch, getExportUrl } from '@/services/api';
import type { IndexHistoryItem, LatestIndexData, RouteItem } from '@/types';
import { EmptyState, ErrorState, LoadingSkeleton, StatCard, StatusBadge } from '@/components/ui/StateViews';

const BOOKING_WINDOWS = ['1-3', '4-7', '8-14', '15-30', '31-60'];

export const DashboardPage: React.FC = () => {
  const [latest, setLatest] = useState<LatestIndexData | null>(null);
  const [history, setHistory] = useState<IndexHistoryItem[]>([]);
  const [monthly, setMonthly] = useState<any[]>([]);
  const [routes, setRoutes] = useState<RouteItem[]>([]);
  const [analytics, setAnalytics] = useState<any>(null);
  const [quality, setQuality] = useState<any>(null);
  const [sources, setSources] = useState<any[]>([]);

  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [routeFilter, setRouteFilter] = useState('');
  const [airlineFilter, setAirlineFilter] = useState('');
  const [sourceFilter, setSourceFilter] = useState('');
  const [taxMode, setTaxMode] = useState<'inclusive' | 'exclusive'>('inclusive');

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const qs = new URLSearchParams();
      if (startDate) qs.set('start_date', startDate);
      if (endDate) qs.set('end_date', endDate);
      if (routeFilter) qs.set('route_code', routeFilter);
      if (airlineFilter) qs.set('airline_code', airlineFilter);
      if (sourceFilter) qs.set('source_code', sourceFilter);

      const histQs = new URLSearchParams();
      if (startDate) histQs.set('start_date', startDate);
      if (endDate) histQs.set('end_date', endDate);

      const [lat, hist, mon, rts, ana, dq, srcs] = await Promise.all([
        apiFetch<LatestIndexData>('/index/latest'),
        apiFetch<{ items: IndexHistoryItem[] }>(`/index/history?${histQs.toString()}`),
        apiFetch<{ items: any[] }>('/index/monthly'),
        apiFetch<{ items: RouteItem[] }>('/routes'),
        apiFetch<any>(`/analytics?${qs.toString()}`),
        apiFetch<any>('/data-quality'),
        apiFetch<{ items: any[] }>('/sources'),
      ]);
      setLatest(lat);
      setHistory(hist.items || []);
      setMonthly(mon.items || []);
      setRoutes(rts.items || []);
      setAnalytics(ana);
      setQuality(dq);
      setSources(srcs.items || []);
    } catch (e: any) {
      setError(e.message || 'Failed to load dashboard data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [startDate, endDate, routeFilter, airlineFilter, sourceFilter]);

  if (loading && !latest) {
    return <LoadingSkeleton rows={6} />;
  }
  if (error) {
    return <ErrorState message={error} onRetry={loadData} />;
  }

  const heatmapRows = analytics?.heatmap || [];

  return (
    <div className="space-y-6">
      {/* Header & Exports */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-2xl font-extrabold tracking-tight text-[#101B35] dark:text-white">
              National Airfare Price Index Dashboard
            </h1>
            {latest && (
              <StatusBadge
                label={latest.synthetic_demo_mode ? 'Synthetic Demo Data' : 'Live Permitted Data'}
                tone={latest.synthetic_demo_mode ? 'warning' : 'success'}
              />
            )}
          </div>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Route-weighted high-frequency domestic economy airfare intelligence · Last collection:{' '}
            <span className="font-medium text-[#101B35] dark:text-slate-200">
              {latest?.last_collection_at ? new Date(latest.last_collection_at).toLocaleString() : 'Not yet run'}
            </span>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <a href={getExportUrl('csv')} className="apix-btn-secondary py-2 px-3 text-xs">
            <Download className="h-3.5 w-3.5" /> CSV
          </a>
          <a href={getExportUrl('xlsx')} className="apix-btn-secondary py-2 px-3 text-xs">
            <FileSpreadsheet className="h-3.5 w-3.5" /> Excel
          </a>
          <a href={getExportUrl('pdf')} className="apix-btn-primary py-2 px-3.5 text-xs">
            <FileText className="h-3.5 w-3.5" /> PDF Report
          </a>
        </div>
      </div>

      {/* KPI Strip */}
      {latest && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          <StatCard
            label={taxMode === 'inclusive' ? 'APIx Index (Tax-Inclusive)' : 'APIx Index (Tax-Exclusive)'}
            value={(taxMode === 'inclusive'
              ? latest.index_arithmetic_inclusive
              : latest.index_arithmetic_exclusive
            ).toFixed(2)}
            delta={latest.daily_change_pct}
            subtext={`Base ${latest.base_index_value} (${latest.base_period_code}) · Geom: ${latest.index_geometric_inclusive.toFixed(2)}`}
            icon={<Activity className="h-4 w-4" />}
          />
          <StatCard
            label="Weekly / Monthly Change"
            value={
              latest.weekly_change_pct !== null
                ? `${latest.weekly_change_pct >= 0 ? '+' : ''}${latest.weekly_change_pct.toFixed(2)}% (7D)`
                : 'N/A'
            }
            subtext={
              latest.monthly_change_pct !== null
                ? `30D Change: ${latest.monthly_change_pct >= 0 ? '+' : ''}${latest.monthly_change_pct.toFixed(2)}%`
                : 'Awaiting 30-day window'
            }
            icon={<Calendar className="h-4 w-4" />}
          />
          <StatCard
            label="Year-over-Year (YoY)"
            value={latest.yoy_change_pct !== null ? `${latest.yoy_change_pct.toFixed(2)}%` : 'Insufficient Data'}
            subtext={latest.yoy_status}
            icon={<Info className="h-4 w-4" />}
          />
          <StatCard
            label="Monitored Coverage"
            value={`${latest.routes_covered} Routes`}
            subtext={`${latest.total_observations.toLocaleString('en-IN')} cleaned quotes · ${latest.active_sources_count} sources`}
            icon={<Plane className="h-4 w-4" />}
          />
          <StatCard
            label="Data Quality Score"
            value={`${latest.data_quality_score.toFixed(1)}%`}
            subtext={`Latest batch: ${latest.latest_day_observations} verified quotes`}
            icon={<ShieldCheck className="h-4 w-4" />}
          />
        </div>
      )}

      {/* Filter Bar */}
      <div className="apix-card p-4">
        <div className="flex flex-wrap items-end gap-3">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-500 mr-2">
            <Filter className="h-4 w-4 text-blue-600" />
            <span>Filters</span>
          </div>

          <div className="min-w-[140px] flex-1">
            <label className="mb-1 block text-[11px] font-semibold text-slate-500">From Date</label>
            <input
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="apix-input py-1.5 text-xs"
            />
          </div>
          <div className="min-w-[140px] flex-1">
            <label className="mb-1 block text-[11px] font-semibold text-slate-500">To Date</label>
            <input
              type="date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="apix-input py-1.5 text-xs"
            />
          </div>
          <div className="min-w-[150px] flex-1">
            <label className="mb-1 block text-[11px] font-semibold text-slate-500">Route</label>
            <select
              value={routeFilter}
              onChange={(e) => setRouteFilter(e.target.value)}
              className="apix-input py-1.5 text-xs"
            >
              <option value="">All Monitored Routes</option>
              {routes.map((r) => (
                <option key={r.route_code} value={r.route_code}>
                  {r.route_code} ({r.name})
                </option>
              ))}
            </select>
          </div>
          <div className="min-w-[140px] flex-1">
            <label className="mb-1 block text-[11px] font-semibold text-slate-500">Airline</label>
            <select
              value={airlineFilter}
              onChange={(e) => setAirlineFilter(e.target.value)}
              className="apix-input py-1.5 text-xs"
            >
              <option value="">All Airlines</option>
              <option value="6E">IndiGo (6E)</option>
              <option value="AI">Air India (AI)</option>
              <option value="IX">Air India Express (IX)</option>
              <option value="QP">Akasa Air (QP)</option>
              <option value="SG">SpiceJet (SG)</option>
            </select>
          </div>
          <div className="min-w-[150px] flex-1">
            <label className="mb-1 block text-[11px] font-semibold text-slate-500">Source</label>
            <select
              value={sourceFilter}
              onChange={(e) => setSourceFilter(e.target.value)}
              className="apix-input py-1.5 text-xs"
            >
              <option value="">All Sources</option>
              {sources.map((s) => (
                <option key={s.code} value={s.code}>
                  {s.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-[11px] font-semibold text-slate-500">Tax Basis</label>
            <div className="inline-flex rounded-xl border border-slate-200 p-0.5 dark:border-slate-700">
              <button
                onClick={() => setTaxMode('inclusive')}
                className={`rounded-lg px-2.5 py-1 text-xs font-semibold ${
                  taxMode === 'inclusive' ? 'bg-[#101B35] text-white dark:bg-blue-600' : 'text-slate-500'
                }`}
              >
                Tax-Incl
              </button>
              <button
                onClick={() => setTaxMode('exclusive')}
                className={`rounded-lg px-2.5 py-1 text-xs font-semibold ${
                  taxMode === 'exclusive' ? 'bg-[#101B35] text-white dark:bg-blue-600' : 'text-slate-500'
                }`}
              >
                Tax-Excl
              </button>
            </div>
          </div>
          {(startDate || endDate || routeFilter || airlineFilter || sourceFilter) && (
            <button
              onClick={() => {
                setStartDate('');
                setEndDate('');
                setRouteFilter('');
                setAirlineFilter('');
                setSourceFilter('');
              }}
              className="apix-btn-secondary py-1.5 px-3 text-xs"
            >
              Reset
            </button>
          )}
        </div>
      </div>

      {/* Empty state if filtered analytics returns no data */}
      {analytics && !analytics.has_data ? (
        <EmptyState
          title="No Observations Match Selected Filters"
          description={analytics.message || 'Try broadening your date range, route, or source filters.'}
          action={
            <button
              onClick={() => {
                setStartDate('');
                setEndDate('');
                setRouteFilter('');
                setAirlineFilter('');
                setSourceFilter('');
              }}
              className="apix-btn-primary text-xs"
            >
              Clear All Filters
            </button>
          }
        />
      ) : (
        <>
          {/* Row 1: National Index Trend + Daily Movement */}
          <div className="grid gap-6 lg:grid-cols-12">
            <div className="apix-card p-5 lg:col-span-7">
              <h3 className="text-base font-bold text-[#101B35] dark:text-white">
                National Airfare Index Trend (Arithmetic vs Geometric)
              </h3>
              <p className="mb-4 text-xs text-slate-500">
                Base 100.0 · Compares tax-inclusive, tax-exclusive, and geometric (Jevons) series
              </p>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={history}>
                    <defs>
                      <linearGradient id="dashInc" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#2563EB" stopOpacity={0.28} />
                        <stop offset="95%" stopColor="#2563EB" stopOpacity={0.0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.25} />
                    <XAxis dataKey="index_date" tick={{ fontSize: 11 }} />
                    <YAxis domain={['auto', 'auto']} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Area
                      type="monotone"
                      dataKey="index_arithmetic_inclusive"
                      name="Arithmetic (Tax-Incl)"
                      stroke="#2563EB"
                      strokeWidth={2.5}
                      fill="url(#dashInc)"
                    />
                    <Line
                      type="monotone"
                      dataKey="index_arithmetic_exclusive"
                      name="Arithmetic (Tax-Excl)"
                      stroke="#06B6D4"
                      strokeWidth={2}
                      dot={false}
                    />
                    <Line
                      type="monotone"
                      dataKey="index_geometric_inclusive"
                      name="Geometric (Jevons)"
                      stroke="#101B35"
                      strokeDasharray="4 3"
                      strokeWidth={1.8}
                      dot={false}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="apix-card p-5 lg:col-span-5">
              <h3 className="text-base font-bold text-[#101B35] dark:text-white">Daily Price Movement (%)</h3>
              <p className="mb-4 text-xs text-slate-500">Day-over-day percentage shifts in the national index</p>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={history}>
                    <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.25} />
                    <XAxis dataKey="index_date" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="daily_change_pct" name="Daily % Change" radius={[4, 4, 0, 0]}>
                      {history.map((entry, idx) => (
                        <Cell
                          key={idx}
                          fill={(entry.daily_change_pct ?? 0) >= 0 ? '#DC2626' : '#16A34A'}
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Row 2: Monthly Comparison + Route-wise Comparison */}
          <div className="grid gap-6 lg:grid-cols-12">
            <div className="apix-card p-5 lg:col-span-5">
              <h3 className="text-base font-bold text-[#101B35] dark:text-white">Monthly Index Comparison</h3>
              <p className="mb-4 text-xs text-slate-500">Monthly averaged national index levels</p>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={monthly}>
                    <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.25} />
                    <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                    <YAxis domain={['auto', 'auto']} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Bar dataKey="avg_index_inclusive" name="Tax-Inclusive" fill="#2563EB" radius={[6, 6, 0, 0]} />
                    <Bar dataKey="avg_index_exclusive" name="Tax-Exclusive" fill="#06B6D4" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="apix-card p-5 lg:col-span-7">
              <h3 className="text-base font-bold text-[#101B35] dark:text-white">
                Route-Wise Fare Comparison (Base vs Taxes)
              </h3>
              <p className="mb-4 text-xs text-slate-500">Average INR payable breakdown across monitored corridors</p>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={analytics?.route_comparison || []}>
                    <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.25} />
                    <XAxis dataKey="route_code" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Bar dataKey="avg_base_fare" name="Base Fare (₹)" stackId="a" fill="#101B35" />
                    <Bar dataKey="avg_taxes" name="Taxes & UDF (₹)" stackId="a" fill="#06B6D4" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Row 3: Airline Comparison + Booking Window Trends + Regional */}
          <div className="grid gap-6 lg:grid-cols-3">
            <div className="apix-card p-5">
              <h3 className="text-base font-bold text-[#101B35] dark:text-white">Airline-Wise Fare Comparison</h3>
              <p className="mb-4 text-xs text-slate-500">Mean base fare vs total fare by carrier</p>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={analytics?.airline_comparison || []}>
                    <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.25} />
                    <XAxis dataKey="airline_code" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: 11 }} />
                    <Bar dataKey="avg_base_fare" name="Base (₹)" fill="#2563EB" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="avg_total_fare" name="Total (₹)" fill="#06B6D4" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="apix-card p-5">
              <h3 className="text-base font-bold text-[#101B35] dark:text-white">Booking-Window Price Curve</h3>
              <p className="mb-4 text-xs text-slate-500">Advance purchase horizon vs mean payable fare</p>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={analytics?.booking_window_curve || []}>
                    <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.25} />
                    <XAxis dataKey="booking_window" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Line
                      type="monotone"
                      dataKey="avg_total_fare"
                      name="Avg Total Fare (₹)"
                      stroke="#2563EB"
                      strokeWidth={3}
                    />
                    <Line
                      type="monotone"
                      dataKey="avg_base_fare"
                      name="Avg Base Fare (₹)"
                      stroke="#06B6D4"
                      strokeWidth={2}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="apix-card p-5">
              <h3 className="text-base font-bold text-[#101B35] dark:text-white">Regional Corridor Comparison</h3>
              <p className="mb-4 text-xs text-slate-500">Average payable airfare by regional pairing</p>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={analytics?.regional_comparison || []} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.25} />
                    <XAxis type="number" tick={{ fontSize: 10 }} />
                    <YAxis type="category" dataKey="region_pair" width={95} tick={{ fontSize: 10 }} />
                    <Tooltip />
                    <Bar dataKey="avg_total_fare" name="Avg Total Fare (₹)" fill="#2563EB" radius={[0, 6, 6, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Row 4: Domestic Airfare Heatmap + Data Collection Quality Chart */}
          <div className="grid gap-6 lg:grid-cols-12">
            <div className="apix-card p-5 lg:col-span-7">
              <h3 className="text-base font-bold text-[#101B35] dark:text-white">
                Domestic Airfare Heatmap (Route × Booking Window)
              </h3>
              <p className="mb-4 text-xs text-slate-500">
                Color-coded average total fare (INR) across advance purchase windows
              </p>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                      <th className="py-2 pr-3 font-semibold">Route</th>
                      {BOOKING_WINDOWS.map((w) => (
                        <th key={w} className="px-2 py-2 text-right font-semibold">
                          {w}d
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800/60">
                    {heatmapRows.map((row: any) => (
                      <tr key={row.route_code}>
                        <td className="py-2 pr-3 font-bold text-[#101B35] dark:text-white">{row.route_code}</td>
                        {BOOKING_WINDOWS.map((w) => {
                          const val = row[w] as number | null;
                          const intensity = val ? Math.min(1, Math.max(0.12, (val - 4000) / 8000)) : 0;
                          return (
                            <td key={w} className="p-1 text-right">
                              <span
                                className="tabular-nums inline-block w-full rounded-lg px-2 py-1 font-semibold"
                                style={{
                                  backgroundColor: val
                                    ? `rgba(37, 99, 235, ${intensity.toFixed(2)})`
                                    : 'transparent',
                                  color: intensity > 0.55 ? '#FFFFFF' : undefined,
                                }}
                              >
                                {val ? `₹${Math.round(val).toLocaleString('en-IN')}` : '—'}
                              </span>
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="apix-card p-5 lg:col-span-5">
              <h3 className="text-base font-bold text-[#101B35] dark:text-white">
                Data Collection Quality &amp; Retention
              </h3>
              <p className="mb-4 text-xs text-slate-500">
                Retention rate: {quality?.retention_rate_pct ?? 0}% ({quality?.total_cleaned_quotes ?? 0} cleaned /{' '}
                {quality?.total_excluded_quotes ?? 0} excluded for audit)
              </p>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={quality?.daily_quality_series || []}>
                    <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.25} />
                    <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                    <YAxis domain={[80, 100]} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Line
                      type="monotone"
                      dataKey="quality_score"
                      name="Quality Score (%)"
                      stroke="#16A34A"
                      strokeWidth={2.5}
                      dot={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
};

