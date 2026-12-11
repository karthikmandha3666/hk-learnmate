import React, { useState } from 'react';
import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Clock,
  Layers,
} from 'lucide-react';
import { useNavigate, useParams } from 'react-router-dom';
import { Badge, DifficultyBadge, ProvenanceBadge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { EmptyState } from '../components/ui/Feedback';
import { ProgressBar } from '../components/ui/ProgressBar';
import { useAppState } from '../context/AppStateContext';

export const CourseDetailsPage: React.FC = () => {
  const { courseId } = useParams<{ courseId: string }>();
  const {
    courses,
    getCourseById,
    getEnrolmentForCourse,
    getCourseProgress,
    enrolInCourse,
  } = useAppState();
  const navigate = useNavigate();

  const course = courseId ? getCourseById(courseId) : courses[0];
  const [expandedModules, setExpandedModules] = useState<Record<string, boolean>>({});

  if (!course) {
    return (
      <EmptyState
        title="Course not found"
        description="The requested course ID could not be located in the sample library."
        action={<Button onClick={() => navigate('/library')}>Back to Course Library</Button>}
      />
    );
  }

  const enrolment = getEnrolmentForCourse(course.id);
  const progress = getCourseProgress(course.id);

  const toggleModule = (modId: string) => {
    setExpandedModules((prev) => ({
      ...prev,
      [modId]: !(prev[modId] ?? true),
    }));
  };

  const handleEnrolOrOpen = () => {
    if (!enrolment) {
      enrolInCourse(course.id);
    }
    navigate(`/classroom/${course.id}`);
  };

  return (
    <div className="space-y-6">
      <button
        type="button"
        onClick={() => navigate('/library')}
        className="inline-flex items-center gap-1.5 text-sm font-medium text-ink-secondary hover:text-ink"
      >
        <ArrowLeft className="h-4 w-4" aria-hidden="true" />
        Back to Course Library
      </button>

      {/* Course Overview Banner */}
      <Card padding="lg">
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="space-y-3 lg:col-span-2">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="accent">{course.category}</Badge>
              <DifficultyBadge difficulty={course.difficulty} />
              <ProvenanceBadge tag={course.provenance} />
              <Badge variant="neutral">v{course.version}</Badge>
            </div>

            <h1 className="text-2xl font-semibold tracking-tight text-ink sm:text-3xl">
              {course.title}
            </h1>
            <p className="text-sm leading-relaxed text-ink-secondary">{course.description}</p>
            <p className="text-xs text-ink-muted">Source Attribution: {course.sourceAttribution}</p>
          </div>

          <div className="flex flex-col justify-between rounded-xl border border-border bg-subtle/60 p-4">
            <div className="space-y-2.5 text-sm">
              <div className="flex items-center justify-between">
                <span className="inline-flex items-center gap-1.5 text-ink-secondary">
                  <Layers className="h-4 w-4" aria-hidden="true" /> Modules
                </span>
                <span className="font-semibold text-ink">{course.modules.length}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="inline-flex items-center gap-1.5 text-ink-secondary">
                  <BookOpen className="h-4 w-4" aria-hidden="true" /> Lessons
                </span>
                <span className="font-semibold text-ink">{progress.totalLessons}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="inline-flex items-center gap-1.5 text-ink-secondary">
                  <Clock className="h-4 w-4" aria-hidden="true" /> Duration
                </span>
                <span className="font-semibold text-ink">~{course.estimatedHours} hours</span>
              </div>
            </div>

            {enrolment && (
              <div className="mt-4">
                <ProgressBar value={progress.percentage} size="sm" label="Your progress" />
              </div>
            )}

            <Button size="lg" className="mt-5 w-full" onClick={handleEnrolOrOpen}>
              {enrolment ? 'Continue in Classroom' : 'Enrol in Sample Course'}
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Button>
          </div>
        </div>
      </Card>

      {/* Outcomes & Prerequisites */}
      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <h2 className="text-base font-semibold text-ink">Learning Outcomes</h2>
          <ul className="mt-3 space-y-2 text-sm text-ink-secondary">
            {course.learningOutcomes.map((outcome, i) => (
              <li key={i} className="flex items-start gap-2">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-success" aria-hidden="true" />
                <span>{outcome}</span>
              </li>
            ))}
          </ul>
        </Card>

        <Card>
          <h2 className="text-base font-semibold text-ink">Prerequisites</h2>
          <ul className="mt-3 space-y-2 text-sm text-ink-secondary">
            {course.prerequisites.map((req, i) => (
              <li key={i} className="flex items-start gap-2">
                <span className="font-semibold text-accent">•</span>
                <span>{req}</span>
              </li>
            ))}
          </ul>
        </Card>
      </div>

      {/* Expandable Curriculum */}
      <Card>
        <h2 className="text-lg font-semibold text-ink">Course Curriculum</h2>
        <p className="mt-0.5 text-sm text-ink-secondary">
          Expand modules below to inspect topics and lessons before entering the classroom.
        </p>

        <div className="mt-4 space-y-3">
          {course.modules.map((mod) => {
            const isOpen = expandedModules[mod.id] ?? true;
            return (
              <div key={mod.id} className="overflow-hidden rounded-xl border border-border">
                <button
                  type="button"
                  onClick={() => toggleModule(mod.id)}
                  aria-expanded={isOpen}
                  className="flex w-full items-center justify-between bg-subtle/60 px-4 py-3 text-left hover:bg-subtle"
                >
                  <div>
                    <p className="text-sm font-semibold text-ink">
                      Module {mod.orderIndex}: {mod.title}
                    </p>
                    <p className="text-xs text-ink-secondary">{mod.description}</p>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="text-xs text-ink-muted">~{mod.estimatedHours}h</span>
                    {isOpen ? (
                      <ChevronDown className="h-4 w-4 text-ink-secondary" />
                    ) : (
                      <ChevronRight className="h-4 w-4 text-ink-secondary" />
                    )}
                  </div>
                </button>

                {isOpen && (
                  <div className="divide-y divide-border bg-surface px-4 py-2">
                    {mod.topics.map((topic) => (
                      <div key={topic.id} className="py-3">
                        <p className="text-xs font-semibold uppercase tracking-wide text-accent">
                          Topic: {topic.title}
                        </p>
                        <ul className="mt-2 space-y-1.5">
                          {topic.lessons.map((lesson) => (
                            <li
                              key={lesson.id}
                              className="flex items-center justify-between text-sm text-ink-secondary"
                            >
                              <span>
                                {lesson.orderIndex}. {lesson.title}
                              </span>
                              <span className="text-xs text-ink-muted">
                                {lesson.estimatedMinutes} min
                              </span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </Card>
    </div>
  );
};
