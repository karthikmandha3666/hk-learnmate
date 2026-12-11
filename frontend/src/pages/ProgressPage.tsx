import React from 'react';
import { BarChart3, CheckCircle2, Code2, PlayCircle } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Card, PageHeader } from '../components/ui/Card';
import { ProgressBar } from '../components/ui/ProgressBar';
import { useAppState } from '../context/AppStateContext';

export const ProgressPage: React.FC = () => {
  const { enrolments, activities, getCourseById, getCourseProgress } = useAppState();
  const navigate = useNavigate();

  const enrolledDetails = enrolments
    .map((e) => ({ enrolment: e, course: getCourseById(e.courseId) }))
    .filter((x): x is { enrolment: (typeof enrolments)[number]; course: NonNullable<typeof x.course> } =>
      Boolean(x.course)
    );

  const completedLessons = enrolledDetails.reduce(
    (sum, item) => sum + item.enrolment.completedLessonIds.length,
    0
  );
  const totalLessons = enrolledDetails.reduce(
    (sum, item) => sum + getCourseProgress(item.course.id).totalLessons,
    0
  );
  const videosWatched = enrolledDetails.reduce(
    (sum, item) => sum + item.enrolment.watchedVideoIds.length,
    0
  );
  const practicesCompleted = enrolledDetails.reduce(
    (sum, item) => sum + item.enrolment.completedPracticeIds.length,
    0
  );
  const overallPercent =
    totalLessons > 0 ? Math.round((completedLessons / totalLessons) * 100) : 0;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Progress & Learning Analytics"
        subtitle="Computed live from your active classroom interactions in frontend state."
        actions={<Badge variant="warning">Session State Metrics (Sample Data)</Badge>}
      />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card padding="sm">
          <div className="flex items-center justify-between text-xs font-medium text-ink-secondary">
            <span>Overall Completion</span>
            <BarChart3 className="h-4 w-4 text-accent" aria-hidden="true" />
          </div>
          <p className="mt-2 text-2xl font-semibold text-ink">{overallPercent}%</p>
          <p className="mt-1 text-xs text-ink-muted">
            {completedLessons} / {totalLessons} enrolled lessons
          </p>
        </Card>

        <Card padding="sm">
          <div className="flex items-center justify-between text-xs font-medium text-ink-secondary">
            <span>Lessons Completed</span>
            <CheckCircle2 className="h-4 w-4 text-success" aria-hidden="true" />
          </div>
          <p className="mt-2 text-2xl font-semibold text-ink">{completedLessons}</p>
          <p className="mt-1 text-xs text-ink-muted">Marked complete in classroom</p>
        </Card>

        <Card padding="sm">
          <div className="flex items-center justify-between text-xs font-medium text-ink-secondary">
            <span>Videos Watched</span>
            <PlayCircle className="h-4 w-4 text-accent" aria-hidden="true" />
          </div>
          <p className="mt-2 text-2xl font-semibold text-ink">{videosWatched}</p>
          <p className="mt-1 text-xs text-ink-muted">Placeholder watch flags</p>
        </Card>

        <Card padding="sm">
          <div className="flex items-center justify-between text-xs font-medium text-ink-secondary">
            <span>Practices Done</span>
            <Code2 className="h-4 w-4 text-warning" aria-hidden="true" />
          </div>
          <p className="mt-2 text-2xl font-semibold text-ink">{practicesCompleted}</p>
          <p className="mt-1 text-xs text-ink-muted">Hands-on coding tasks</p>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="space-y-4 lg:col-span-2">
          <h2 className="text-base font-semibold text-ink">Course-by-Course Breakdown</h2>
          {enrolledDetails.map(({ course, enrolment }) => {
            const prog = getCourseProgress(course.id);
            return (
              <div key={course.id} className="rounded-xl border border-border bg-subtle/40 p-4">
                <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h3 className="text-sm font-semibold text-ink">{course.title}</h3>
                    <p className="text-xs text-ink-muted">
                      Last accessed: {enrolment.lastAccessedAt} · {enrolment.completedPracticeIds.length}{' '}
                      practices · {enrolment.watchedVideoIds.length} videos watched
                    </p>
                  </div>
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() => navigate(`/classroom/${course.id}`)}
                  >
                    Open Classroom
                  </Button>
                </div>
                <ProgressBar
                  value={prog.percentage}
                  label={`${prog.completedLessons} of ${prog.totalLessons} lessons`}
                />
              </div>
            );
          })}
        </Card>

        <Card>
          <h2 className="text-base font-semibold text-ink">Learning Activity History</h2>
          <ul className="mt-4 space-y-3">
            {activities.map((act) => (
              <li key={act.id} className="border-b border-border pb-3 last:border-none last:pb-0">
                <p className="text-sm text-ink">{act.label}</p>
                <p className="mt-1 text-xs text-ink-muted">
                  {act.courseTitle} · {act.timestampLabel}
                </p>
              </li>
            ))}
          </ul>
        </Card>
      </div>
    </div>
  );
};
