import React, { useMemo, useState } from 'react';
import { Compass } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { Button } from '../components/ui/Button';
import { PageHeader } from '../components/ui/Card';
import { CourseCard } from '../components/ui/CourseCard';
import { EmptyState } from '../components/ui/Feedback';
import { useAppState } from '../context/AppStateContext';

type EnrolmentFilter = 'all' | 'in_progress' | 'not_started' | 'completed';

export const MyLearningPage: React.FC = () => {
  const { enrolments, getCourseById, getCourseProgress } = useAppState();
  const navigate = useNavigate();
  const [filter, setFilter] = useState<EnrolmentFilter>('all');

  const enrolledItems = useMemo(() => {
    return enrolments
      .map((enrolment) => {
        const course = getCourseById(enrolment.courseId);
        if (!course) return null;
        const progress = getCourseProgress(course.id);
        const derivedState: Exclude<EnrolmentFilter, 'all'> =
          progress.percentage >= 100
            ? 'completed'
            : progress.completedLessons > 0 || enrolment.inProgressLessonIds.length > 0
            ? 'in_progress'
            : 'not_started';
        return { enrolment, course, progress, derivedState };
      })
      .filter((item): item is NonNullable<typeof item> => Boolean(item));
  }, [enrolments, getCourseById, getCourseProgress]);

  const visibleItems = useMemo(
    () =>
      filter === 'all'
        ? enrolledItems
        : enrolledItems.filter((item) => item.derivedState === filter),
    [enrolledItems, filter]
  );

  const filterTabs: { id: EnrolmentFilter; label: string }[] = [
    { id: 'all', label: `All (${enrolledItems.length})` },
    {
      id: 'in_progress',
      label: `In Progress (${enrolledItems.filter((i) => i.derivedState === 'in_progress').length})`,
    },
    {
      id: 'not_started',
      label: `Not Started (${enrolledItems.filter((i) => i.derivedState === 'not_started').length})`,
    },
    {
      id: 'completed',
      label: `Completed (${enrolledItems.filter((i) => i.derivedState === 'completed').length})`,
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="My Learning"
        subtitle="Manage your enrolled courses, inspect completed lessons, and jump directly back into the classroom."
        actions={
          <Button variant="secondary" onClick={() => navigate('/library')}>
            Browse More Courses
          </Button>
        }
      />

      <div className="flex flex-wrap gap-2" role="tablist" aria-label="Course enrolment status filter">
        {filterTabs.map((tab) => (
          <button
            key={tab.id}
            type="button"
            role="tab"
            aria-selected={filter === tab.id}
            onClick={() => setFilter(tab.id)}
            className={`rounded-lg border px-3.5 py-2 text-sm font-medium transition-colors ${
              filter === tab.id
                ? 'border-accent bg-accent-soft text-accent'
                : 'border-border bg-surface text-ink-secondary hover:bg-subtle hover:text-ink'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {visibleItems.length === 0 ? (
        <EmptyState
          icon={<Compass className="h-6 w-6" />}
          title="No enrolled courses in this view"
          description="Enroll in a sample course from the Course Library or create a personalised plan with the AI Learning Advisor."
          action={<Button onClick={() => navigate('/library')}>Browse Course Library</Button>}
        />
      ) : (
        <div className="grid gap-5 md:grid-cols-2">
          {visibleItems.map(({ enrolment, course, progress }) => (
            <div key={enrolment.id} className="space-y-2">
              <CourseCard
                course={course}
                isEnrolled
                progressPercent={progress.percentage}
                onViewCourse={(id) => navigate(`/courses/${id}`)}
                onPrimaryAction={(id) => navigate(`/classroom/${id}`)}
                primaryActionLabel="Continue Learning"
              />
              <div className="flex items-center justify-between px-1 text-xs text-ink-muted">
                <span>
                  {progress.completedLessons} / {progress.totalLessons} lessons done
                </span>
                <span>Last accessed: {enrolment.lastAccessedAt}</span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
