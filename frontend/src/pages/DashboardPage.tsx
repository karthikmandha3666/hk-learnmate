import React from 'react';
import { ArrowRight, BookOpen, CheckCircle2, Clock, Sparkles } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Card, PageHeader } from '../components/ui/Card';
import { CourseCard } from '../components/ui/CourseCard';
import { ProgressBar } from '../components/ui/ProgressBar';
import { useAppState } from '../context/AppStateContext';

export const DashboardPage: React.FC = () => {
  const {
    user,
    courses,
    enrolments,
    activities,
    getCourseProgress,
    getCourseById,
    enrolInCourse,
  } = useAppState();
  const navigate = useNavigate();

  const enrolledCourses = enrolments
    .map((enr) => ({ enrolment: enr, course: getCourseById(enr.courseId) }))
    .filter((item): item is { enrolment: (typeof enrolments)[number]; course: NonNullable<typeof item.course> } =>
      Boolean(item.course)
    );

  const primaryEnrolled = enrolledCourses[0];
  const recommendedCourses = courses.filter(
    (c) => !enrolments.some((e) => e.courseId === c.id)
  );

  const totalCompletedLessons = enrolledCourses.reduce(
    (sum, item) => sum + item.enrolment.completedLessonIds.length,
    0
  );
  const overallAvgPercent =
    enrolledCourses.length > 0
      ? Math.round(
          enrolledCourses.reduce((sum, item) => sum + getCourseProgress(item.course.id).percentage, 0) /
            enrolledCourses.length
        )
      : 0;

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Welcome back, ${user?.name ?? 'Learner'}`}
        subtitle="Track active courses, resume lessons where you stopped, or design a new goal-based curriculum."
        actions={
          <>
            <Button variant="secondary" onClick={() => navigate('/library')}>
              Browse Course Library
            </Button>
            <Button onClick={() => navigate('/advisor')}>
              <Sparkles className="h-4 w-4" aria-hidden="true" />
              Create Learning Plan
            </Button>
          </>
        }
      />

      {/* Summary KPI Row */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card padding="sm">
          <div className="flex items-center justify-between text-xs font-medium text-ink-secondary">
            <span>Enrolled Courses</span>
            <BookOpen className="h-4 w-4 text-accent" aria-hidden="true" />
          </div>
          <p className="mt-2 text-2xl font-semibold text-ink">{enrolledCourses.length}</p>
          <p className="mt-1 text-xs text-ink-muted">Frontend preview enrolments</p>
        </Card>

        <Card padding="sm">
          <div className="flex items-center justify-between text-xs font-medium text-ink-secondary">
            <span>Completed Lessons</span>
            <CheckCircle2 className="h-4 w-4 text-success" aria-hidden="true" />
          </div>
          <p className="mt-2 text-2xl font-semibold text-ink">{totalCompletedLessons}</p>
          <p className="mt-1 text-xs text-ink-muted">Tracked in local UI session</p>
        </Card>

        <Card padding="sm">
          <div className="flex items-center justify-between text-xs font-medium text-ink-secondary">
            <span>Average Completion</span>
            <Sparkles className="h-4 w-4 text-accent" aria-hidden="true" />
          </div>
          <p className="mt-2 text-2xl font-semibold text-ink">{overallAvgPercent}%</p>
          <p className="mt-1 text-xs text-ink-muted">Across enrolled sample tracks</p>
        </Card>

        <Card padding="sm">
          <div className="flex items-center justify-between text-xs font-medium text-ink-secondary">
            <span>Daily Study Target</span>
            <Clock className="h-4 w-4 text-warning" aria-hidden="true" />
          </div>
          <p className="mt-2 text-2xl font-semibold text-ink">
            {user?.dailyStudyMinutesTarget ?? 90} min
          </p>
          <p className="mt-1 text-xs text-ink-muted">Configurable in Settings</p>
        </Card>
      </div>

      {/* Continue Learning + Recent Activity */}
      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <Badge variant="accent">Continue Learning</Badge>
              <h2 className="mt-2 text-lg font-semibold text-ink">
                {primaryEnrolled ? primaryEnrolled.course.title : 'Pick your first course'}
              </h2>
            </div>
            {primaryEnrolled && (
              <Button
                onClick={() => navigate(`/classroom/${primaryEnrolled.course.id}`)}
              >
                Resume Classroom
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Button>
            )}
          </div>

          {primaryEnrolled ? (
            <div className="mt-4 space-y-4">
              <p className="text-sm text-ink-secondary">{primaryEnrolled.course.description}</p>
              <ProgressBar
                value={getCourseProgress(primaryEnrolled.course.id).percentage}
                label={`${getCourseProgress(primaryEnrolled.course.id).completedLessons} of ${
                  getCourseProgress(primaryEnrolled.course.id).totalLessons
                } lessons completed`}
              />
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-subtle px-3.5 py-2.5 text-xs text-ink-secondary">
                <span>Last accessed: {primaryEnrolled.enrolment.lastAccessedAt}</span>
                <span>Source: {primaryEnrolled.course.sourceAttribution}</span>
              </div>
            </div>
          ) : (
            <div className="mt-4">
              <Button onClick={() => navigate('/library')}>Explore Course Library</Button>
            </div>
          )}
        </Card>

        <Card>
          <h2 className="text-base font-semibold text-ink">Recent Activity</h2>
          <p className="mt-0.5 text-xs text-ink-muted">Sample session timeline</p>
          <ul className="mt-4 space-y-3">
            {activities.slice(0, 4).map((act) => (
              <li key={act.id} className="border-b border-border pb-3 last:border-none last:pb-0">
                <p className="text-sm font-medium text-ink">{act.label}</p>
                <div className="mt-1 flex items-center justify-between text-xs text-ink-muted">
                  <span className="truncate">{act.courseTitle}</span>
                  <span className="shrink-0">{act.timestampLabel}</span>
                </div>
              </li>
            ))}
          </ul>
        </Card>
      </div>

      {/* Enrolled & Recommended Courses */}
      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold text-ink">Enrolled Courses</h2>
          <Button variant="ghost" size="sm" onClick={() => navigate('/my-learning')}>
            View all My Learning
          </Button>
        </div>
        <div className="grid gap-5 md:grid-cols-2">
          {enrolledCourses.map(({ course }) => {
            const prog = getCourseProgress(course.id);
            return (
              <CourseCard
                key={course.id}
                course={course}
                isEnrolled
                progressPercent={prog.percentage}
                onViewCourse={(id) => navigate(`/courses/${id}`)}
                onPrimaryAction={(id) => navigate(`/classroom/${id}`)}
                primaryActionLabel="Continue"
              />
            );
          })}
        </div>
      </section>

      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold text-ink">Recommended Sample Courses</h2>
          <Button variant="ghost" size="sm" onClick={() => navigate('/library')}>
            Open Course Library
          </Button>
        </div>
        <div className="grid gap-5 md:grid-cols-2">
          {recommendedCourses.map((course) => (
            <CourseCard
              key={course.id}
              course={course}
              onViewCourse={(id) => navigate(`/courses/${id}`)}
              onPrimaryAction={(id) => {
                enrolInCourse(id);
                navigate(`/classroom/${id}`);
              }}
              primaryActionLabel="Enrol & Open"
            />
          ))}
        </div>
      </section>
    </div>
  );
};
