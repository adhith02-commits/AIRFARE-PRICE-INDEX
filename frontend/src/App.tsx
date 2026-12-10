import React, { Suspense, lazy } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { Analytics } from '@vercel/analytics/react';
import { AuthProvider } from '@/contexts/AuthContext';
import { ThemeProvider } from '@/contexts/ThemeContext';
import { ToastProvider } from '@/contexts/ToastContext';
import { AppLayout } from '@/layouts/AppLayout';
import { LoadingSkeleton } from '@/components/ui/StateViews';

// Code-split routes for optimal performance and Core Web Vitals
const LandingPage = lazy(() => import('@/pages/LandingPage').then((m) => ({ default: m.LandingPage })));
const DashboardPage = lazy(() => import('@/pages/DashboardPage').then((m) => ({ default: m.DashboardPage })));
const RouteExplorerPage = lazy(() =>
  import('@/pages/RouteExplorerPage').then((m) => ({ default: m.RouteExplorerPage })),
);
const SourcesPage = lazy(() => import('@/pages/SourcesPage').then((m) => ({ default: m.SourcesPage })));
const AnalyticsPage = lazy(() => import('@/pages/AnalyticsPage').then((m) => ({ default: m.AnalyticsPage })));
const MethodologyPage = lazy(() =>
  import('@/pages/MethodologyPage').then((m) => ({ default: m.MethodologyPage })),
);
const ResearchPage = lazy(() =>
  import('@/pages/ResearchAboutContactPages').then((m) => ({ default: m.ResearchPage })),
);
const AboutPage = lazy(() =>
  import('@/pages/ResearchAboutContactPages').then((m) => ({ default: m.AboutPage })),
);
const ContactPage = lazy(() =>
  import('@/pages/ResearchAboutContactPages').then((m) => ({ default: m.ContactPage })),
);
const LoginPage = lazy(() => import('@/pages/LoginPage').then((m) => ({ default: m.LoginPage })));
const AdminPortalPage = lazy(() =>
  import('@/pages/AdminPortalPage').then((m) => ({ default: m.AdminPortalPage })),
);

export const AppRoutes: React.FC = () => (
  <AppLayout>
    <Suspense fallback={<LoadingSkeleton rows={6} />}>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/routes" element={<RouteExplorerPage />} />
        <Route path="/sources" element={<SourcesPage />} />
        <Route path="/analytics" element={<AnalyticsPage />} />
        <Route path="/methodology" element={<MethodologyPage />} />
        <Route path="/research" element={<ResearchPage />} />
        <Route path="/about" element={<AboutPage />} />
        <Route path="/contact" element={<ContactPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/admin" element={<AdminPortalPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Suspense>
  </AppLayout>
);

export const App: React.FC = () => (
  <ThemeProvider>
    <ToastProvider>
      <AuthProvider>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </AuthProvider>
    </ToastProvider>
    <Analytics />
  </ThemeProvider>
);

export default App;

