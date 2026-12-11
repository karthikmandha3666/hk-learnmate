import React, { useState } from 'react';
import { Check, Moon, Sun } from 'lucide-react';
import { env } from '../config/env';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Card, PageHeader } from '../components/ui/Card';
import { useAppState } from '../context/AppStateContext';

export const ProfileSettingsPage: React.FC = () => {
  const { user, theme, setTheme, updateProfile } = useAppState();

  const [name, setName] = useState(user?.name ?? 'Karthik M.');
  const [dailyTarget, setDailyTarget] = useState(user?.dailyStudyMinutesTarget ?? 90);
  const [aiMode, setAiMode] = useState<'local_ollama' | 'cloud_ai' | 'hybrid'>(
    user?.preferredAiMode ?? 'local_ollama'
  );
  const [modelName, setModelName] = useState(user?.preferredModel ?? 'qwen2.5:1.5b');
  const [ollamaUrl, setOllamaUrl] = useState(user?.ollamaEndpoint ?? 'http://localhost:11434');
  const [savedNotice, setSavedNotice] = useState(false);

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    updateProfile({
      name: name.trim() || 'Learner',
      dailyStudyMinutesTarget: dailyTarget,
      preferredAiMode: aiMode,
      preferredModel: modelName.trim() || 'qwen2.5:1.5b',
      ollamaEndpoint: ollamaUrl.trim() || 'http://localhost:11434',
    });
    setSavedNotice(true);
    window.setTimeout(() => setSavedNotice(false), 2500);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Profile & Settings"
        subtitle="Customize theme preferences, daily learning targets, and AI provider preview configuration."
      />

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="space-y-4">
          <h2 className="text-base font-semibold text-ink">Appearance Theme</h2>
          <p className="text-sm text-ink-secondary">
            Light theme is the default. Toggle between crisp Light and Dark modes anytime.
          </p>
          <div className="flex gap-2">
            <Button
              variant={theme === 'light' ? 'primary' : 'secondary'}
              onClick={() => setTheme('light')}
              className="flex-1"
            >
              <Sun className="h-4 w-4" aria-hidden="true" />
              Light
            </Button>
            <Button
              variant={theme === 'dark' ? 'primary' : 'secondary'}
              onClick={() => setTheme('dark')}
              className="flex-1"
            >
              <Moon className="h-4 w-4" aria-hidden="true" />
              Dark
            </Button>
          </div>

          <div className="border-t border-border pt-4 text-xs text-ink-secondary">
            <p className="font-semibold text-ink">Runtime Connection Info</p>
            <p className="mt-1">API Base URL: {env.apiBaseUrl}</p>
            <p className="mt-0.5">
              Mode: {env.useMockData ? 'Frontend Mock Service' : 'Live FastAPI Backend'}
            </p>
          </div>
        </Card>

        <Card className="lg:col-span-2">
          <form onSubmit={handleSave} className="space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-semibold text-ink">Learner Profile & AI Preferences</h2>
              <Badge variant="neutral">No API Secrets Stored in Browser</Badge>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="prof-name" className="mb-1 block text-xs font-medium text-ink-secondary">
                  Display Name
                </label>
                <input
                  id="prof-name"
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="w-full rounded-lg border border-border-strong bg-surface px-3 py-2 text-sm text-ink"
                />
              </div>

              <div>
                <label htmlFor="prof-target" className="mb-1 block text-xs font-medium text-ink-secondary">
                  Daily Study Target (minutes)
                </label>
                <input
                  id="prof-target"
                  type="number"
                  min={15}
                  max={480}
                  value={dailyTarget}
                  onChange={(e) => setDailyTarget(Number(e.target.value) || 60)}
                  className="w-full rounded-lg border border-border-strong bg-surface px-3 py-2 text-sm text-ink"
                />
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="prof-ai-mode" className="mb-1 block text-xs font-medium text-ink-secondary">
                  AI Provider Strategy (Phase 10 Preview)
                </label>
                <select
                  id="prof-ai-mode"
                  value={aiMode}
                  onChange={(e) =>
                    setAiMode(e.target.value as 'local_ollama' | 'cloud_ai' | 'hybrid')
                  }
                  className="w-full rounded-lg border border-border-strong bg-surface px-3 py-2 text-sm text-ink"
                >
                  <option value="local_ollama">Local Ollama Only</option>
                  <option value="cloud_ai">Configured Cloud AI (Server-Managed Keys)</option>
                  <option value="hybrid">Hybrid (Local First, Cloud Fallback)</option>
                </select>
              </div>

              <div>
                <label htmlFor="prof-model" className="mb-1 block text-xs font-medium text-ink-secondary">
                  Preferred Model Identifier
                </label>
                <input
                  id="prof-model"
                  type="text"
                  value={modelName}
                  onChange={(e) => setModelName(e.target.value)}
                  className="w-full rounded-lg border border-border-strong bg-surface px-3 py-2 text-sm text-ink"
                />
              </div>
            </div>

            <div>
              <label htmlFor="prof-ollama" className="mb-1 block text-xs font-medium text-ink-secondary">
                Local Ollama Endpoint (Server-Side Reference)
              </label>
              <input
                id="prof-ollama"
                type="url"
                value={ollamaUrl}
                onChange={(e) => setOllamaUrl(e.target.value)}
                className="w-full rounded-lg border border-border-strong bg-surface px-3 py-2 text-sm text-ink"
              />
            </div>

            <div className="flex items-center gap-3">
              <Button type="submit">Save Preferences (Session)</Button>
              {savedNotice && (
                <span className="inline-flex items-center gap-1 text-xs font-medium text-success">
                  <Check className="h-3.5 w-3.5" aria-hidden="true" /> Preferences updated
                </span>
              )}
            </div>
          </form>
        </Card>
      </div>
    </div>
  );
};
