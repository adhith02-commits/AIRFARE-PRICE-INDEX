import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Activity,
  ArrowRight,
  BarChart2,
  BookOpen,
  CheckCircle2,
  Database,
  Globe2,
  Layers,
  Plane,
  ShieldCheck,
  TrendingUp,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { apiFetch } from '@/services/api';
import type { LatestIndexData } from '@/types';
import { LoadingSkeleton, StatusBadge } from '@/components/ui/StateViews';

interface DailyPoint {
  date: string;
  index_inclusive: number;
  index_exclusive: number;
}

export const LandingPage: React.FC = () => {
  const [latest, setLatest] = useState<LatestIndexData | null>(null);
  const [daily, setDaily] = useState<DailyPoint[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    Promise.all([
      apiFetch<LatestIndexData>('/index/latest'),
      apiFetch<{ items: DailyPoint[] }>('/index/daily?days=30'),
    ])
      .then(([lat, d]) => {
        if (!active) return;
        setLatest(lat);
        setDaily(d.items || []);
      })
      .catch(() => {})
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="space-y-16 pb-10">
      {/* HERO SECTION */}
      <section className="relative overflow-hidden rounded-3xl border border-slate-200/80 bg-gradient-to-br from-[#101B35] via-[#132347] to-[#0C1730] p-6 text-white shadow-elevated sm:p-10 lg:p-12">
        {/* Abstract aviation/data SVG background */}
        <svg
          className="pointer-events-none absolute -right-24 -top-24 h-[480px] w-[480px] opacity-20"
          viewBox="0 0 400 400"
          fill="none"
          aria-hidden="true"
        >
          <circle cx="200" cy="200" r="170" stroke="#06B6D4" strokeWidth="1" strokeDasharray="6 6" />
          <circle cx="200" cy="200" r="120" stroke="#2563EB" strokeWidth="1" />
          <path d="M40 280 Q 190 90 360 150" stroke="#06B6D4" strokeWidth="2" />
          <path d="M70 330 Q 210 180 370 240" stroke="#3B82F6" strokeWidth="1.5" strokeDasharray="4 4" />
        </svg>

        <div className="relative z-10 grid items-center gap-10 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <motion.div
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.45 }}
            >
              <div className="inline-flex items-center gap-2 rounded-full border border-cyan-400/30 bg-cyan-500/10 px-3.5 py-1 text-xs font-semibold text-cyan-300">
                <Plane className="h-3.5 w-3.5" />
                <span>MoSPI CPI Augmentation Prototype · SIH26056 · Binary Beasts</span>
              </div>

              <h1 className="mt-5 text-3xl font-extrabold tracking-tight text-white sm:text-5xl lg:text-[3.25rem] lg:leading-[1.1]">
                India&apos;s Airfare Price Index
              </h1>
              <p className="mt-2 text-lg font-semibold text-cyan-300 sm:text-xl">
                &ldquo;What Indian Travellers Actually Pay.&rdquo;
              </p>
              <p className="mt-4 max-w-2xl text-sm leading-relaxed text-slate-300 sm:text-base">
                APIx collects, validates, and decomposes domestic economy airfare quotes across airline portals and
                permitted aggregators into a transparent, route-weighted price index designed to supplement India&apos;s
                Consumer Price Index (CPI) with high-frequency aviation intelligence.
              </p>

              <div className="mt-7 flex flex-wrap items-center gap-3">
                <Link to="/dashboard" className="apix-btn-primary px-5 py-3 text-sm shadow-lg shadow-blue-600/25">
                  <span>Explore Index</span>
                  <ArrowRight className="h-4 w-4" />
                </Link>
                <Link
                  to="/methodology"
                  className="inline-flex items-center gap-2 rounded-xl border border-white/20 bg-white/10 px-5 py-3 text-sm font-semibold text-white backdrop-blur-sm transition hover:bg-white/20"
                >
                  <BookOpen className="h-4 w-4" />
                  <span>View Methodology</span>
                </Link>
                <Link
                  to="/routes"
                  className="inline-flex items-center gap-2 rounded-xl px-4 py-3 text-sm font-semibold text-cyan-300 hover:text-cyan-200"
                >
                  <span>Route Explorer</span>
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </div>
            </motion.div>
          </div>

          {/* Live Index Preview Card */}
          <motion.div
            initial={{ opacity: 0, scale: 0.97 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.5, delay: 0.1 }}
            className="lg:col-span-5"
          >
            <div className="rounded-2xl border border-white/15 bg-white/[0.06] p-5 backdrop-blur-md">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                  Live National Index Preview
                </span>
                <StatusBadge
                  label={latest?.synthetic_demo_mode ? 'Synthetic Demo Mode' : 'Live Feed'}
                  tone={latest?.synthetic_demo_mode ? 'warning' : 'success'}
                />
              </div>

              {loading ? (
                <div className="mt-4">
                  <LoadingSkeleton rows={2} />
                </div>
              ) : latest ? (
                <>
                  <div className="mt-4 flex items-baseline justify-between gap-4">
                    <div>
                      <div className="tabular-nums text-4xl font-extrabold tracking-tight text-white">
                        {latest.primary_index.toFixed(2)}
                      </div>
                      <p className="mt-1 text-xs text-slate-300">
                        Base {latest.base_index_value.toFixed(0)} ({latest.base_period_code}) · As of{' '}
                        {latest.index_date}
                      </p>
                    </div>
                    <div className="text-right">
                      <span
                        className={`tabular-nums inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-bold ${
                          (latest.daily_change_pct ?? 0) >= 0
                            ? 'bg-red-500/20 text-red-200'
                            : 'bg-emerald-500/20 text-emerald-200'
                        }`}
                      >
                        <TrendingUp className="h-3.5 w-3.5" />
                        {latest.daily_change_pct !== null
                          ? `${latest.daily_change_pct >= 0 ? '+' : ''}${latest.daily_change_pct.toFixed(2)}% (1D)`
                          : 'N/A'}
                      </span>
                      <p className="mt-1 text-[11px] text-slate-400">
                        Tax-Excl: {latest.index_arithmetic_exclusive.toFixed(2)}
                      </p>
                    </div>
                  </div>

                  <div className="mt-4 h-36 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={daily}>
                        <defs>
                          <linearGradient id="heroGrad" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="5%" stopColor="#06B6D4" stopOpacity={0.45} />
                            <stop offset="95%" stopColor="#06B6D4" stopOpacity={0.0} />
                          </linearGradient>
                        </defs>
                        <XAxis dataKey="date" hide />
                        <YAxis domain={['auto', 'auto']} hide />
                        <Tooltip
                          contentStyle={{
                            backgroundColor: '#0F1B33',
                            border: '1px solid rgba(255,255,255,0.15)',
                            borderRadius: '10px',
                            fontSize: '12px',
                            color: '#fff',
                          }}
                        />
                        <Area
                          type="monotone"
                          dataKey="index_inclusive"
                          name="Tax-Inclusive Index"
                          stroke="#06B6D4"
                          strokeWidth={2.5}
                          fill="url(#heroGrad)"
                        />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>

                  <div className="mt-3 grid grid-cols-3 gap-2 border-t border-white/10 pt-3 text-center text-xs">
                    <div>
                      <p className="text-slate-400">Monitored Routes</p>
                      <p className="tabular-nums font-bold text-white">{latest.routes_covered}</p>
                    </div>
                    <div>
                      <p className="text-slate-400">Cleaned Quotes</p>
                      <p className="tabular-nums font-bold text-white">
                        {latest.total_observations.toLocaleString('en-IN')}
                      </p>
                    </div>
                    <div>
                      <p className="text-slate-400">Data Quality</p>
                      <p className="tabular-nums font-bold text-emerald-300">
                        {latest.data_quality_score.toFixed(1)}%
                      </p>
                    </div>
                  </div>
                </>
              ) : (
                <p className="mt-4 text-xs text-slate-300">Backend telemetry initializing...</p>
              )}
            </div>
          </motion.div>
        </div>
      </section>

      {/* KEY PLATFORM STATS */}
      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="apix-card p-5">
          <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-500">
            <span>Trunk Route Coverage</span>
            <Globe2 className="h-4 w-4 text-blue-600" />
          </div>
          <p className="tabular-nums mt-2 text-2xl font-bold text-[#101B35] dark:text-white">
            {latest ? `${latest.routes_covered} City-Pairs` : '—'}
          </p>
          <p className="mt-1 text-xs text-slate-500">DGCA passenger-traffic weighted corridors</p>
        </div>

        <div className="apix-card p-5">
          <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-500">
            <span>Booking Horizon Basket</span>
            <Layers className="h-4 w-4 text-cyan-600" />
          </div>
          <p className="tabular-nums mt-2 text-2xl font-bold text-[#101B35] dark:text-white">5 Windows</p>
          <p className="mt-1 text-xs text-slate-500">1–3, 4–7, 8–14, 15–30, and 31–60 days prior</p>
        </div>

        <div className="apix-card p-5">
          <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-500">
            <span>Validated Observations</span>
            <Database className="h-4 w-4 text-emerald-600" />
          </div>
          <p className="tabular-nums mt-2 text-2xl font-bold text-[#101B35] dark:text-white">
            {latest ? latest.total_observations.toLocaleString('en-IN') : '—'}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            {latest?.synthetic_demo_mode ? 'Synthetic demonstration dataset' : 'Live collected quotes'}
          </p>
        </div>

        <div className="apix-card p-5">
          <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-500">
            <span>Configured Adapters</span>
            <ShieldCheck className="h-4 w-4 text-blue-600" />
          </div>
          <p className="tabular-nums mt-2 text-2xl font-bold text-[#101B35] dark:text-white">
            {latest ? `${latest.active_sources_count} Sources` : '—'}
          </p>
          <p className="mt-1 text-xs text-slate-500">Robots.txt compliant · Zero CAPTCHA bypass</p>
        </div>
      </section>

      {/* HOW APIX WORKS */}
      <section className="space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <span className="text-xs font-bold uppercase tracking-widest text-blue-600 dark:text-cyan-400">
              End-to-End Architecture
            </span>
            <h2 className="mt-1 text-2xl font-bold tracking-tight text-[#101B35] dark:text-white">
              How APIx Transforms Raw Fares into CPI-Grade Intelligence
            </h2>
          </div>
          <Link to="/methodology" className="text-sm font-semibold text-blue-600 hover:underline dark:text-cyan-400">
            Read full statistical specification →
          </Link>
        </div>

        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          {[
            {
              step: '01',
              title: 'Compliant Collection',
              desc: 'Modular adapters query permitted airline & OTA feeds across 5 booking lead-time windows while honoring robots.txt and rate limits.',
            },
            {
              step: '02',
              title: 'Decomposition & Audit',
              desc: 'Pandas/NumPy separates base fare, GST, UDF/PSF, and carrier charges. Suspicious outliers are logged in excluded_quotes, never silently erased.',
            },
            {
              step: '03',
              title: 'Standardized Index Math',
              desc: 'Computes Route Index = (P_t / P_0) × 100 and aggregates via normalized passenger weights (Σ w_i = 1) in arithmetic & geometric forms.',
            },
            {
              step: '04',
              title: 'Policy & Public API',
              desc: 'Exposes real-time charts, route maps, CSV/Excel/PDF reports, and versioned FastAPI REST endpoints for researchers and policymakers.',
            },
          ].map((item) => (
            <div key={item.step} className="apix-card p-6">
              <span className="font-mono text-xs font-bold text-blue-600 dark:text-cyan-400">
                STAGE {item.step}
              </span>
              <h3 className="mt-2 text-base font-bold text-[#101B35] dark:text-white">{item.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-300">{item.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* CPI INTEGRATION & STAKEHOLDER BENEFITS */}
      <section className="grid gap-6 lg:grid-cols-2">
        <div className="apix-card p-6 sm:p-8">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-blue-600 dark:text-cyan-400">
            <BarChart2 className="h-4 w-4" />
            <span>MoSPI CPI Augmentation</span>
          </div>
          <h3 className="mt-2 text-xl font-bold text-[#101B35] dark:text-white">
            Bridging Aviation&apos;s High-Frequency Measurement Gap
          </h3>
          <p className="mt-3 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
            Traditional monthly price surveys struggle to capture dynamic airline revenue management, last-minute
            lead-time surges, and OTA convenience fee dispersion. APIx models a fixed booking-window basket so
            day-to-day comparisons measure true fare inflation rather than sampling drift.
          </p>
          <ul className="mt-4 space-y-2 text-sm text-slate-700 dark:text-slate-300">
            <li className="flex items-start gap-2">
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
              <span>Separate tax-inclusive &amp; tax-exclusive indices to isolate GST/UDF policy effects.</span>
            </li>
            <li className="flex items-start gap-2">
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
              <span>Experimental prototype clearly distinguished from official MoSPI CPI releases.</span>
            </li>
          </ul>
        </div>

        <div className="apix-card p-6 sm:p-8">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-cyan-600">
            <Activity className="h-4 w-4" />
            <span>Benefits Across Stakeholders</span>
          </div>
          <h3 className="mt-2 text-xl font-bold text-[#101B35] dark:text-white">
            Built for Economists, Regulators &amp; Travellers
          </h3>
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <div className="rounded-xl bg-slate-50 p-4 dark:bg-slate-900/70">
              <h4 className="text-sm font-bold text-[#101B35] dark:text-white">Policymakers (MoSPI / MoCA)</h4>
              <p className="mt-1 text-xs leading-relaxed text-slate-600 dark:text-slate-400">
                Track corridor-specific fare spikes, monitor route dispersion, and evaluate aviation inflation nowcasts.
              </p>
            </div>
            <div className="rounded-xl bg-slate-50 p-4 dark:bg-slate-900/70">
              <h4 className="text-sm font-bold text-[#101B35] dark:text-white">Indian Travellers</h4>
              <p className="mt-1 text-xs leading-relaxed text-slate-600 dark:text-slate-400">
                Compare carrier fare positioning, see lead-time booking curves, and separate base fares from airport taxes.
              </p>
            </div>
          </div>
          <div className="mt-5 flex flex-wrap gap-3">
            <Link to="/analytics" className="apix-btn-secondary text-xs">
              Inspect Analytics Suite
            </Link>
            <Link to="/sources" className="apix-btn-secondary text-xs">
              View Source Compliance
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
};

