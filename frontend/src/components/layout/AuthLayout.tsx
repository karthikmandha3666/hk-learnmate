import React from 'react';
import { GraduationCap, Moon, Sun } from 'lucide-react';
import { env } from '../../config/env';
import { useAppState } from '../../context/AppStateContext';
import { Badge } from '../ui/Badge';

export const AuthLayout: React.FC<{
  title: string;
  subtitle: string;
  children: React.ReactNode;
}> = ({ title, subtitle, children }) => {
  const { theme, toggleTheme } = useAppState();

  return (
    <div className="flex min-h-screen flex-col bg-canvas text-ink">
      <header className="flex items-center justify-between border-b border-border bg-surface px-6 py-3.5">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-accent text-white">
            <GraduationCap className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <span className="text-base font-semibold tracking-tight text-ink">{env.appName}</span>
            <p className="text-xs text-ink-muted">Personalised AI Learning Platform</p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {env.useMockData && <Badge variant="warning">Frontend Mock Preview</Badge>}
          <button
            type="button"
            onClick={toggleTheme}
            aria-label={`Switch to ${theme === 'light' ? 'dark' : 'light'} mode`}
            className="rounded-lg border border-border p-2 text-ink-secondary hover:bg-subtle hover:text-ink"
          >
            {theme === 'light' ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
          </button>
        </div>
      </header>

      <main className="flex flex-1 items-center justify-center px-4 py-10">
        <div className="grid w-full max-w-4xl gap-8 lg:grid-cols-5 lg:items-center">
          <div className="hidden space-y-4 lg:col-span-2 lg:block">
            <Badge variant="accent">Phase 1 Frontend Preview</Badge>
            <h1 className="text-3xl font-semibold tracking-tight text-ink">
              Turn any learning goal into a structured classroom.
            </h1>
            <p className="text-sm leading-relaxed text-ink-secondary">
              Plan personalised beginner-to-advanced curricula with the AI Learning Advisor, review
              every module before approval, and study in a guided classroom.
            </p>
            <div className="rounded-xl border border-border bg-surface p-4 text-xs text-ink-secondary shadow-card">
              <p className="font-semibold text-ink">Backend Status Notice</p>
              <p className="mt-1">
                Running in local frontend preview mode. Authentication and course storage use mock
                state until the FastAPI + PostgreSQL backend is connected in Phase 1/2.
              </p>
            </div>
          </div>

          <div className="rounded-2xl border border-border bg-surface p-6 shadow-elevated sm:p-8 lg:col-span-3">
            <h2 className="text-xl font-semibold text-ink">{title}</h2>
            <p className="mt-1 text-sm text-ink-secondary">{subtitle}</p>
            <div className="mt-6">{children}</div>
          </div>
        </div>
      </main>
    </div>
  );
};
