import React from 'react';
import type { DifficultyLevel, LessonStatus, ProvenanceTag } from '../../types/learning';

type BadgeVariant =
  | 'neutral'
  | 'accent'
  | 'success'
  | 'warning'
  | 'danger'
  | 'flm';

const VARIANT_CLASSES: Record<BadgeVariant, string> = {
  neutral: 'bg-subtle text-ink-secondary border-border',
  accent: 'bg-accent-soft text-accent border-accent/20',
  success: 'bg-success-soft text-success border-success/20',
  warning: 'bg-warning-soft text-warning border-warning/25',
  danger: 'bg-danger-soft text-danger border-danger/25',
  flm: 'bg-indigo-50 text-indigo-700 border-indigo-200 dark:bg-indigo-950/60 dark:text-indigo-300 dark:border-indigo-800',
};

export const Badge: React.FC<{
  children: React.ReactNode;
  variant?: BadgeVariant;
  className?: string;
}> = ({ children, variant = 'neutral', className = '' }) => (
  <span
    className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium ${VARIANT_CLASSES[variant]} ${className}`}
  >
    {children}
  </span>
);

export const StatusBadge: React.FC<{ status: LessonStatus }> = ({ status }) => {
  if (status === 'completed') {
    return <Badge variant="success">Completed</Badge>;
  }
  if (status === 'in_progress') {
    return <Badge variant="warning">In Progress</Badge>;
  }
  return <Badge variant="neutral">Not Started</Badge>;
};

export const DifficultyBadge: React.FC<{ difficulty: DifficultyLevel }> = ({ difficulty }) => {
  const map: Record<DifficultyLevel, { label: string; variant: BadgeVariant }> = {
    beginner: { label: 'Beginner', variant: 'success' },
    intermediate: { label: 'Intermediate', variant: 'accent' },
    advanced: { label: 'Advanced', variant: 'warning' },
  };
  const cfg = map[difficulty];
  return <Badge variant={cfg.variant}>{cfg.label}</Badge>;
};

export const ProvenanceBadge: React.FC<{ tag: ProvenanceTag }> = ({ tag }) => {
  if (tag === 'flm_reference') {
    return <Badge variant="flm">FLM Reference Sample</Badge>;
  }
  if (tag === 'ai_preview') {
    return <Badge variant="warning">Mock AI Preview</Badge>;
  }
  return <Badge variant="neutral">Sample Frontend Content</Badge>;
};
