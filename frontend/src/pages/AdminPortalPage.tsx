import React, { useEffect, useState } from 'react';
import { Navigate } from 'react-router-dom';
import {
  Activity,
  Check,
  Database,
  Download,
  Play,
  Plus,
  RefreshCw,
  Settings,
  ShieldCheck,
  Trash2,
  Users,
  X,
} from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { useToast } from '@/contexts/ToastContext';
import { apiFetch, getExportUrl } from '@/services/api';
import type { AirportItem, RouteItem, SourceItem } from '@/types';
import { ConfirmDialog, LoadingSkeleton, StatCard, StatusBadge } from '@/components/ui/StateViews';

type AdminTab = 'overview' | 'routes' | 'sources' | 'data' | 'index' | 'users' | 'system';

export const AdminPortalPage: React.FC = () => {
  const { user, loading: authLoading } = useAuth();
  const { pushToast } = useToast();

  const [tab, setTab] = useState<AdminTab>('overview');
  const [overview, setOverview] = useState<any>(null);
  const [routes, setRoutes] = useState<RouteItem[]>([]);
  const [airports, setAirports] = useState<AirportItem[]>([]);
  const [weightEdits, setWeightEdits] = useState<Record<number, number>>({});
  const [sources, setSources] = useState<SourceItem[]>([]);
  const [jobs, setJobs] = useState<any[]>([]);
  const [rawQuotes, setRawQuotes] = useState<any[]>([]);
  const [excludedQuotes, setExcludedQuotes] = useState<any[]>([]);
  const [calcLogs, setCalcLogs] = useState<any[]>([]);
  const [methodology, setMethodology] = useState<any>(null);
  const [usersList, setUsersList] = useState<any[]>([]);
  const [sessionsList, setSessionsList] = useState<any[]>([]);
  const [auditLogs, setAuditLogs] = useState<any[]>([]);
  const [sysSettings, setSysSettings] = useState<any[]>([]);
  const [busy, setBusy] = useState(false);

  // New Route Modal / Form
  const [newOrigin, setNewOrigin] = useState('AMD');
  const [newDest, setNewDest] = useState('PNQ');
  const [newDistance, setNewDistance] = useState(520);
  const [newPax, setNewPax] = useState(1200000);
  const [newWeight, setNewWeight] = useState(0.0);

  // New User Form
  const [newUserEmail, setNewUserEmail] = useState('');
  const [newUserName, setNewUserName] = useState('');
  const [newUserPass, setNewUserPass] = useState('');
  const [newUserRole, setNewUserRole] = useState('analyst');

  // Confirm Dialog
  const [confirmDeactivate, setConfirmDeactivate] = useState<RouteItem | null>(null);

  const isAdmin = user?.role === 'admin';

  const loadAll = async () => {
    try {
      const [ov, rts, aps, srcs, jbs, rawq, exq, clgs, meth, algs] = await Promise.all([
        apiFetch<any>('/admin/overview', {}, true),
        apiFetch<{ items: RouteItem[] }>('/routes?active_only=false'),
        apiFetch<{ items: AirportItem[] }>('/airports'),
        apiFetch<{ items: SourceItem[] }>('/sources'),
        apiFetch<{ items: any[] }>('/admin/jobs', {}, true),
        apiFetch<{ items: any[] }>('/admin/quotes/raw?page_size=20', {}, true),
        apiFetch<{ items: any[] }>('/admin/quotes/excluded?page_size=25', {}, true),
        apiFetch<{ items: any[] }>('/admin/calculation-logs', {}, true),
        apiFetch<any>('/methodology'),
        apiFetch<{ items: any[] }>('/admin/audit-logs', {}, true),
      ]);
      setOverview(ov);
      setRoutes(rts.items || []);
      setAirports(aps.items || []);
      const wMap: Record<number, number> = {};
      for (const r of rts.items || []) {
        if (r.is_active) wMap[r.id] = r.weight;
      }
      setWeightEdits(wMap);
      setSources(srcs.items || []);
      setJobs(jbs.items || []);
      setRawQuotes(rawq.items || []);
      setExcludedQuotes(exq.items || []);
      setCalcLogs(clgs.items || []);
      setMethodology(meth);
      setAuditLogs(algs.items || []);

      if (isAdmin) {
        const [us, ss, sets] = await Promise.all([
          apiFetch<{ items: any[] }>('/admin/users', {}, true),
          apiFetch<{ items: any[] }>('/admin/sessions', {}, true),
          apiFetch<{ items: any[] }>('/admin/settings', {}, true),
        ]);
        setUsersList(us.items || []);
        setSessionsList(ss.items || []);
        setSysSettings(sets.items || []);
      }
    } catch (err: any) {
      pushToast('Failed to load admin data', 'error', err.message);
    }
  };

  useEffect(() => {
    if (user && (user.role === 'admin' || user.role === 'analyst')) {
      loadAll();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user]);

  if (authLoading) return <LoadingSkeleton rows={5} />;
  if (!user) return <Navigate to="/login" replace />;
  if (user.role !== 'admin' && user.role !== 'analyst') {
    return <Navigate to="/" replace />;
  }

  const editedWeightSum = Object.values(weightEdits).reduce((acc, v) => acc + (Number(v) || 0), 0);

  const handleSaveWeights = async () => {
    setBusy(true);
    try {
      const payload = {
        weights: Object.entries(weightEdits).map(([route_id, weight]) => ({
          route_id: Number(route_id),
          weight: Number(weight),
        })),
      };
      await apiFetch('/admin/weights', { method: 'PUT', body: JSON.stringify(payload) }, true);
      pushToast('Route weights updated', 'success', 'Weight sum verified at 1.0000.');
      await loadAll();
    } catch (err: any) {
      pushToast('Weight update rejected', 'error', err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleCreateRoute = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      await apiFetch(
        '/admin/routes',
        {
          method: 'POST',
          body: JSON.stringify({
            origin_iata: newOrigin,
            destination_iata: newDest,
            distance_km: Number(newDistance),
            annual_passengers_est: Number(newPax),
            weight: Number(newWeight),
          }),
        },
        true,
      );
      pushToast('Route added', 'success', `${newOrigin}-${newDest} configured.`);
      await loadAll();
    } catch (err: any) {
      pushToast('Create route failed', 'error', err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleDeactivateRoute = async (r: RouteItem) => {
    setConfirmDeactivate(null);
    try {
      await apiFetch(`/admin/routes/${r.id}`, { method: 'DELETE' }, true);
      pushToast('Route deactivated', 'info', `${r.route_code} deactivated.`);
      await loadAll();
    } catch (err: any) {
      pushToast('Action failed', 'error', err.message);
    }
  };

  const handleTriggerCollection = async () => {
    setBusy(true);
    try {
      const res = await apiFetch<any>('/admin/collection/trigger', { method: 'POST' }, true);
      pushToast(
        'Collection & Index Updated',
        'success',
        `Cleaned ${res.cleaning.cleaned} quotes · Dates computed: ${res.index_update.dates_computed}`,
      );
      await loadAll();
    } catch (err: any) {
      pushToast('Collection trigger failed', 'error', err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleToggleSource = async (src: SourceItem) => {
    try {
      await apiFetch(
        `/admin/sources/${src.id}/toggle`,
        { method: 'POST', body: JSON.stringify({ is_enabled: !src.is_enabled }) },
        true,
      );
      pushToast('Source updated', 'success', `${src.code} is now ${!src.is_enabled ? 'enabled' : 'disabled'}.`);
      await loadAll();
    } catch (err: any) {
      pushToast('Toggle failed', 'error', err.message);
    }
  };

  const handleReviewExcluded = async (id: number, decision: 'approve' | 'reject') => {
    try {
      await apiFetch(
        `/admin/quotes/excluded/${id}/review`,
        { method: 'POST', body: JSON.stringify({ decision, notes: 'Reviewed via Admin Console' }) },
        true,
      );
      pushToast(`Quote ${decision === 'approve' ? 'approved' : 'rejected'}`, 'success');
      await loadAll();
    } catch (err: any) {
      pushToast('Review failed', 'error', err.message);
    }
  };

  const handleReprocess = async () => {
    setBusy(true);
    try {
      const res = await apiFetch<any>('/admin/data/reprocess', { method: 'POST' }, true);
      pushToast('Pipeline reprocessed', 'success', `Cleaned ${res.cleaning.cleaned} records.`);
      await loadAll();
    } catch (err: any) {
      pushToast('Reprocess failed', 'error', err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleSwitchMethodology = async (versionCode: string) => {
    setBusy(true);
    try {
      await apiFetch(`/admin/methodology/${versionCode}/activate`, { method: 'POST' }, true);
      pushToast('Methodology switched', 'success', `Active specification: ${versionCode}`);
      await loadAll();
    } catch (err: any) {
      pushToast('Methodology switch failed', 'error', err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleRecalculate = async () => {
    setBusy(true);
    try {
      const res = await apiFetch<any>('/admin/index/recalculate', { method: 'POST', body: '{}' }, true);
      pushToast('Indices recalculated', 'success', `Computed ${res.dates_computed} dates.`);
      await loadAll();
    } catch (err: any) {
      pushToast('Recalculation failed', 'error', err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch(
        '/admin/users',
        {
          method: 'POST',
          body: JSON.stringify({
            email: newUserEmail,
            full_name: newUserName,
            password: newUserPass,
            role_name: newUserRole,
          }),
        },
        true,
      );
      pushToast('User created', 'success', newUserEmail);
      setNewUserEmail('');
      setNewUserName('');
      setNewUserPass('');
      await loadAll();
    } catch (err: any) {
      pushToast('User creation failed', 'error', err.message);
    }
  };

  const handleRevokeSession = async (sessionId: number) => {
    try {
      await apiFetch(`/admin/sessions/${sessionId}/revoke`, { method: 'POST' }, true);
      pushToast('Session revoked', 'info');
      await loadAll();
    } catch (err: any) {
      pushToast('Revoke failed', 'error', err.message);
    }
  };

  const tabs: { id: AdminTab; label: string; adminOnly?: boolean }[] = [
    { id: 'overview', label: 'Overview' },
    { id: 'routes', label: 'Routes & Weights' },
    { id: 'sources', label: 'Sources & Jobs' },
    { id: 'data', label: 'Data & Outliers' },
    { id: 'index', label: 'Index Engine' },
    { id: 'users', label: 'Users & Sessions', adminOnly: true },
    { id: 'system', label: 'Audit & System' },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-extrabold tracking-tight text-[#101B35] dark:text-white">
              APIx Administrative Operations Console
            </h1>
            <StatusBadge label={`Role: ${user.role.toUpperCase()}`} tone="info" />
          </div>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Signed in as {user.full_name} ({user.email})
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button onClick={handleTriggerCollection} disabled={busy} className="apix-btn-primary text-xs">
            <Play className="h-3.5 w-3.5" /> Run Collection &amp; Refresh Index
          </button>
          <button onClick={loadAll} className="apix-btn-secondary text-xs">
            <RefreshCw className="h-3.5 w-3.5" /> Refresh
          </button>
        </div>
      </div>

      {/* Tab Bar */}
      <div className="flex flex-wrap gap-1.5 border-b border-slate-200 pb-3 dark:border-slate-800">
        {tabs
          .filter((t) => !t.adminOnly || isAdmin)
          .map((t) => (
            <button
              key={t.id}
              onClick={() => setTab(t.id)}
              className={`rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
                tab === t.id
                  ? 'bg-[#101B35] text-white dark:bg-blue-600'
                  : 'text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800'
              }`}
            >
              {t.label}
            </button>
          ))}
      </div>

      {/* OVERVIEW */}
      {tab === 'overview' && overview && (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard
              label="Total Raw Observations"
              value={overview.total_observations.toLocaleString('en-IN')}
              subtext={`${overview.cleaned_observations.toLocaleString('en-IN')} cleaned · ${overview.excluded_observations} excluded`}
              icon={<Database className="h-4 w-4" />}
            />
            <StatCard
              label="Active Sources & Routes"
              value={`${overview.active_sources} / ${overview.active_routes}`}
              subtext={`Collection success rate: ${overview.collection_success_rate}% (${overview.failed_jobs} failed)`}
              icon={<Activity className="h-4 w-4" />}
            />
            <StatCard
              label="Data Quality Score"
              value={`${overview.data_quality_score.toFixed(1)}%`}
              subtext="Cleaned retention ratio"
              icon={<ShieldCheck className="h-4 w-4" />}
            />
            <StatCard
              label="Latest National Index"
              value={overview.latest_index ? overview.latest_index.value_inclusive.toFixed(2) : '—'}
              subtext={
                overview.latest_index
                  ? `Tax-Excl: ${overview.latest_index.value_exclusive.toFixed(2)} (${overview.latest_index.date})`
                  : 'Not computed'
              }
            />
          </div>

          <div className="apix-card p-5">
            <h3 className="mb-3 text-base font-bold text-[#101B35] dark:text-white">System Health Telemetry</h3>
            <div className="grid gap-3 sm:grid-cols-4 text-xs">
              <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-900/70">
                <span className="text-slate-400">API Engine</span>
                <p className="mt-1 font-bold text-emerald-600 uppercase">{overview.system_health.api}</p>
              </div>
              <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-900/70">
                <span className="text-slate-400">Database</span>
                <p className="mt-1 font-bold text-emerald-600 uppercase">{overview.system_health.database}</p>
              </div>
              <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-900/70">
                <span className="text-slate-400">APScheduler</span>
                <p className="mt-1 font-bold text-blue-600 uppercase">{overview.system_health.scheduler}</p>
              </div>
              <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-900/70">
                <span className="text-slate-400">Dataset Mode</span>
                <p className="mt-1 font-bold text-amber-600">
                  {overview.system_health.synthetic_demo_mode ? 'SYNTHETIC DEMO' : 'LIVE MODE'}
                </p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ROUTES & WEIGHTS */}
      {tab === 'routes' && (
        <div className="space-y-6">
          {isAdmin && (
            <form onSubmit={handleCreateRoute} className="apix-card p-5">
              <h3 className="mb-3 flex items-center gap-2 text-base font-bold">
                <Plus className="h-4 w-4 text-blue-600" /> Configure New Monitored Route
              </h3>
              <div className="grid gap-3 sm:grid-cols-5">
                <select value={newOrigin} onChange={(e) => setNewOrigin(e.target.value)} className="apix-input text-xs">
                  {airports.map((a) => (
                    <option key={a.iata_code} value={a.iata_code}>
                      {a.iata_code} ({a.city})
                    </option>
                  ))}
                </select>
                <select value={newDest} onChange={(e) => setNewDest(e.target.value)} className="apix-input text-xs">
                  {airports.map((a) => (
                    <option key={a.iata_code} value={a.iata_code}>
                      {a.iata_code} ({a.city})
                    </option>
                  ))}
                </select>
                <input
                  type="number"
                  value={newDistance}
                  onChange={(e) => setNewDistance(Number(e.target.value))}
                  className="apix-input text-xs"
                  placeholder="Distance km"
                />
                <input
                  type="number"
                  step="0.01"
                  value={newWeight}
                  onChange={(e) => setNewWeight(Number(e.target.value))}
                  className="apix-input text-xs"
                  placeholder="Weight (0-1)"
                />
                <button type="submit" disabled={busy} className="apix-btn-primary text-xs">
                  Add Route
                </button>
              </div>
            </form>
          )}

          <div className="apix-card p-5">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-base font-bold">Active Route Weights</h3>
                <p className="text-xs text-slate-500">
                  Current weight sum:{' '}
                  <strong className={Math.abs(editedWeightSum - 1.0) <= 0.005 ? 'text-emerald-600' : 'text-red-600'}>
                    {editedWeightSum.toFixed(4)}
                  </strong>{' '}
                  (must equal 1.0000)
                </p>
              </div>
              <button onClick={handleSaveWeights} disabled={busy} className="apix-btn-primary text-xs">
                Save Weight Basket
              </button>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                    <th className="py-2">Route</th>
                    <th className="py-2">Status</th>
                    <th className="py-2 text-right">Distance</th>
                    <th className="py-2 text-right">Weight</th>
                    {isAdmin && <th className="py-2 text-right">Actions</th>}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                  {routes.map((r) => (
                    <tr key={r.id}>
                      <td className="py-2 font-bold">
                        {r.route_code} <span className="font-normal text-slate-500">({r.name})</span>
                      </td>
                      <td className="py-2">
                        <StatusBadge label={r.is_active ? 'Active' : 'Inactive'} tone={r.is_active ? 'success' : 'neutral'} />
                      </td>
                      <td className="tabular-nums py-2 text-right">{r.distance_km} km</td>
                      <td className="py-2 text-right">
                        {r.is_active ? (
                          <input
                            type="number"
                            step="0.01"
                            min="0"
                            max="1"
                            value={weightEdits[r.id] ?? r.weight}
                            onChange={(e) =>
                              setWeightEdits((prev) => ({ ...prev, [r.id]: parseFloat(e.target.value) || 0 }))
                            }
                            className="apix-input w-24 py-1 text-right text-xs tabular-nums"
                          />
                        ) : (
                          '0.00'
                        )}
                      </td>
                      {isAdmin && (
                        <td className="py-2 text-right">
                          {r.is_active && (
                            <button
                              onClick={() => setConfirmDeactivate(r)}
                              className="rounded-lg p-1.5 text-red-600 hover:bg-red-50 dark:hover:bg-red-950/30"
                              title="Deactivate route"
                            >
                              <Trash2 className="h-4 w-4" />
                            </button>
                          )}
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* SOURCES & JOBS */}
      {tab === 'sources' && (
        <div className="space-y-6">
          <div className="apix-card p-5">
            <h3 className="mb-3 text-base font-bold">Source Adapter Controls</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                    <th className="py-2">Adapter</th>
                    <th className="py-2">Integration Status</th>
                    <th className="py-2">Schedule</th>
                    <th className="py-2 text-right">Observations</th>
                    {isAdmin && <th className="py-2 text-right">Control</th>}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                  {sources.map((s) => (
                    <tr key={s.id}>
                      <td className="py-2.5 font-bold">{s.name}</td>
                      <td className="py-2.5">
                        <StatusBadge
                          label={s.integration_status}
                          tone={s.integration_status === 'operational_synthetic' ? 'info' : 'warning'}
                        />
                      </td>
                      <td className="font-mono py-2.5 text-slate-500">{s.schedule_cron}</td>
                      <td className="tabular-nums py-2.5 text-right">{s.observations_count}</td>
                      {isAdmin && (
                        <td className="py-2.5 text-right">
                          <button
                            onClick={() => handleToggleSource(s)}
                            className="apix-btn-secondary py-1 px-2.5 text-xs"
                          >
                            {s.is_enabled ? 'Disable' : 'Enable'}
                          </button>
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="apix-card p-5">
            <h3 className="mb-3 text-base font-bold">Recent Collection Jobs</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                    <th className="py-2">Source</th>
                    <th className="py-2">Trigger</th>
                    <th className="py-2">Mode</th>
                    <th className="py-2">Status</th>
                    <th className="py-2 text-right">Collected</th>
                    <th className="py-2 text-right">Started</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                  {jobs.map((j) => (
                    <tr key={j.id}>
                      <td className="py-2 font-bold">{j.source_code}</td>
                      <td className="py-2">{j.trigger_type}</td>
                      <td className="py-2">{j.mode}</td>
                      <td className="py-2">
                        <StatusBadge
                          label={j.status}
                          tone={j.status === 'completed' ? 'success' : j.status === 'failed' ? 'danger' : 'warning'}
                        />
                      </td>
                      <td className="tabular-nums py-2 text-right">{j.quotes_collected}</td>
                      <td className="py-2 text-right text-slate-500">{new Date(j.started_at).toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* DATA & OUTLIER REVIEW */}
      {tab === 'data' && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-base font-bold">Flagged &amp; Excluded Observations Audit Queue</h3>
            <div className="flex gap-2">
              <a href={getExportUrl('csv')} className="apix-btn-secondary py-1.5 px-3 text-xs">
                <Download className="h-3.5 w-3.5" /> Export Dataset
              </a>
              <button onClick={handleReprocess} disabled={busy} className="apix-btn-primary py-1.5 px-3 text-xs">
                <RefreshCw className="h-3.5 w-3.5" /> Reprocess Cleaning Pipeline
              </button>
            </div>
          </div>

          <div className="apix-card p-5">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                    <th className="py-2">Date</th>
                    <th className="py-2">Route</th>
                    <th className="py-2">Reason</th>
                    <th className="py-2 text-right">Fare (₹)</th>
                    <th className="py-2">Status</th>
                    <th className="py-2">Details</th>
                    <th className="py-2 text-right">Review</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                  {excludedQuotes.map((ex) => (
                    <tr key={ex.id}>
                      <td className="py-2">{ex.observation_date}</td>
                      <td className="py-2 font-bold">{ex.route_code}</td>
                      <td className="py-2">
                        <StatusBadge label={ex.exclusion_reason} tone="warning" />
                      </td>
                      <td className="tabular-nums py-2 text-right font-semibold">
                        {ex.total_fare !== null ? `₹${ex.total_fare.toLocaleString('en-IN')}` : '—'}
                      </td>
                      <td className="py-2">{ex.review_status}</td>
                      <td className="max-w-xs truncate py-2 text-slate-500" title={ex.details}>
                        {ex.details}
                      </td>
                      <td className="py-2 text-right">
                        <div className="inline-flex gap-1">
                          <button
                            onClick={() => handleReviewExcluded(ex.id, 'approve')}
                            className="rounded-lg bg-emerald-50 p-1.5 text-emerald-700 hover:bg-emerald-100"
                            title="Approve override into cleaned dataset"
                          >
                            <Check className="h-3.5 w-3.5" />
                          </button>
                          <button
                            onClick={() => handleReviewExcluded(ex.id, 'reject')}
                            className="rounded-lg bg-red-50 p-1.5 text-red-700 hover:bg-red-100"
                            title="Confirm exclusion"
                          >
                            <X className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="apix-card p-5">
            <h3 className="mb-3 text-base font-bold">Latest Raw Quote Stream</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                    <th className="py-2">Date</th>
                    <th className="py-2">Route</th>
                    <th className="py-2">Flight</th>
                    <th className="py-2">Window</th>
                    <th className="py-2 text-right">Total (₹)</th>
                    <th className="py-2">Pipeline Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                  {rawQuotes.map((rq) => (
                    <tr key={rq.id}>
                      <td className="py-2">{rq.observation_date}</td>
                      <td className="py-2 font-bold">{rq.route_code}</td>
                      <td className="py-2">{rq.flight_number}</td>
                      <td className="py-2">{rq.booking_window}d</td>
                      <td className="tabular-nums py-2 text-right font-semibold">
                        ₹{rq.total_fare?.toLocaleString('en-IN') ?? '—'}
                      </td>
                      <td className="py-2">
                        <StatusBadge
                          label={rq.processing_status}
                          tone={rq.processing_status === 'cleaned' ? 'success' : 'warning'}
                        />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* INDEX ENGINE */}
      {tab === 'index' && methodology && (
        <div className="space-y-6">
          <div className="apix-card p-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="text-base font-bold">Methodology Version &amp; Recalculation Control</h3>
                <p className="text-xs text-slate-500">
                  Active: <strong>{methodology.active_methodology.version_code}</strong> · Base Period:{' '}
                  <strong>{methodology.active_base_period.code}</strong>
                </p>
              </div>
              <button onClick={handleRecalculate} disabled={busy} className="apix-btn-primary text-xs">
                <RefreshCw className="h-3.5 w-3.5" /> Recalculate All Indices
              </button>
            </div>

            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              {methodology.versions.map((v: any) => (
                <div
                  key={v.version_code}
                  className="flex items-center justify-between rounded-xl border border-slate-200 p-4 dark:border-slate-800"
                >
                  <div>
                    <p className="text-sm font-bold">{v.name}</p>
                    <p className="font-mono text-xs text-slate-500">{v.version_code}</p>
                  </div>
                  {v.is_active ? (
                    <StatusBadge label="Active" tone="success" />
                  ) : (
                    <button
                      onClick={() => handleSwitchMethodology(v.version_code)}
                      disabled={busy}
                      className="apix-btn-secondary py-1.5 px-3 text-xs"
                    >
                      Activate
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>

          <div className="apix-card p-5">
            <h3 className="mb-3 text-base font-bold">Calculation Audit Logs</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                    <th className="py-2">Range</th>
                    <th className="py-2 text-right">Dates Computed</th>
                    <th className="py-2 text-right">Weight Sum</th>
                    <th className="py-2">Notes</th>
                    <th className="py-2 text-right">Timestamp</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                  {calcLogs.map((cl) => (
                    <tr key={cl.id}>
                      <td className="py-2">
                        {cl.start_date} → {cl.end_date}
                      </td>
                      <td className="tabular-nums py-2 text-right">{cl.dates_computed}</td>
                      <td className="tabular-nums py-2 text-right">{cl.weight_sum_verified}</td>
                      <td className="py-2 text-slate-500">{cl.notes}</td>
                      <td className="py-2 text-right text-slate-500">{new Date(cl.created_at).toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* USERS & SESSIONS */}
      {tab === 'users' && isAdmin && (
        <div className="space-y-6">
          <form onSubmit={handleCreateUser} className="apix-card p-5">
            <h3 className="mb-3 flex items-center gap-2 text-base font-bold">
              <Users className="h-4 w-4 text-blue-600" /> Create Admin / Analyst Account
            </h3>
            <div className="grid gap-3 sm:grid-cols-5">
              <input
                required
                type="email"
                value={newUserEmail}
                onChange={(e) => setNewUserEmail(e.target.value)}
                className="apix-input text-xs"
                placeholder="Email"
              />
              <input
                required
                value={newUserName}
                onChange={(e) => setNewUserName(e.target.value)}
                className="apix-input text-xs"
                placeholder="Full Name"
              />
              <input
                required
                type="password"
                minLength={8}
                value={newUserPass}
                onChange={(e) => setNewUserPass(e.target.value)}
                className="apix-input text-xs"
                placeholder="Password (min 8)"
              />
              <select value={newUserRole} onChange={(e) => setNewUserRole(e.target.value)} className="apix-input text-xs">
                <option value="analyst">Analyst</option>
                <option value="admin">Admin</option>
              </select>
              <button type="submit" className="apix-btn-primary text-xs">
                Create User
              </button>
            </div>
          </form>

          <div className="grid gap-6 lg:grid-cols-2">
            <div className="apix-card p-5">
              <h3 className="mb-3 text-base font-bold">Registered Portal Users</h3>
              <div className="space-y-2 text-xs">
                {usersList.map((u) => (
                  <div
                    key={u.id}
                    className="flex items-center justify-between rounded-xl border border-slate-200/70 p-3 dark:border-slate-800"
                  >
                    <div>
                      <p className="font-bold">{u.full_name}</p>
                      <p className="text-slate-500">{u.email}</p>
                    </div>
                    <StatusBadge label={u.role.toUpperCase()} tone={u.role === 'admin' ? 'info' : 'neutral'} />
                  </div>
                ))}
              </div>
            </div>

            <div className="apix-card p-5">
              <h3 className="mb-3 text-base font-bold">Active &amp; Recent Sessions</h3>
              <div className="space-y-2 text-xs">
                {sessionsList.map((s) => (
                  <div
                    key={s.id}
                    className="flex items-center justify-between rounded-xl border border-slate-200/70 p-3 dark:border-slate-800"
                  >
                    <div>
                      <p className="font-bold">{s.user_email}</p>
                      <p className="text-slate-500">
                        IP: {s.ip_address} · {s.is_revoked ? 'Revoked' : 'Active'}
                      </p>
                    </div>
                    {!s.is_revoked && (
                      <button
                        onClick={() => handleRevokeSession(s.id)}
                        className="apix-btn-secondary py-1 px-2.5 text-xs text-red-600"
                      >
                        Revoke
                      </button>
                    )}
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* SYSTEM & AUDIT */}
      {tab === 'system' && (
        <div className="space-y-6">
          <div className="apix-card flex flex-wrap items-center justify-between gap-3 p-5">
            <div>
              <h3 className="flex items-center gap-2 text-base font-bold">
                <Settings className="h-4 w-4 text-blue-600" /> System Configuration &amp; Backup
              </h3>
              <p className="text-xs text-slate-500">
                Download a structured JSON backup of routes, weights, and national indices.
              </p>
            </div>
            {isAdmin && (
              <button
                onClick={async () => {
                  const snap = await apiFetch<any>('/admin/backup-export', {}, true);
                  const blob = new Blob([JSON.stringify(snap, null, 2)], { type: 'application/json' });
                  const url = URL.createObjectURL(blob);
                  const a = document.createElement('a');
                  a.href = url;
                  a.download = 'apix_backup_snapshot.json';
                  a.click();
                  URL.revokeObjectURL(url);
                }}
                className="apix-btn-secondary text-xs"
              >
                <Download className="h-3.5 w-3.5" /> Download JSON Backup
              </button>
            )}
          </div>

          {isAdmin && sysSettings.length > 0 && (
            <div className="apix-card p-5">
              <h3 className="mb-3 text-base font-bold">Runtime Settings</h3>
              <div className="grid gap-3 sm:grid-cols-3 text-xs">
                {sysSettings.map((st) => (
                  <div key={st.key} className="rounded-xl bg-slate-50 p-3 dark:bg-slate-900/70">
                    <p className="font-mono font-bold text-[#101B35] dark:text-white">{st.key}</p>
                    <p className="mt-1 font-semibold text-blue-600 dark:text-cyan-400">{st.value}</p>
                    <p className="mt-1 text-[11px] text-slate-500">{st.description}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="apix-card p-5">
            <h3 className="mb-3 text-base font-bold">Administrative Audit Trail</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                    <th className="py-2">Actor</th>
                    <th className="py-2">Action</th>
                    <th className="py-2">Entity</th>
                    <th className="py-2">IP</th>
                    <th className="py-2 text-right">Time</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                  {auditLogs.map((al) => (
                    <tr key={al.id}>
                      <td className="py-2 font-semibold">{al.actor_email}</td>
                      <td className="py-2">
                        <StatusBadge label={al.action} tone="neutral" />
                      </td>
                      <td className="py-2 font-mono text-slate-500">
                        {al.entity_type}:{al.entity_id}
                      </td>
                      <td className="py-2 text-slate-500">{al.ip_address}</td>
                      <td className="py-2 text-right text-slate-500">{new Date(al.created_at).toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(confirmDeactivate)}
        title="Deactivate Monitored Route?"
        description={`Deactivating ${confirmDeactivate?.route_code} removes it from active future collections. Remember to rebalance remaining route weights to sum to 1.0.`}
        confirmLabel="Deactivate Route"
        danger
        onCancel={() => setConfirmDeactivate(null)}
        onConfirm={() => confirmDeactivate && handleDeactivateRoute(confirmDeactivate)}
      />
    </div>
  );
};

