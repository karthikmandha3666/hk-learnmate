import React, { useState } from 'react';
import { ArrowRight, Send, Sparkles } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Card, PageHeader } from '../components/ui/Card';
import { useAppState } from '../context/AppStateContext';
import type { DifficultyLevel } from '../types/learning';

const EXAMPLE_GOALS = [
  'I want to learn Python from beginner to advanced.',
  'I want to become a DevOps engineer with Docker and CI/CD.',
  'I want to master Playwright automation testing in 6 weeks.',
];

export const AdvisorPage: React.FC = () => {
  const { advisorHistory, draftPlan, sendAdvisorGoal, isLoading } = useAppState();
  const navigate = useNavigate();

  const [goal, setGoal] = useState(
    'I want to learn Python from beginner to advanced.'
  );
  const [currentLevel, setCurrentLevel] = useState<DifficultyLevel>('beginner');
  const [dailyHours, setDailyHours] = useState(2);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await sendAdvisorGoal({ goal, currentLevel, dailyHours });
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI Learning Advisor"
        subtitle="Describe your learning objective, baseline skill level, and study schedule to preview a tailored curriculum."
        actions={
          <Button variant="secondary" onClick={() => navigate('/plan-review')}>
            Open Plan Review
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Button>
        }
      />

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Conversation + Goal Input */}
        <div className="space-y-5 lg:col-span-7">
          <Card>
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-semibold text-ink">Goal Consultation</h2>
              <Badge variant="warning">Mock AI Preview — Frontend State Only</Badge>
            </div>

            <div className="mb-4 max-h-80 space-y-3 overflow-y-auto rounded-lg bg-subtle p-4">
              {advisorHistory.map((turn) => (
                <div
                  key={turn.id}
                  className={`rounded-xl p-3.5 text-sm ${
                    turn.role === 'user'
                      ? 'ml-6 bg-accent text-white'
                      : 'mr-6 border border-border bg-surface text-ink'
                  }`}
                >
                  <div className="mb-1 flex items-center justify-between text-xs opacity-80">
                    <span className="font-semibold">
                      {turn.role === 'user' ? 'You' : 'HK LearnMate Advisor'}
                    </span>
                    <span>{turn.createdAt}</span>
                  </div>
                  <p className="leading-relaxed">{turn.content}</p>
                </div>
              ))}
            </div>

            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label htmlFor="advisor-goal" className="mb-1.5 block text-sm font-medium text-ink">
                  What do you want to learn?
                </label>
                <textarea
                  id="advisor-goal"
                  rows={3}
                  value={goal}
                  onChange={(e) => setGoal(e.target.value)}
                  placeholder="Describe your goal, background, and target outcome..."
                  className="w-full rounded-lg border border-border-strong bg-surface p-3 text-sm text-ink"
                />
                <div className="mt-2 flex flex-wrap gap-2">
                  {EXAMPLE_GOALS.map((preset) => (
                    <button
                      key={preset}
                      type="button"
                      onClick={() => setGoal(preset)}
                      className="rounded-full border border-border bg-subtle px-3 py-1 text-xs text-ink-secondary hover:border-accent hover:text-accent"
                    >
                      {preset}
                    </button>
                  ))}
                </div>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label htmlFor="advisor-level" className="mb-1.5 block text-xs font-medium text-ink-secondary">
                    Current Skill Level
                  </label>
                  <select
                    id="advisor-level"
                    value={currentLevel}
                    onChange={(e) => setCurrentLevel(e.target.value as DifficultyLevel)}
                    className="w-full rounded-lg border border-border-strong bg-surface px-3 py-2 text-sm text-ink"
                  >
                    <option value="beginner">Beginner (New / Basics)</option>
                    <option value="intermediate">Intermediate (Some coding)</option>
                    <option value="advanced">Advanced (Production experience)</option>
                  </select>
                </div>

                <div>
                  <label htmlFor="advisor-hours" className="mb-1.5 block text-xs font-medium text-ink-secondary">
                    Daily Study Time (hours/day)
                  </label>
                  <input
                    id="advisor-hours"
                    type="number"
                    min={0.5}
                    max={8}
                    step={0.5}
                    value={dailyHours}
                    onChange={(e) => setDailyHours(Number(e.target.value) || 1)}
                    className="w-full rounded-lg border border-border-strong bg-surface px-3 py-2 text-sm text-ink"
                  />
                </div>
              </div>

              <Button type="submit" isLoading={isLoading} size="lg" className="w-full">
                <Send className="h-4 w-4" aria-hidden="true" />
                Generate Mock Learning Plan
              </Button>
            </form>
          </Card>
        </div>

        {/* Generated Plan Preview Card */}
        <div className="lg:col-span-5">
          <Card className="sticky top-20">
            <div className="flex items-start justify-between gap-2">
              <div>
                <Badge variant="warning">Mock AI-Generated Plan</Badge>
                <h2 className="mt-2 text-lg font-semibold text-ink">{draftPlan.title}</h2>
              </div>
              <Sparkles className="h-5 w-5 shrink-0 text-accent" aria-hidden="true" />
            </div>

            <p className="mt-2 text-sm text-ink-secondary">{draftPlan.summary}</p>

            <div className="mt-4 grid grid-cols-2 gap-3 rounded-lg bg-subtle p-3 text-xs">
              <div>
                <span className="text-ink-muted">Estimated Pace</span>
                <p className="font-semibold text-ink">{draftPlan.estimatedTotalWeeks} weeks</p>
              </div>
              <div>
                <span className="text-ink-muted">Modules Proposed</span>
                <p className="font-semibold text-ink">{draftPlan.modules.length} modules</p>
              </div>
            </div>

            <div className="mt-4">
              <h3 className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
                Prerequisites Identified
              </h3>
              <ul className="mt-2 space-y-1 text-sm text-ink-secondary">
                {draftPlan.prerequisitesIdentified.map((req, idx) => (
                  <li key={idx}>• {req}</li>
                ))}
              </ul>
            </div>

            <div className="mt-4 space-y-2">
              <h3 className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
                Proposed Module Sequence
              </h3>
              {draftPlan.modules.map((mod) => (
                <div
                  key={mod.id}
                  className="rounded-lg border border-border bg-subtle/50 px-3 py-2 text-sm"
                >
                  <div className="flex items-center justify-between font-medium text-ink">
                    <span>
                      {mod.orderIndex}. {mod.title}
                    </span>
                    <span className="text-xs text-ink-muted">{mod.durationHours}h</span>
                  </div>
                  <p className="mt-0.5 text-xs text-ink-secondary">
                    {mod.topics.length} {mod.topics.length === 1 ? 'topic' : 'topics'}
                  </p>
                </div>
              ))}
            </div>

            <div className="mt-5">
              <Button className="w-full" onClick={() => navigate('/plan-review')}>
                Review & Customize Plan
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Button>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
};
