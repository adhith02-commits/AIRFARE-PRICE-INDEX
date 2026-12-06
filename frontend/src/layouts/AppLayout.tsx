import React, { useState } from 'react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom';
import {
  Activity,
  BarChart3,
  BookOpen,
  ChevronLeft,
  ChevronRight,
  Compass,
  FileText,
  FlaskConical,
  Home,
  Info,
  Lock,
  LogOut,
  Mail,
  Menu,
  Moon,
  Radio,
  Search,
  ShieldCheck,
  Sun,
  X,
} from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { useTheme } from '@/contexts/ThemeContext';

const PUBLIC_NAV = [
  { to: '/', label: 'Home', icon: Home },
  { to: '/dashboard', label: 'Live Index', icon: Activity },
  { to: '/routes', label: 'Route Explorer', icon: Compass },
  { to: '/analytics', label: 'Analytics', icon: BarChart3 },
  { to: '/sources', label: 'Data Sources', icon: Radio },
  { to: '/methodology', label: 'Methodology', icon: BookOpen },
  { to: '/research', label: 'Research', icon: FlaskConical },
  { to: '/about', label: 'About', icon: Info },
  { to: '/contact', label: 'Contact', icon: Mail },
];

export const AppLayout: React.FC<{
  children: React.ReactNode;
  syntheticBanner?: boolean;
}> = ({ children, syntheticBanner = true }) => {
  const { theme, toggleTheme } = useTheme();
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [quickSearch, setQuickSearch] = useState('');

  const pathSegments = location.pathname.split('/').filter(Boolean);

  const handleQuickSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (!quickSearch.trim()) return;
    navigate(`/routes?search=${encodeURIComponent(quickSearch.trim())}`);
    setQuickSearch('');
  };

  return (
    <div className="min-h-screen bg-[#F7F9FC] text-[#101B35] dark:bg-[#091122] dark:text-slate-100">
      {/* Top Bar */}
      <header className="apix-glass sticky top-0 z-40 border-b">
        <div className="mx-auto flex h-16 max-w-[1600px] items-center justify-between gap-4 px-4 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              className="rounded-xl p-2 text-slate-600 hover:bg-slate-100 lg:hidden dark:text-slate-300 dark:hover:bg-slate-800"
              aria-label="Toggle navigation menu"
            >
              {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>

            <Link to="/" className="flex items-center gap-2.5">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-[#101B35] via-[#2563EB] to-[#06B6D4] text-white shadow-sm">
                <span className="text-sm font-extrabold tracking-tight">Ax</span>
              </div>
              <div className="leading-tight">
                <div className="flex items-center gap-1.5">
                  <span className="text-base font-extrabold tracking-tight text-[#101B35] dark:text-white">
                    APIx
                  </span>
                  <span className="hidden rounded-md bg-blue-50 px-1.5 py-0.5 text-[10px] font-bold text-blue-700 sm:inline-block dark:bg-blue-950 dark:text-cyan-300">
                    SIH26056
                  </span>
                </div>
                <p className="hidden text-[11px] font-medium text-slate-500 sm:block dark:text-slate-400">
                  What Indian Travellers Actually Pay
                </p>
              </div>
            </Link>
          </div>

          {/* Search bar */}
          <form onSubmit={handleQuickSearch} className="hidden max-w-xs flex-1 md:block">
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                type="search"
                value={quickSearch}
                onChange={(e) => setQuickSearch(e.target.value)}
                placeholder="Search route (e.g. DEL-BOM, Kochi)..."
                className="apix-input pl-9 py-2 text-xs"
                aria-label="Search monitored routes"
              />
            </div>
          </form>

          {/* Right controls */}
          <div className="flex items-center gap-2">
            <button
              onClick={toggleTheme}
              className="rounded-xl border border-slate-200 bg-white p-2 text-slate-600 transition hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800"
              aria-label="Toggle dark or light theme"
              title="Toggle theme"
            >
              {theme === 'light' ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
            </button>

            {user ? (
              <div className="flex items-center gap-2">
                <Link
                  to="/admin"
                  className="apix-btn-secondary py-2 px-3 text-xs"
                >
                  <ShieldCheck className="h-4 w-4 text-blue-600 dark:text-cyan-400" />
                  <span className="hidden sm:inline">{user.role.toUpperCase()} Portal</span>
                </Link>
                <button
                  onClick={() => logout().then(() => navigate('/'))}
                  className="rounded-xl border border-slate-200 p-2 text-slate-500 hover:bg-red-50 hover:text-red-600 dark:border-slate-700 dark:hover:bg-red-950/30"
                  title="Sign out"
                  aria-label="Sign out"
                >
                  <LogOut className="h-4 w-4" />
                </button>
              </div>
            ) : (
              <Link to="/login" className="apix-btn-primary py-2 px-3.5 text-xs">
                <Lock className="h-3.5 w-3.5" />
                <span>Admin Portal</span>
              </Link>
            )}
          </div>
        </div>

        {/* Synthetic mode transparent disclosure bar */}
        {syntheticBanner && (
          <div className="border-t border-amber-200/70 bg-amber-50/80 px-4 py-1.5 text-center text-[11px] font-medium text-amber-900 dark:border-amber-900/40 dark:bg-amber-950/30 dark:text-amber-200">
            <strong>Demonstration Dataset Mode:</strong> Current index figures use clearly labelled, reproducible synthetic airfare observations until permitted airline/OTA API credentials are activated. Experimental prototype — distinct from official MoSPI CPI.
          </div>
        )}
      </header>

      <div className="mx-auto flex max-w-[1600px]">
        {/* Desktop Sidebar */}
        <aside
          className={`sticky top-16 hidden h-[calc(100vh-4rem)] shrink-0 border-r border-slate-200/80 bg-white/60 transition-all lg:flex lg:flex-col dark:border-slate-800 dark:bg-[#0B1426]/70 ${
            sidebarCollapsed ? 'w-20' : 'w-60'
          }`}
        >
          <nav className="flex-1 space-y-1 overflow-y-auto p-3" aria-label="Main navigation">
            {PUBLIC_NAV.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === '/'}
                  className={({ isActive }) =>
                    `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all ${
                      isActive
                        ? 'bg-[#101B35] text-white shadow-sm dark:bg-blue-600'
                        : 'text-slate-600 hover:bg-slate-100 hover:text-[#101B35] dark:text-slate-300 dark:hover:bg-slate-800/70 dark:hover:text-white'
                    }`
                  }
                  title={sidebarCollapsed ? item.label : undefined}
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  {!sidebarCollapsed && <span>{item.label}</span>}
                </NavLink>
              );
            })}

            <div className="my-3 border-t border-slate-200/70 dark:border-slate-800" />
            <NavLink
              to="/admin"
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-blue-600 text-white shadow-sm'
                    : 'text-slate-600 hover:bg-slate-100 hover:text-[#101B35] dark:text-slate-300 dark:hover:bg-slate-800/70'
                }`
              }
            >
              <ShieldCheck className="h-4 w-4 shrink-0" />
              {!sidebarCollapsed && <span>Admin Console</span>}
            </NavLink>
            <a
              href="/api/v1/reports/export?format=pdf"
              className="flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium text-slate-600 transition hover:bg-slate-100 hover:text-[#101B35] dark:text-slate-300 dark:hover:bg-slate-800/70"
            >
              <FileText className="h-4 w-4 shrink-0" />
              {!sidebarCollapsed && <span>Download PDF Brief</span>}
            </a>
          </nav>

          <div className="border-t border-slate-200/70 p-3 dark:border-slate-800">
            <button
              onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
              className="flex w-full items-center justify-center rounded-xl border border-slate-200 py-2 text-xs font-medium text-slate-500 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-400 dark:hover:bg-slate-800"
              aria-label="Collapse sidebar"
            >
              {sidebarCollapsed ? <ChevronRight className="h-4 w-4" /> : <><ChevronLeft className="mr-1 h-4 w-4" /> Collapse</>}
            </button>
          </div>
        </aside>

        {/* Mobile drawer */}
        {mobileMenuOpen && (
          <div className="fixed inset-0 z-40 bg-slate-950/50 lg:hidden" onClick={() => setMobileMenuOpen(false)}>
            <div
              className="h-full w-72 bg-white p-4 shadow-xl dark:bg-[#0F1B33]"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="mb-4 flex items-center justify-between">
                <span className="text-base font-bold">APIx Navigation</span>
                <button onClick={() => setMobileMenuOpen(false)} aria-label="Close mobile menu">
                  <X className="h-5 w-5" />
                </button>
              </div>
              <nav className="space-y-1">
                {PUBLIC_NAV.map((item) => {
                  const Icon = item.icon;
                  return (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      end={item.to === '/'}
                      onClick={() => setMobileMenuOpen(false)}
                      className={({ isActive }) =>
                        `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium ${
                          isActive ? 'bg-[#101B35] text-white' : 'text-slate-600 dark:text-slate-300'
                        }`
                      }
                    >
                      <Icon className="h-4 w-4" />
                      <span>{item.label}</span>
                    </NavLink>
                  );
                })}
                <NavLink
                  to="/admin"
                  onClick={() => setMobileMenuOpen(false)}
                  className="flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium text-blue-600 dark:text-cyan-400"
                >
                  <ShieldCheck className="h-4 w-4" />
                  <span>Admin Console</span>
                </NavLink>
              </nav>
            </div>
          </div>
        )}

        {/* Main workspace */}
        <main className="min-w-0 flex-1 px-4 py-6 sm:px-6 lg:px-8">
          {/* Breadcrumbs */}
          {pathSegments.length > 0 && (
            <nav aria-label="Breadcrumb" className="mb-4 flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
              <Link to="/" className="hover:text-blue-600">APIx</Link>
              {pathSegments.map((seg, idx) => (
                <React.Fragment key={idx}>
                  <span>/</span>
                  <span className="font-semibold capitalize text-[#101B35] dark:text-slate-200">
                    {decodeURIComponent(seg)}
                  </span>
                </React.Fragment>
              ))}
            </nav>
          )}

          {children}

          {/* Professional Footer */}
          <footer className="mt-14 border-t border-slate-200/80 pt-8 pb-6 text-xs text-slate-500 dark:border-slate-800 dark:text-slate-400">
            <div className="grid gap-6 md:grid-cols-3">
              <div>
                <p className="text-sm font-bold text-[#101B35] dark:text-white">
                  APIx — India&apos;s Real-Time Airfare Price Index
                </p>
                <p className="mt-1 leading-relaxed">
                  &ldquo;What Indian Travellers Actually Pay.&rdquo; Developed by Team <strong>Binary Beasts</strong> for
                  Smart India Hackathon 2026 (Problem Statement <strong>SIH26056</strong>) in alignment with MoSPI CPI research.
                </p>
              </div>
              <div className="grid grid-cols-2 gap-2">
                <Link to="/dashboard" className="hover:text-blue-600">Live Index</Link>
                <Link to="/routes" className="hover:text-blue-600">Route Explorer</Link>
                <Link to="/analytics" className="hover:text-blue-600">Analytics</Link>
                <Link to="/methodology" className="hover:text-blue-600">Methodology</Link>
                <Link to="/sources" className="hover:text-blue-600">Data Sources</Link>
                <Link to="/research" className="hover:text-blue-600">Research &amp; CPI</Link>
              </div>
              <div className="md:text-right">
                <p className="font-semibold text-[#101B35] dark:text-slate-200">Compliance &amp; OpenAPI</p>
                <p className="mt-1">
                  Robots.txt compliant · Zero CAPTCHA bypass ·{' '}
                  <a href="/docs" target="_blank" rel="noreferrer" className="text-blue-600 hover:underline dark:text-cyan-400">
                    Swagger API Docs
                  </a>
                </p>
                <p className="mt-1">© 2026 Binary Beasts · Experimental Economic Platform</p>
              </div>
            </div>
          </footer>
        </main>
      </div>
    </div>
  );
};

