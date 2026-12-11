import React, { useState } from 'react';
import {
  BarChart3,
  BookMarked,
  ClipboardCheck,
  Compass,
  FileText,
  GraduationCap,
  LayoutDashboard,
  Library,
  LogOut,
  Menu,
  Moon,
  Settings,
  Sparkles,
  Sun,
  X,
} from 'lucide-react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { env } from '../../config/env';
import { useAppState } from '../../context/AppStateContext';
import { Badge } from '../ui/Badge';
import { ErrorBanner } from '../ui/Feedback';

interface NavItem {
  to: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
}

const PRIMARY_NAV: NavItem[] = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/advisor', label: 'AI Learning Advisor', icon: Sparkles },
  { to: '/plan-review', label: 'Plan Review', icon: ClipboardCheck },
  { to: '/library', label: 'Course Library', icon: Library },
  { to: '/my-learning', label: 'My Learning', icon: Compass },
  { to: '/classroom/course-python-dev', label: 'Learning Classroom', icon: BookMarked },
  { to: '/notes', label: 'Notes', icon: FileText },
  { to: '/progress', label: 'Progress', icon: BarChart3 },
  { to: '/settings', label: 'Profile & Settings', icon: Settings },
];

export const AppShell: React.FC = () => {
  const { user, theme, toggleTheme, logout, globalError, clearError } = useAppState();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const renderNavLinks = (onNavigate?: () => void) => (
    <nav aria-label="Primary Navigation" className="flex-1 space-y-1 px-3 py-4">
      {PRIMARY_NAV.map((item) => {
        const Icon = item.icon;
        return (
          <NavLink
            key={item.to}
            to={item.to}
            onClick={onNavigate}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                isActive
                  ? 'bg-accent-soft text-accent'
                  : 'text-ink-secondary hover:bg-subtle hover:text-ink'
              }`
            }
          >
            <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
            <span className="truncate">{item.label}</span>
          </NavLink>
        );
      })}
    </nav>
  );

  return (
    <div className="flex min-h-screen bg-canvas text-ink">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 flex-col border-r border-border bg-sidebar lg:flex">
        <div className="flex items-center gap-2.5 border-b border-border px-5 py-4">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-accent text-white">
            <GraduationCap className="h-5 w-5" aria-hidden="true" />
          </div>
          <div className="min-w-0">
            <p className="truncate text-base font-semibold tracking-tight text-ink">
              {env.appName}
            </p>
            <p className="truncate text-xs text-ink-muted">AI Learning Platform</p>
          </div>
        </div>

        {renderNavLinks()}

        <div className="border-t border-border p-4">
          <div className="rounded-lg bg-subtle p-3 text-xs text-ink-secondary">
            <p className="font-semibold text-ink">Demo Environment</p>
            <p className="mt-0.5 leading-snug">
              Mock services active. FastAPI + PostgreSQL integration starts after frontend approval.
            </p>
          </div>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden" role="dialog" aria-modal="true">
          <div
            className="fixed inset-0 bg-slate-900/40"
            onClick={() => setMobileMenuOpen(false)}
          />
          <aside className="relative z-10 flex w-72 flex-col border-r border-border bg-sidebar shadow-elevated">
            <div className="flex items-center justify-between border-b border-border px-5 py-4">
              <div className="flex items-center gap-2">
                <GraduationCap className="h-5 w-5 text-accent" aria-hidden="true" />
                <span className="font-semibold text-ink">{env.appName}</span>
              </div>
              <button
                type="button"
                aria-label="Close navigation menu"
                onClick={() => setMobileMenuOpen(false)}
                className="rounded-lg p-1.5 text-ink-secondary hover:bg-subtle"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            {renderNavLinks(() => setMobileMenuOpen(false))}
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between gap-3 border-b border-border bg-surface/95 px-4 py-3 backdrop-blur sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              aria-label="Open navigation menu"
              onClick={() => setMobileMenuOpen(true)}
              className="rounded-lg border border-border p-2 text-ink-secondary hover:bg-subtle lg:hidden"
            >
              <Menu className="h-4 w-4" />
            </button>
            {env.useMockData && (
              <Badge variant="warning">Mock Data Mode — No Backend Connected</Badge>
            )}
          </div>

          <div className="flex items-center gap-2 sm:gap-3">
            <button
              type="button"
              onClick={toggleTheme}
              aria-label={`Switch to ${theme === 'light' ? 'dark' : 'light'} theme`}
              className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-surface px-2.5 py-1.5 text-xs font-medium text-ink-secondary hover:bg-subtle hover:text-ink"
            >
              {theme === 'light' ? (
                <>
                  <Moon className="h-3.5 w-3.5" aria-hidden="true" />
                  <span className="hidden sm:inline">Dark</span>
                </>
              ) : (
                <>
                  <Sun className="h-3.5 w-3.5" aria-hidden="true" />
                  <span className="hidden sm:inline">Light</span>
                </>
              )}
            </button>

            <div className="hidden items-center gap-2 rounded-lg border border-border bg-subtle/60 px-2.5 py-1 text-xs sm:flex">
              <span className="font-medium text-ink">{user?.name ?? 'Guest Preview'}</span>
              <span className="text-ink-muted">· Demo</span>
            </div>

            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex items-center gap-1.5 rounded-lg border border-border px-2.5 py-1.5 text-xs font-medium text-ink-secondary hover:bg-subtle hover:text-ink"
            >
              <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
              <span className="hidden sm:inline">Sign Out</span>
            </button>
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
          {globalError && <ErrorBanner message={globalError} onDismiss={clearError} />}
          <Outlet />
        </main>
      </div>
    </div>
  );
};
