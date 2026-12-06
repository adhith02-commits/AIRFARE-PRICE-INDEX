import React, { useEffect, useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { AlertTriangle, Compass, Plane, Search } from 'lucide-react';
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
import type { AirportItem, RouteItem } from '@/types';
import { IndiaRouteMap } from '@/components/charts/IndiaRouteMap';
import { ErrorState, LoadingSkeleton, StatCard, StatusBadge } from '@/components/ui/StateViews';

export const RouteExplorerPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const [routes, setRoutes] = useState<RouteItem[]>([]);
  const [airports, setAirports] = useState<AirportItem[]>([]);
  const [selectedCode, setSelectedCode] = useState<string>('DEL-BOM');
  const [routeDetail, setRouteDetail] = useState<any>(null);
  const [routeHistory, setRouteHistory] = useState<any[]>([]);

  const [searchText, setSearchText] = useState(searchParams.get('search') || '');
  const [originFilter, setOriginFilter] = useState('');
  const [destFilter, setDestFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      apiFetch<{ items: RouteItem[] }>('/routes'),
      apiFetch<{ items: AirportItem[] }>('/airports'),
    ])
      .then(([r, a]) => {
        setRoutes(r.items || []);
        setAirports(a.items || []);
        if (r.items?.length) {
          setSelectedCode((prev) =>
            r.items.some((x) => x.route_code === prev) ? prev : r.items[0].route_code,
          );
        }
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!selectedCode) return;
    Promise.all([
      apiFetch<any>(`/routes/${selectedCode}`),
      apiFetch<{ items: any[] }>(`/routes/${selectedCode}/history`),
    ])
      .then(([det, hist]) => {
        setRouteDetail(det);
        setRouteHistory(hist.items || []);
      })
      .catch(() => {});
  }, [selectedCode]);

  const filteredRoutes = useMemo(() => {
    return routes.filter((r) => {
      if (originFilter && r.origin.iata_code !== originFilter) return false;
      if (destFilter && r.destination.iata_code !== destFilter) return false;
      if (searchText.trim()) {
        const q = searchText.trim().toLowerCase();
        const hay = `${r.route_code} ${r.name} ${r.origin.city} ${r.destination.city}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [routes, originFilter, destFilter, searchText]);

  const unsupportedPairNotice =
    originFilter &&
    destFilter &&
    originFilter !== destFilter &&
    !routes.some((r) => r.origin.iata_code === originFilter && r.destination.iata_code === destFilter);

  if (loading) return <LoadingSkeleton rows={6} />;
  if (error) return <ErrorState message={error} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold tracking-tight text-[#101B35] dark:text-white">
          Route Explorer &amp; Corridor Intelligence
        </h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Inspect the {routes.length} configured domestic city-pair corridors, fare dispersion, and carrier spreads.
        </p>
      </div>

      {/* Search & Origin/Destination Selectors */}
      <div className="apix-card p-4">
        <div className="grid gap-3 md:grid-cols-4">
          <div className="relative md:col-span-2">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={searchText}
              onChange={(e) => setSearchText(e.target.value)}
              placeholder="Search supported route code or city (e.g., DEL-BOM, Kochi)..."
              className="apix-input pl-9 text-xs"
            />
          </div>
          <select
            value={originFilter}
            onChange={(e) => setOriginFilter(e.target.value)}
            className="apix-input text-xs"
            aria-label="Origin Airport"
          >
            <option value="">All Origins</option>
            {airports.map((a) => (
              <option key={a.iata_code} value={a.iata_code}>
                {a.iata_code} — {a.city}
              </option>
            ))}
          </select>
          <select
            value={destFilter}
            onChange={(e) => setDestFilter(e.target.value)}
            className="apix-input text-xs"
            aria-label="Destination Airport"
          >
            <option value="">All Destinations</option>
            {airports.map((a) => (
              <option key={a.iata_code} value={a.iata_code}>
                {a.iata_code} — {a.city}
              </option>
            ))}
          </select>
        </div>

        {unsupportedPairNotice && (
          <div className="mt-3 flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-900 dark:border-amber-900/50 dark:bg-amber-950/30 dark:text-amber-200">
            <AlertTriangle className="h-4 w-4 shrink-0 text-amber-600" />
            <span>
              Corridor <strong>{originFilter}–{destFilter}</strong> is not currently monitored in the active basket.
              APIx never fabricates data for unmonitored pairs; administrators can add new routes in the Admin Console.
            </span>
          </div>
        )}
      </div>

      {/* Map + Route Selector List */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="lg:col-span-5">
          <IndiaRouteMap
            routes={routes}
            selectedRouteCode={selectedCode}
            onSelectRoute={(code) => setSelectedCode(code)}
          />
        </div>

        <div className="apix-card flex flex-col p-5 lg:col-span-7">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-base font-bold text-[#101B35] dark:text-white">
              Monitored City-Pairs ({filteredRoutes.length})
            </h3>
            <span className="text-xs text-slate-500">Click row to inspect corridor</span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                  <th className="py-2 pr-2 font-semibold">Route</th>
                  <th className="px-2 py-2 text-right font-semibold">Weight</th>
                  <th className="px-2 py-2 text-right font-semibold">Index (Incl)</th>
                  <th className="px-2 py-2 text-right font-semibold">Avg Fare</th>
                  <th className="px-2 py-2 text-right font-semibold">Min / Max</th>
                  <th className="pl-2 py-2 text-right font-semibold">Vol (CV)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                {filteredRoutes.map((r) => {
                  const active = r.route_code === selectedCode;
                  return (
                    <tr
                      key={r.route_code}
                      onClick={() => setSelectedCode(r.route_code)}
                      className={`cursor-pointer transition ${
                        active
                          ? 'bg-blue-50/80 dark:bg-blue-950/40'
                          : 'hover:bg-slate-50 dark:hover:bg-slate-800/40'
                      }`}
                    >
                      <td className="py-2.5 pr-2">
                        <div className="font-bold text-[#101B35] dark:text-white">{r.route_code}</div>
                        <div className="text-[11px] text-slate-500">{r.name}</div>
                      </td>
                      <td className="tabular-nums px-2 py-2.5 text-right font-medium">
                        {(r.weight * 100).toFixed(1)}%
                      </td>
                      <td className="tabular-nums px-2 py-2.5 text-right font-bold text-blue-600 dark:text-cyan-400">
                        {r.latest_index_inclusive?.toFixed(2) ?? '—'}
                      </td>
                      <td className="tabular-nums px-2 py-2.5 text-right font-semibold">
                        ₹{r.avg_total_fare?.toLocaleString('en-IN') ?? '—'}
                      </td>
                      <td className="tabular-nums px-2 py-2.5 text-right text-slate-500">
                        ₹{r.min_fare?.toLocaleString('en-IN') ?? '—'} – ₹{r.max_fare?.toLocaleString('en-IN') ?? '—'}
                      </td>
                      <td className="tabular-nums pl-2 py-2.5 text-right">
                        {r.volatility_cv ? `${r.volatility_cv.toFixed(1)}%` : '—'}
                      </td>
                    </tr>
                  );
                })}
                {filteredRoutes.length === 0 && (
                  <tr>
                    <td colSpan={6} className="py-8 text-center text-slate-500">
                      No monitored routes match your search criteria.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Selected Route Deep Dive */}
      {routeDetail && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-600 text-white">
                <Plane className="h-5 w-5" />
              </div>
              <div>
                <h2 className="text-xl font-extrabold text-[#101B35] dark:text-white">
                  {routeDetail.route_code}: {routeDetail.name}
                </h2>
                <p className="text-xs text-slate-500">
                  {routeDetail.distance_km} km · {routeDetail.region_pair} · Weight:{' '}
                  {(routeDetail.weight * 100).toFixed(1)}% · {routeDetail.summary.data_availability}
                </p>
              </div>
            </div>
            <StatusBadge
              label={`${routeDetail.summary.observation_count} Cleaned Quotes`}
              tone="info"
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            <StatCard
              label="Route Index (Incl / Excl)"
              value={`${routeDetail.latest_index_inclusive?.toFixed(2) ?? '—'} / ${routeDetail.latest_index_exclusive?.toFixed(2) ?? '—'}`}
              subtext="Base = 100.0"
            />
            <StatCard
              label="Average Total Fare"
              value={`₹${routeDetail.summary.avg_total_fare?.toLocaleString('en-IN') ?? '—'}`}
              subtext={`Min ₹${routeDetail.summary.min_fare?.toLocaleString('en-IN')} · Max ₹${routeDetail.summary.max_fare?.toLocaleString('en-IN')}`}
            />
            <StatCard
              label="Base Fare"
              value={`₹${routeDetail.summary.avg_base_fare?.toLocaleString('en-IN') ?? '—'}`}
              subtext="Carrier base tariff component"
            />
            <StatCard
              label="Taxes & Mandatory Fees"
              value={`₹${routeDetail.summary.avg_taxes?.toLocaleString('en-IN') ?? '—'}`}
              subtext="GST + UDF / PSF / ASF"
            />
            <StatCard
              label="Fare Volatility (CV)"
              value={routeDetail.summary.volatility_cv ? `${routeDetail.summary.volatility_cv}%` : '—'}
              subtext="Coefficient of variation"
              icon={<Compass className="h-4 w-4" />}
            />
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <div className="apix-card p-5">
              <h3 className="mb-3 text-base font-bold text-[#101B35] dark:text-white">
                Historical Route Index Trend
              </h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={routeHistory}>
                    <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.25} />
                    <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                    <YAxis domain={['auto', 'auto']} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Line type="monotone" dataKey="index_tax_inclusive" name="Tax-Inclusive" stroke="#2563EB" strokeWidth={2.5} dot={false} />
                    <Line type="monotone" dataKey="index_tax_exclusive" name="Tax-Exclusive" stroke="#06B6D4" strokeWidth={2} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="apix-card p-5">
              <h3 className="mb-3 text-base font-bold text-[#101B35] dark:text-white">
                Booking-Window Price Curve ({routeDetail.route_code})
              </h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={routeDetail.booking_window_analysis || []}>
                    <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.25} />
                    <XAxis dataKey="booking_window" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Bar dataKey="avg_base_fare" name="Base Fare (₹)" stackId="a" fill="#101B35" />
                    <Bar dataKey="avg_taxes" name="Taxes (₹)" stackId="a" fill="#06B6D4" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <div className="apix-card p-5">
              <h3 className="mb-3 text-base font-bold text-[#101B35] dark:text-white">
                Carrier Comparison on {routeDetail.route_code}
              </h3>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                      <th className="py-2 font-semibold">Airline</th>
                      <th className="py-2 text-right font-semibold">Avg Total</th>
                      <th className="py-2 text-right font-semibold">Avg Base</th>
                      <th className="py-2 text-right font-semibold">Avg Taxes</th>
                      <th className="py-2 text-right font-semibold">Obs</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                    {(routeDetail.airline_comparison || []).map((al: any) => (
                      <tr key={al.airline_code}>
                        <td className="py-2 font-semibold text-[#101B35] dark:text-white">
                          {al.airline_name} ({al.airline_code})
                        </td>
                        <td className="tabular-nums py-2 text-right font-bold">
                          ₹{al.avg_total_fare.toLocaleString('en-IN')}
                        </td>
                        <td className="tabular-nums py-2 text-right">
                          ₹{al.avg_base_fare.toLocaleString('en-IN')}
                        </td>
                        <td className="tabular-nums py-2 text-right">
                          ₹{al.avg_taxes.toLocaleString('en-IN')}
                        </td>
                        <td className="tabular-nums py-2 text-right text-slate-500">{al.observations}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="apix-card p-5">
              <h3 className="mb-3 text-base font-bold text-[#101B35] dark:text-white">
                Source-Wise Attribution
              </h3>
              <div className="space-y-3">
                {(routeDetail.source_comparison || []).map((src: any) => (
                  <div
                    key={src.source_code}
                    className="flex items-center justify-between rounded-xl border border-slate-200/70 p-3 dark:border-slate-800"
                  >
                    <div>
                      <p className="text-sm font-bold text-[#101B35] dark:text-white">{src.source_name}</p>
                      <p className="text-xs text-slate-500">
                        {src.observations} validated quotes · {src.is_synthetic ? 'Synthetic Demo Dataset' : 'Permitted Live Source'}
                      </p>
                    </div>
                    <span className="tabular-nums text-sm font-bold text-blue-600 dark:text-cyan-400">
                      ₹{src.avg_total_fare.toLocaleString('en-IN')}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

