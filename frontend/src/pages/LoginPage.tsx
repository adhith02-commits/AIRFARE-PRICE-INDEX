import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { KeyRound, Lock, ShieldCheck } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { useToast } from '@/contexts/ToastContext';
import { apiFetch } from '@/services/api';

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const { pushToast } = useToast();
  const navigate = useNavigate();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);

  const [resetMode, setResetMode] = useState(false);
  const [resetToken, setResetToken] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [devResetHint, setDevResetHint] = useState<string | null>(null);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const user = await login(email, password);
      pushToast(`Signed in as ${user.full_name}`, 'success', `Role: ${user.role}`);
      navigate('/admin');
    } catch (err: any) {
      pushToast('Authentication failed', 'error', err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleRequestReset = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await apiFetch<any>('/auth/password-reset/request', {
        method: 'POST',
        body: JSON.stringify({ email }),
      });
      if (res.dev_reset_token) {
        setDevResetHint(res.dev_reset_token);
        setResetToken(res.dev_reset_token);
      }
      pushToast('Reset token issued', 'info', res.message);
    } catch (err: any) {
      pushToast('Reset request failed', 'error', err.message);
    }
  };

  const handleConfirmReset = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch('/auth/password-reset/confirm', {
        method: 'POST',
        body: JSON.stringify({ token: resetToken, new_password: newPassword }),
      });
      pushToast('Password updated', 'success', 'You may now sign in with your new password.');
      setResetMode(false);
      setDevResetHint(null);
    } catch (err: any) {
      pushToast('Reset failed', 'error', err.message);
    }
  };

  return (
    <div className="mx-auto max-w-md py-8">
      <div className="apix-card p-6 sm:p-8">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#101B35] text-white dark:bg-blue-600">
            <ShieldCheck className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-xl font-extrabold text-[#101B35] dark:text-white">
              APIx Administrative Portal
            </h1>
            <p className="text-xs text-slate-500">Role-based access for Admins &amp; Economic Analysts</p>
          </div>
        </div>

        {!resetMode ? (
          <form onSubmit={handleLogin} className="mt-6 space-y-4">
            <div>
              <label className="mb-1 block text-xs font-semibold">Institutional Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="apix-input"
                placeholder="admin@apix.gov.in"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Password</label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="apix-input"
                placeholder="••••••••••••"
              />
            </div>

            <button type="submit" disabled={loading} className="apix-btn-primary w-full">
              <Lock className="h-4 w-4" />
              <span>{loading ? 'Verifying...' : 'Sign In Securely'}</span>
            </button>

            <div className="flex items-center justify-between pt-2 text-xs">
              <button
                type="button"
                onClick={() => setResetMode(true)}
                className="font-semibold text-blue-600 hover:underline dark:text-cyan-400"
              >
                Forgot / Reset Password?
              </button>
              <span className="text-slate-400">PBKDF2-SHA256 + JWT</span>
            </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-[11px] text-slate-600 dark:border-slate-800 dark:bg-slate-900/60 dark:text-slate-300">
              <p className="font-bold text-[#101B35] dark:text-white">Development Environment Setup</p>
              <p className="mt-1">
                Seeded credentials are configured via <code className="font-mono">.env</code> (<code className="font-mono">DEV_ADMIN_EMAIL</code> /{' '}
                <code className="font-mono">DEV_ANALYST_EMAIL</code>). Never use development defaults in production.
              </p>
            </div>
          </form>
        ) : (
          <div className="mt-6 space-y-4">
            <form onSubmit={handleRequestReset} className="space-y-3">
              <div>
                <label className="mb-1 block text-xs font-semibold">Account Email</label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="apix-input"
                  placeholder="admin@apix.gov.in"
                />
              </div>
              <button type="submit" className="apix-btn-secondary w-full text-xs">
                <KeyRound className="h-4 w-4" /> Request Reset Token
              </button>
            </form>

            {devResetHint && (
              <div className="rounded-xl bg-blue-50 p-3 text-[11px] text-blue-900 dark:bg-blue-950/40 dark:text-blue-200">
                <strong>Dev Mode Reset Token:</strong> <code className="font-mono">{devResetHint}</code>
              </div>
            )}

            <form onSubmit={handleConfirmReset} className="space-y-3 border-t border-slate-200 pt-4 dark:border-slate-800">
              <div>
                <label className="mb-1 block text-xs font-semibold">Reset Token</label>
                <input
                  required
                  value={resetToken}
                  onChange={(e) => setResetToken(e.target.value)}
                  className="apix-input"
                  placeholder="Paste reset token"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold">New Password (min 8 chars)</label>
                <input
                  type="password"
                  required
                  minLength={8}
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  className="apix-input"
                />
              </div>
              <button type="submit" className="apix-btn-primary w-full text-xs">
                Confirm New Password
              </button>
            </form>

            <button
              type="button"
              onClick={() => setResetMode(false)}
              className="w-full text-center text-xs font-semibold text-slate-500 hover:underline"
            >
              Back to Sign In
            </button>
          </div>
        )}
      </div>
    </div>
  );
};

