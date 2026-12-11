import React from 'react';
import { BookOpen, Clock, Layers } from 'lucide-react';
import type { CourseDefinition } from '../../types/learning';
import { DifficultyBadge, ProvenanceBadge } from './Badge';
import { Button } from './Button';
import { Card } from './Card';
import { ProgressBar } from './ProgressBar';

export const CourseCard: React.FC<{
  course: CourseDefinition;
  progressPercent?: number;
  isEnrolled?: boolean;
  onViewCourse: (courseId: string) => void;
  onPrimaryAction?: (courseId: string) => void;
  primaryActionLabel?: string;
}> = ({
  course,
  progressPercent,
  isEnrolled = false,
  onViewCourse,
  onPrimaryAction,
  primaryActionLabel,
}) => {
  const totalLessons = course.modules.reduce(
    (sum, mod) => sum + mod.topics.reduce((tSum, top) => tSum + top.lessons.length, 0),
    0
  );

  return (
    <Card className="flex h-full flex-col justify-between transition-shadow hover:shadow-elevated">
      <div>
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <span className="text-xs font-semibold uppercase tracking-wide text-accent">
            {course.category}
          </span>
          <DifficultyBadge difficulty={course.difficulty} />
        </div>

        <h3 className="text-lg font-semibold leading-snug text-ink">{course.title}</h3>
        <p className="mt-2 line-clamp-3 text-sm text-ink-secondary">{course.description}</p>

        <div className="mt-4 flex flex-wrap items-center gap-3 text-xs text-ink-muted">
          <span className="inline-flex items-center gap-1">
            <Layers className="h-3.5 w-3.5" aria-hidden="true" />
            {course.modules.length} {course.modules.length === 1 ? 'module' : 'modules'}
          </span>
          <span className="inline-flex items-center gap-1">
            <BookOpen className="h-3.5 w-3.5" aria-hidden="true" />
            {totalLessons} {totalLessons === 1 ? 'lesson' : 'lessons'}
          </span>
          <span className="inline-flex items-center gap-1">
            <Clock className="h-3.5 w-3.5" aria-hidden="true" />
            ~{course.estimatedHours} hrs
          </span>
        </div>

        <div className="mt-3">
          <ProvenanceBadge tag={course.provenance} />
        </div>
      </div>

      <div className="mt-5 border-t border-border pt-4">
        {isEnrolled && progressPercent !== undefined && (
          <div className="mb-3">
            <ProgressBar value={progressPercent} size="sm" label="Progress" />
          </div>
        )}
        <div className="flex items-center gap-2">
          <Button
            variant={onPrimaryAction ? 'secondary' : 'primary'}
            size="sm"
            className="flex-1"
            onClick={() => onViewCourse(course.id)}
          >
            View Course
          </Button>
          {onPrimaryAction && (
            <Button
              variant="primary"
              size="sm"
              className="flex-1"
              onClick={() => onPrimaryAction(course.id)}
            >
              {primaryActionLabel ?? (isEnrolled ? 'Continue' : 'Enrol')}
            </Button>
          )}
        </div>
      </div>
    </Card>
  );
};
