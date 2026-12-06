import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import { ThemeProvider } from '@/contexts/ThemeContext';
import { ToastProvider } from '@/contexts/ToastContext';
import { AuthProvider } from '@/contexts/AuthContext';
import { AppRoutes } from '@/App';

describe('APIx Frontend Integration', () => {
  beforeEach(() => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string) => {
        if (url.includes('/index/latest')) {
          return {
            ok: true,
            json: async () => ({
              index_date: '2026-12-06',
              base_period_code: '2026-BASE-W1',
              base_period_label: 'Baseline',
              base_index_value: 100,
              methodology_version: 'v1.0-arithmetic',
              aggregation_method: 'weighted_arithmetic',
              index_arithmetic_inclusive: 103.42,
              index_arithmetic_exclusive: 102.95,
              index_geometric_inclusive: 103.31,
              index_geometric_exclusive: 102.85,
              primary_index: 103.42,
              daily_change_pct: 0.45,
              weekly_change_pct: 1.12,
              monthly_change_pct: 2.34,
              yoy_change_pct: null,
              yoy_status: 'Insufficient historical coverage (< 365 days)',
              routes_covered: 10,
              total_observations: 8500,
              latest_day_observations: 250,
              active_sources_count: 8,
              last_collection_at: '2026-12-06T09:30:00Z',
              data_quality_score: 98.4,
              synthetic_demo_mode: true,
              disclaimer: 'Experimental prototype',
            }),
          } as Response;
        }
        return {
          ok: true,
          json: async () => ({ items: [] }),
        } as Response;
      }),
    );
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('renders the APIx hero, tagline, and live index preview', async () => {
    render(
      <ThemeProvider>
        <ToastProvider>
          <AuthProvider>
            <MemoryRouter initialEntries={['/']}>
              <AppRoutes />
            </MemoryRouter>
          </AuthProvider>
        </ToastProvider>
      </ThemeProvider>,
    );

    await waitFor(
      () => {
        expect(screen.getByText(/India's Airfare Price Index/i)).toBeInTheDocument();
      },
      { timeout: 5000 },
    );
    expect(screen.getAllByText(/What Indian Travellers Actually Pay/i).length).toBeGreaterThan(0);
    await waitFor(
      () => {
        expect(screen.getByText('103.42')).toBeInTheDocument();
      },
      { timeout: 5000 },
    );
  });

  it('renders Login page with institutional credentials form', async () => {
    render(
      <ThemeProvider>
        <ToastProvider>
          <AuthProvider>
            <MemoryRouter initialEntries={['/login']}>
              <AppRoutes />
            </MemoryRouter>
          </AuthProvider>
        </ToastProvider>
      </ThemeProvider>,
    );

    await waitFor(
      () => {
        expect(screen.getByText(/APIx Administrative Portal/i)).toBeInTheDocument();
      },
      { timeout: 5000 },
    );
    expect(screen.getByPlaceholderText('admin@apix.gov.in')).toBeInTheDocument();
  });
});
