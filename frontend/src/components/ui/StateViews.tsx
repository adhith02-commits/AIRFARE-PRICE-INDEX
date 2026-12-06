import React from 'react';
import { AlertCircle, Database, RefreshCw, X } from 'lucide-react';

export const LoadingSkeleton: React.FC<{ rows?: number; className?: string }> = ({
  rows = 3,
  className = '',
}) => (
  <div className={`space-y-3 ${className}`} role="status" aria-label="Loading data">
    {Array.from({ length: rows }).map((_, i) => (
      <div
        key={i}
        className="h-12 w-full animate-pulse rounded-xl bg-slate-200/70 dark:bg-slate-800/80"
      />
    ))}
  </div>
);

export const EmptyState: React.FC<{
  title: string;
  description: string;
  action?: React.ReactNode;
}> = ({ title, description, action }) => (
  <div className="apix-card flex flex-col items-center justify-center p-10 text-center">
    <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-slate-100 text-slate-500 dark:bg-slate-800 dark:text-slate-400">
      <Database className="h-6 w-6" />
    </div>
    <h3 className="text-base font-semibold text-[#101B35] dark:text-white">{title}</h3>
    <p className="mt-1 max-w-md text-sm text-slate-500 dark:text-slate-400">{description}</p>
    {action && <div className="mt-4">{action}</div>}
  </div>
);

export const ErrorState: React.FC<{
  message: string;
  onRetry?: () => void;
}> = ({ message, onRetry }) => (
  <div className="apix-card border-red-200 bg-red-50/50 p-6 dark:border-red-900/50 dark:bg-red-950/20">
    <div className="flex items-start gap-3">
      <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-red-600" />
      <div className="flex-1">
        <h3 className="text-sm font-semibold text-red-900 dark:text-red-300">Unable to load dataset</h3>
        <p className="mt-1 text-xs text-red-700 dark:text-red-400">{message}</p>
        {onRetry && (
          <button onClick={onRetry} className="apix-btn-secondary mt-3 py-1.5 text-xs">
            <RefreshCw className="h-3.5 w-3.5" /> Retry Request
          </button>
        )}
      </div>
    </div>
  </div>
);

export const ConfirmDialog: React.FC<{
  open: boolean;
  title: string;
  description: string;
  confirmLabel?: string;
  danger?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}> = ({ open, title, description, confirmLabel = 'Confirm', danger = false, onConfirm, onCancel }) => {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-sm">
      <div className="apix-card w-full max-w-md p-6 shadow-elevated" role="dialog" aria-modal="true">
        <div className="flex items-start justify-between">
          <h3 className="text-lg font-bold text-[#101B35] dark:text-white">{title}</h3>
          <button
            onClick={onCancel}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
            aria-label="Close dialog"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">{description}</p>
        <div className="mt-6 flex justify-end gap-2">
          <button onClick={onCancel} className="apix-btn-secondary">
            Cancel
          </button>
          <button
            onClick={onConfirm}
            className={`inline-flex items-center justify-center rounded-xl px-4 py-2.5 text-sm font-semibold text-white transition ${
              danger ? 'bg-red-600 hover:bg-red-700' : 'bg-blue-600 hover:bg-blue-700'
            }`}
          >
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
};

export const StatusBadge: React.FC<{
  label: string;
  tone?: 'success' | 'warning' | 'danger' | 'info' | 'neutral';
}> = ({ label, tone = 'neutral' }) => {
  const styles: Record<string, string> = {
    success: 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/40 dark:text-emerald-300 dark:border-emerald-800',
    warning: 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-950/40 dark:text-amber-300 dark:border-amber-800',
    danger: 'bg-red-50 text-red-700 border-red-200 dark:bg-red-950/40 dark:text-red-300 dark:border-red-800',
    info: 'bg-blue-50 text-blue-700 border-blue-200 dark:bg-blue-950/40 dark:text-blue-300 dark:border-blue-800',
    neutral: 'bg-slate-100 text-slate-700 border-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700',
  };
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${styles[tone]}`}>
      {label}
    </span>
  );
};

export const StatCard: React.FC<{
  label: string;
  value: string;
  subtext?: string;
  delta?: number | null;
  icon?: React.ReactNode;
}> = ({ label, value, subtext, delta, icon }) => {
  const deltaPositive = delta !== undefined && delta !== null && delta > 0;
  const deltaNegative = delta !== undefined && delta !== null && delta < 0;
  return (
    <div className="apix-card p-5">
      <div className="flex items-start justify-between gap-2">
        <span className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
          {label}
        </span>
        {icon && <div className="text-blue-600 dark:text-cyan-400">{icon}</div>}
      </div>
      <div className="mt-2.5 flex items-baseline gap-2.5">
        <span className="tabular-nums text-2xl font-bold tracking-tight text-[#101B35] dark:text-white">
          {value}
        </span>
        {delta !== undefined && delta !== null && (
          <span
            className={`tabular-nums rounded-md px-1.5 py-0.5 text-xs font-semibold ${
              deltaPositive
                ? 'bg-red-50 text-red-600 dark:bg-red-950/40 dark:text-red-400'
                : deltaNegative
                ? 'bg-emerald-50 text-emerald-600 dark:bg-emerald-950/40 dark:text-emerald-400'
                : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300'
            }`}
            title="For fare prices, positive change indicates fare inflation"
          >
            {delta > 0 ? `+${delta.toFixed(2)}%` : `${delta.toFixed(2)}%`}
          </span>
        )}
      </div>
      {subtext && <p className="mt-1.5 text-xs text-slate-500 dark:text-slate-400">{subtext}</p>}
    </div>
  );
};

