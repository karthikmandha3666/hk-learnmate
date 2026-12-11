import React, { useState } from 'react';
import {
  ArrowDown,
  ArrowUp,
  CheckCircle2,
  Plus,
  Trash2,
} from 'lucide-react';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Card, PageHeader } from '../components/ui/Card';
import { useAppState } from '../context/AppStateContext';

export const PlanReviewPage: React.FC = () => {
  const { draftPlan, updateDraftPlan, approveDraftPlanLocally } = useAppState();
  const [newModuleTitle, setNewModuleTitle] = useState('');
  const [newTopicTitleByModule, setNewTopicTitleByModule] = useState<Record<string, string>>({});

  const handleMoveModule = (index: number, direction: -1 | 1) => {
    const target = index + direction;
    if (target < 0 || target >= draftPlan.modules.length) return;
    updateDraftPlan((prev) => {
      const next = [...prev.modules];
      const current = next[index];
      const swapWith = next[target];
      if (!current || !swapWith) return prev;
      next[index] = swapWith;
      next[target] = current;
      return { ...prev, modules: next };
    });
  };

  const handleAddModule = (e: React.FormEvent) => {
    e.preventDefault();
    const title = newModuleTitle.trim();
    if (!title) return;
    updateDraftPlan((prev) => ({
      ...prev,
      modules: [
        ...prev.modules,
        {
          id: `pm-${Date.now()}`,
          orderIndex: prev.modules.length + 1,
          title,
          description: 'Added in Plan Review editor (frontend state).',
          durationHours: 6,
          topics: [
            {
              id: `pt-${Date.now()}`,
              title: `${title} Overview`,
              estimatedMinutes: 45,
              objectives: ['Understand core concepts and apply in practice'],
            },
          ],
        },
      ],
    }));
    setNewModuleTitle('');
  };

  const handleDeleteModule = (moduleId: string) => {
    updateDraftPlan((prev) => ({
      ...prev,
      modules: prev.modules.filter((m) => m.id !== moduleId),
    }));
  };

  const handleAddTopic = (moduleId: string) => {
    const title = (newTopicTitleByModule[moduleId] ?? '').trim();
    if (!title) return;
    updateDraftPlan((prev) => ({
      ...prev,
      modules: prev.modules.map((m) =>
        m.id === moduleId
          ? {
              ...m,
              topics: [
                ...m.topics,
                {
                  id: `pt-${Date.now()}`,
                  title,
                  estimatedMinutes: 40,
                  objectives: ['Apply topic concepts step by step'],
                },
              ],
            }
          : m
      ),
    }));
    setNewTopicTitleByModule((prev) => ({ ...prev, [moduleId]: '' }));
  };

  const handleDeleteTopic = (moduleId: string, topicId: string) => {
    updateDraftPlan((prev) => ({
      ...prev,
      modules: prev.modules.map((m) =>
        m.id === moduleId
          ? { ...m, topics: m.topics.filter((t) => t.id !== topicId) }
          : m
      ),
    }));
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Learning Plan Review"
        subtitle="Inspect, edit, add, delete, and reorder generated modules before backend approval."
        actions={
          <Button onClick={approveDraftPlanLocally}>
            <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
            Approve in Frontend Preview
          </Button>
        }
      />

      {/* Explicit Frontend Preview Banner */}
      <Card padding="sm" className="border-warning/30 bg-warning-soft/50">
        <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
          <div className="flex items-center gap-2">
            <Badge variant="warning">
              {draftPlan.status === 'locally_approved_preview'
                ? 'Locally Approved (Frontend Preview)'
                : 'Unsaved Draft (Frontend State)'}
            </Badge>
            <span className="text-ink-secondary">
              Changes exist only in browser memory and are not saved or published to a database yet.
            </span>
          </div>
          <span className="text-xs text-ink-muted">{draftPlan.updatedAt}</span>
        </div>
      </Card>

      {/* Plan Overview Editor */}
      <Card>
        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label htmlFor="plan-title" className="mb-1.5 block text-xs font-semibold uppercase text-ink-muted">
              Course Plan Title
            </label>
            <input
              id="plan-title"
              type="text"
              value={draftPlan.title}
              onChange={(e) =>
                updateDraftPlan((prev) => ({ ...prev, title: e.target.value }))
              }
              className="w-full rounded-lg border border-border-strong bg-surface px-3 py-2 text-sm font-medium text-ink"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label htmlFor="plan-weeks" className="mb-1.5 block text-xs font-semibold uppercase text-ink-muted">
                Total Weeks
              </label>
              <input
                id="plan-weeks"
                type="number"
                min={1}
                max={52}
                value={draftPlan.estimatedTotalWeeks}
                onChange={(e) =>
                  updateDraftPlan((prev) => ({
                    ...prev,
                    estimatedTotalWeeks: Number(e.target.value) || 1,
                  }))
                }
                className="w-full rounded-lg border border-border-strong bg-surface px-3 py-2 text-sm text-ink"
              />
            </div>
            <div>
              <label htmlFor="plan-daily" className="mb-1.5 block text-xs font-semibold uppercase text-ink-muted">
                Daily Hours
              </label>
              <input
                id="plan-daily"
                type="number"
                min={0.5}
                max={8}
                step={0.5}
                value={draftPlan.dailyStudyHours}
                onChange={(e) =>
                  updateDraftPlan((prev) => ({
                    ...prev,
                    dailyStudyHours: Number(e.target.value) || 1,
                  }))
                }
                className="w-full rounded-lg border border-border-strong bg-surface px-3 py-2 text-sm text-ink"
              />
            </div>
          </div>
        </div>

        <div className="mt-4">
          <label htmlFor="plan-summary" className="mb-1.5 block text-xs font-semibold uppercase text-ink-muted">
            Course Overview
          </label>
          <textarea
            id="plan-summary"
            rows={2}
            value={draftPlan.summary}
            onChange={(e) =>
              updateDraftPlan((prev) => ({ ...prev, summary: e.target.value }))
            }
            className="w-full rounded-lg border border-border-strong bg-surface p-2.5 text-sm text-ink"
          />
        </div>
      </Card>

      {/* Modules Editor */}
      <div className="space-y-4">
        {draftPlan.modules.map((mod, idx) => (
          <Card key={mod.id}>
            <div className="flex flex-col gap-3 border-b border-border pb-4 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex flex-1 flex-wrap items-center gap-2">
                <Badge variant="accent">Module {mod.orderIndex}</Badge>
                <input
                  type="text"
                  aria-label={`Module ${mod.orderIndex} title`}
                  value={mod.title}
                  onChange={(e) =>
                    updateDraftPlan((prev) => ({
                      ...prev,
                      modules: prev.modules.map((item) =>
                        item.id === mod.id ? { ...item, title: e.target.value } : item
                      ),
                    }))
                  }
                  className="min-w-[220px] flex-1 rounded-lg border border-border-strong bg-surface px-3 py-1.5 text-sm font-semibold text-ink"
                />
              </div>

              <div className="flex items-center gap-1.5">
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={() => handleMoveModule(idx, -1)}
                  disabled={idx === 0}
                  aria-label={`Move ${mod.title} up`}
                >
                  <ArrowUp className="h-3.5 w-3.5" />
                </Button>
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={() => handleMoveModule(idx, 1)}
                  disabled={idx === draftPlan.modules.length - 1}
                  aria-label={`Move ${mod.title} down`}
                >
                  <ArrowDown className="h-3.5 w-3.5" />
                </Button>
                <Button
                  variant="danger"
                  size="sm"
                  onClick={() => handleDeleteModule(mod.id)}
                  aria-label={`Remove ${mod.title}`}
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </Button>
              </div>
            </div>

            <div className="mt-4 space-y-2.5">
              {mod.topics.map((topic) => (
                <div
                  key={topic.id}
                  className="flex flex-col gap-2 rounded-lg border border-border bg-subtle/60 px-3.5 py-2.5 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div>
                    <p className="text-sm font-medium text-ink">{topic.title}</p>
                    <p className="text-xs text-ink-secondary">
                      Objectives: {topic.objectives.join('; ')} · {topic.estimatedMinutes} min
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleDeleteTopic(mod.id, topic.id)}
                    aria-label={`Delete topic ${topic.title}`}
                    className="self-start rounded p-1 text-ink-muted hover:bg-danger-soft hover:text-danger sm:self-center"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              ))}

              <div className="flex gap-2 pt-1">
                <input
                  type="text"
                  value={newTopicTitleByModule[mod.id] ?? ''}
                  onChange={(e) =>
                    setNewTopicTitleByModule((prev) => ({
                      ...prev,
                      [mod.id]: e.target.value,
                    }))
                  }
                  placeholder="Add topic / lesson title..."
                  className="flex-1 rounded-lg border border-border-strong bg-surface px-3 py-1.5 text-sm text-ink"
                />
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={() => handleAddTopic(mod.id)}
                >
                  <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                  Add Topic
                </Button>
              </div>
            </div>
          </Card>
        ))}

        {/* Add Module Form */}
        <Card>
          <form onSubmit={handleAddModule} className="flex flex-col gap-3 sm:flex-row">
            <input
              type="text"
              value={newModuleTitle}
              onChange={(e) => setNewModuleTitle(e.target.value)}
              placeholder="New module title (e.g., Deployment & Docker Basics)..."
              className="flex-1 rounded-lg border border-border-strong bg-surface px-3 py-2 text-sm text-ink"
            />
            <Button type="submit">
              <Plus className="h-4 w-4" aria-hidden="true" />
              Add Module
            </Button>
          </form>
        </Card>
      </div>
    </div>
  );
};
