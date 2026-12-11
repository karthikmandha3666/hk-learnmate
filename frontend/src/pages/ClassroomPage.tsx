import React, { useEffect, useMemo, useState } from 'react';
import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Code2,
  ExternalLink,
  FileText,
  HelpCircle,
  PlayCircle,
  Send,
  Sparkles,
} from 'lucide-react';
import { useNavigate, useParams } from 'react-router-dom';
import { Badge, ProvenanceBadge, StatusBadge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { EmptyState } from '../components/ui/Feedback';
import { ProgressBar } from '../components/ui/ProgressBar';
import { useAppState } from '../context/AppStateContext';
import { learningService } from '../services/learningService';
import type { TutorMessage } from '../types/learning';

type RightPanelTab = 'tutor' | 'notes' | 'resources';

export const ClassroomPage: React.FC = () => {
  const { courseId } = useParams<{ courseId: string }>();
  const navigate = useNavigate();
  const {
    courses,
    user,
    getCourseById,
    getEnrolmentForCourse,
    getCourseProgress,
    getLessonStatus,
    getAllLessonsFlat,
    enrolInCourse,
    setLessonStatus,
    toggleVideoWatched,
    togglePracticeComplete,
    saveNote,
  } = useAppState();

  const course = (courseId ? getCourseById(courseId) : undefined) ?? courses[0];
  const allLessons = useMemo(() => (course ? getAllLessonsFlat(course) : []), [course, getAllLessonsFlat]);
  const enrolment = course ? getEnrolmentForCourse(course.id) : undefined;

  const [selectedLessonId, setSelectedLessonId] = useState<string>('');
  const [expandedModules, setExpandedModules] = useState<Record<string, boolean>>({});
  const [showHint, setShowHint] = useState(false);
  const [practiceCode, setPracticeCode] = useState('');
  const [rightTab, setRightTab] = useState<RightPanelTab>('tutor');

  // Right-panel AI Tutor mock state
  const [tutorQuestion, setTutorQuestion] = useState('');
  const [tutorBusy, setTutorBusy] = useState(false);
  const [tutorMessages, setTutorMessages] = useState<TutorMessage[]>([]);

  // Right-panel quick note state
  const [noteTitle, setNoteTitle] = useState('');
  const [noteBody, setNoteBody] = useState('');
  const [noteSavedFeedback, setNoteSavedFeedback] = useState<string | null>(null);

  useEffect(() => {
    if (!course) return;
    if (!enrolment) {
      enrolInCourse(course.id);
    }
    const preferredLessonId =
      enrolment?.lastLessonId && allLessons.some((l) => l.id === enrolment.lastLessonId)
        ? enrolment.lastLessonId
        : allLessons[0]?.id ?? '';
    setSelectedLessonId(preferredLessonId);
  }, [course, enrolment, allLessons, enrolInCourse]);

  const activeIndex = allLessons.findIndex((l) => l.id === selectedLessonId);
  const activeLesson = activeIndex >= 0 ? allLessons[activeIndex] : allLessons[0];

  useEffect(() => {
    if (!activeLesson) return;
    setPracticeCode(activeLesson.practiceActivity.starterCode);
    setShowHint(false);
    setNoteTitle(`${activeLesson.title} — Study Notes`);
    setNoteSavedFeedback(null);
  }, [activeLesson?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!course || !activeLesson) {
    return (
      <EmptyState
        title="Classroom unavailable"
        description="Select an enrolled course from the Course Library to enter the classroom."
        action={<Button onClick={() => navigate('/library')}>Go to Course Library</Button>}
      />
    );
  }

  const courseProgress = getCourseProgress(course.id);
  const lessonStatus = getLessonStatus(course.id, activeLesson.id);
  const isVideoWatched = Boolean(
    enrolment?.watchedVideoIds.includes(activeLesson.videoResource.id)
  );
  const isPracticeDone = Boolean(enrolment?.completedPracticeIds.includes(activeLesson.id));

  const prevLesson = activeIndex > 0 ? allLessons[activeIndex - 1] : undefined;
  const nextLesson =
    activeIndex >= 0 && activeIndex < allLessons.length - 1
      ? allLessons[activeIndex + 1]
      : undefined;

  const handleSelectLesson = (lessonId: string) => {
    setSelectedLessonId(lessonId);
    if (getLessonStatus(course.id, lessonId) === 'not_started') {
      setLessonStatus(course.id, lessonId, 'in_progress');
    }
  };

  const handleAskTutor = async (promptOverride?: string) => {
    const q = (promptOverride ?? tutorQuestion).trim();
    if (!q || tutorBusy) return;
    setTutorMessages((prev) => [
      ...prev,
      {
        id: `u-${Date.now()}`,
        role: 'user',
        content: q,
        timestampLabel: 'Now',
        isMockPreview: false,
      },
    ]);
    if (!promptOverride) setTutorQuestion('');
    setTutorBusy(true);
    try {
      const reply = await learningService.askTutor({
        lessonId: activeLesson.id,
        lessonTitle: activeLesson.title,
        question: q,
        preferredMode: user?.preferredAiMode ?? 'local_ollama',
      });
      setTutorMessages((prev) => [...prev, reply]);
    } finally {
      setTutorBusy(false);
    }
  };

  const handleSaveQuickNote = (e: React.FormEvent) => {
    e.preventDefault();
    if (!noteBody.trim()) return;
    saveNote({
      courseId: course.id,
      lessonId: activeLesson.id,
      title: noteTitle.trim() || activeLesson.title,
      content: noteBody.trim(),
      tags: ['classroom', course.category.toLowerCase().replace(/\s+/g, '-')],
    });
    setNoteBody('');
    setNoteSavedFeedback('Saved to Notes (browser state).');
  };

  return (
    <div className="space-y-4">
      {/* Classroom Header Strip */}
      <div className="flex flex-col gap-3 rounded-xl border border-border bg-surface p-4 shadow-card sm:flex-row sm:items-center sm:justify-between">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="accent">Learning Classroom</Badge>
            <ProvenanceBadge tag={activeLesson.provenance} />
            <StatusBadge status={lessonStatus} />
          </div>
          <h1 className="mt-1.5 truncate text-lg font-semibold text-ink">{course.title}</h1>
        </div>
        <div className="w-full sm:w-64">
          <ProgressBar
            value={courseProgress.percentage}
            size="sm"
            label={`${courseProgress.completedLessons}/${courseProgress.totalLessons} lessons complete`}
          />
        </div>
      </div>

      {/* Three-Column Desktop Layout (responsive stack on tablet/mobile) */}
      <div className="grid gap-5 xl:grid-cols-12">
        {/* LEFT COLUMN: Course Curriculum Navigation */}
        <aside
          aria-label="Course curriculum navigation"
          className="space-y-3 xl:col-span-3"
        >
          <Card padding="sm" className="xl:sticky xl:top-20 xl:max-h-[calc(100vh-6.5rem)] xl:overflow-y-auto">
            <h2 className="px-1 text-sm font-semibold text-ink">Curriculum</h2>
            <p className="px-1 text-xs text-ink-muted">Select a module and lesson</p>

            <div className="mt-3 space-y-2">
              {course.modules.map((mod) => {
                const isOpen = expandedModules[mod.id] ?? true;
                return (
                  <div key={mod.id} className="rounded-lg border border-border">
                    <button
                      type="button"
                      onClick={() =>
                        setExpandedModules((prev) => ({
                          ...prev,
                          [mod.id]: !isOpen,
                        }))
                      }
                      className="flex w-full items-center justify-between bg-subtle/60 px-3 py-2 text-left text-xs font-semibold text-ink"
                    >
                      <span className="truncate">
                        M{mod.orderIndex}: {mod.title}
                      </span>
                      {isOpen ? (
                        <ChevronDown className="h-3.5 w-3.5 shrink-0" />
                      ) : (
                        <ChevronRight className="h-3.5 w-3.5 shrink-0" />
                      )}
                    </button>

                    {isOpen && (
                      <div className="space-y-1 p-1.5">
                        {mod.topics.flatMap((top) => top.lessons).map((lesson) => {
                          const st = getLessonStatus(course.id, lesson.id);
                          const isSelected = lesson.id === activeLesson.id;
                          return (
                            <button
                              key={lesson.id}
                              type="button"
                              onClick={() => handleSelectLesson(lesson.id)}
                              className={`flex w-full items-start gap-2 rounded-md px-2.5 py-2 text-left text-xs transition-colors ${
                                isSelected
                                  ? 'bg-accent-soft font-semibold text-accent'
                                  : 'text-ink-secondary hover:bg-subtle hover:text-ink'
                              }`}
                            >
                              <CheckCircle2
                                className={`mt-0.5 h-3.5 w-3.5 shrink-0 ${
                                  st === 'completed'
                                    ? 'text-success'
                                    : st === 'in_progress'
                                    ? 'text-warning'
                                    : 'text-ink-muted/40'
                                }`}
                                aria-hidden="true"
                              />
                              <span className="line-clamp-2">{lesson.title}</span>
                            </button>
                          );
                        })}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </Card>
        </aside>

        {/* CENTRE COLUMN: Active Lesson Teaching Content */}
        <section aria-label="Lesson teaching workspace" className="space-y-5 xl:col-span-6">
          <Card>
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-ink-muted">
              <span>Lesson {activeLesson.orderIndex} · ~{activeLesson.estimatedMinutes} min</span>
              <span>Sample teaching material (clearly distinguished from backend/published data)</span>
            </div>
            <h2 className="mt-2 text-2xl font-semibold text-ink">{activeLesson.title}</h2>

            {/* Objectives */}
            <div className="mt-4 rounded-xl border border-border bg-subtle/50 p-4">
              <h3 className="text-sm font-semibold text-ink">Learning Objectives</h3>
              <ul className="mt-2 space-y-1 text-sm text-ink-secondary">
                {activeLesson.learningObjectives.map((obj, idx) => (
                  <li key={idx}>• {obj}</li>
                ))}
              </ul>
            </div>

            {/* Concept Explanation */}
            <div className="mt-5 space-y-3">
              <h3 className="flex items-center gap-2 text-base font-semibold text-ink">
                <BookOpen className="h-4 w-4 text-accent" aria-hidden="true" />
                Concept Explanation
              </h3>
              {activeLesson.explanationParagraphs.map((para, idx) => (
                <p key={idx} className="text-sm leading-relaxed text-ink-secondary">
                  {para}
                </p>
              ))}
              <div className="rounded-lg border border-border bg-surface p-3.5">
                <p className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
                  Step-by-Step Teaching
                </p>
                <ol className="mt-2 list-decimal space-y-1 pl-4 text-sm text-ink-secondary">
                  {activeLesson.stepByStepPoints.map((pt, idx) => (
                    <li key={idx}>{pt}</li>
                  ))}
                </ol>
              </div>
              <div className="rounded-lg border border-accent/20 bg-accent-soft/50 p-3.5 text-sm text-ink-secondary">
                <span className="font-semibold text-ink">Real-World Context: </span>
                {activeLesson.realWorldExample}
              </div>
            </div>

            {/* Code Example */}
            {activeLesson.codeExample && (
              <div className="mt-6 space-y-3">
                <h3 className="flex items-center gap-2 text-base font-semibold text-ink">
                  <Code2 className="h-4 w-4 text-accent" aria-hidden="true" />
                  Code Example: {activeLesson.codeExample.title}
                </h3>
                <pre className="overflow-x-auto rounded-xl bg-slate-900 p-4 font-mono text-xs leading-relaxed text-slate-100">
                  <code>{activeLesson.codeExample.code}</code>
                </pre>
                <div className="rounded-lg border border-border bg-subtle/60 p-3 text-xs">
                  <p className="font-semibold text-ink">Expected Output</p>
                  <pre className="mt-1 whitespace-pre-wrap font-mono text-ink-secondary">
                    {activeLesson.codeExample.expectedOutput}
                  </pre>
                </div>
                <ul className="space-y-1 text-xs text-ink-secondary">
                  {activeLesson.codeExample.lineNotes.map((note, i) => (
                    <li key={i}>• {note}</li>
                  ))}
                </ul>
              </div>
            )}

            {/* Video Lesson Placeholder */}
            <div className="mt-6 rounded-xl border border-border bg-subtle/40 p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <PlayCircle className="h-5 w-5 text-accent" aria-hidden="true" />
                  <h3 className="text-sm font-semibold text-ink">
                    Video Lesson Placeholder (Phase 8 YouTube IFrame)
                  </h3>
                </div>
                <Badge variant={isVideoWatched ? 'success' : 'neutral'}>
                  {isVideoWatched ? 'Watched' : 'Unwatched'}
                </Badge>
              </div>

              <div className="mt-3 flex flex-col items-center justify-center rounded-lg border border-dashed border-border-strong bg-surface px-4 py-8 text-center">
                <PlayCircle className="h-9 w-9 text-accent" aria-hidden="true" />
                <p className="mt-2 text-sm font-semibold text-ink">
                  {activeLesson.videoResource.title}
                </p>
                <p className="mt-1 text-xs text-ink-secondary">
                  {activeLesson.videoResource.channelName} · {activeLesson.videoResource.durationText}
                </p>
                <p className="mt-1 max-w-md text-xs text-ink-muted">
                  {activeLesson.videoResource.relevanceNote}
                </p>
                <div className="mt-4 flex flex-wrap justify-center gap-2">
                  <a
                    href={activeLesson.videoResource.youtubeUrl}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-border-strong bg-surface px-3 text-xs font-medium text-ink hover:bg-subtle"
                  >
                    <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                    Open on YouTube
                  </a>
                  <Button
                    size="sm"
                    variant={isVideoWatched ? 'secondary' : 'primary'}
                    onClick={() => toggleVideoWatched(course.id, activeLesson.videoResource.id)}
                  >
                    {isVideoWatched ? 'Mark Unwatched' : 'Mark Video Watched'}
                  </Button>
                </div>
              </div>
            </div>

            {/* Practice Activity */}
            <div className="mt-6 rounded-xl border border-border p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-base font-semibold text-ink">
                  Practice Activity: {activeLesson.practiceActivity.title}
                </h3>
                <Badge variant={isPracticeDone ? 'success' : 'neutral'}>
                  {isPracticeDone ? 'Practice Completed' : 'Pending Practice'}
                </Badge>
              </div>
              <p className="mt-1.5 text-sm text-ink-secondary">
                {activeLesson.practiceActivity.instructions}
              </p>

              <label htmlFor="practice-scratchpad" className="sr-only">
                Practice code scratchpad
              </label>
              <textarea
                id="practice-scratchpad"
                rows={4}
                value={practiceCode}
                onChange={(e) => setPracticeCode(e.target.value)}
                className="mt-3 w-full rounded-lg border border-border-strong bg-slate-900 p-3 font-mono text-xs text-slate-100"
              />

              {showHint && (
                <div className="mt-3 rounded-lg bg-warning-soft/70 p-3 text-xs text-warning">
                  <span className="font-semibold">Hint: </span>
                  {activeLesson.practiceActivity.hint}
                </div>
              )}

              <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
                <div className="flex gap-2">
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() => setShowHint((prev) => !prev)}
                  >
                    <HelpCircle className="h-3.5 w-3.5" aria-hidden="true" />
                    {showHint ? 'Hide Hint' : 'Show Hint'}
                  </Button>
                  <Button
                    size="sm"
                    variant={isPracticeDone ? 'secondary' : 'primary'}
                    onClick={() => togglePracticeComplete(course.id, activeLesson.id)}
                  >
                    {isPracticeDone ? 'Reopen Practice' : 'Mark Practice Complete'}
                  </Button>
                </div>
                <span className="text-xs text-ink-muted">
                  Expected: {activeLesson.practiceActivity.expectedOutcome}
                </span>
              </div>
            </div>

            {/* Footer Controls */}
            <div className="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-border pt-4">
              <div className="flex gap-2">
                <Button
                  size="sm"
                  variant="secondary"
                  disabled={!prevLesson}
                  onClick={() => prevLesson && handleSelectLesson(prevLesson.id)}
                >
                  <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
                  Previous
                </Button>
                <Button
                  size="sm"
                  variant="secondary"
                  disabled={!nextLesson}
                  onClick={() => nextLesson && handleSelectLesson(nextLesson.id)}
                >
                  Next
                  <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                </Button>
              </div>

              <Button
                variant={lessonStatus === 'completed' ? 'secondary' : 'primary'}
                onClick={() =>
                  setLessonStatus(
                    course.id,
                    activeLesson.id,
                    lessonStatus === 'completed' ? 'in_progress' : 'completed'
                  )
                }
              >
                <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                {lessonStatus === 'completed' ? 'Reopen Lesson' : 'Mark Lesson Complete'}
              </Button>
            </div>
          </Card>
        </section>

        {/* RIGHT COLUMN: AI Tutor, Quick Notes, and Lesson Resources */}
        <aside
          aria-label="Learning assistant panel"
          className="space-y-4 xl:col-span-3"
        >
          <Card padding="sm" className="flex flex-col xl:sticky xl:top-20 xl:max-h-[calc(100vh-6.5rem)]">
            <div className="grid grid-cols-3 gap-1 rounded-lg bg-subtle p-1 text-xs font-medium">
              <button
                type="button"
                onClick={() => setRightTab('tutor')}
                className={`rounded-md py-1.5 ${
                  rightTab === 'tutor' ? 'bg-surface text-accent shadow-sm' : 'text-ink-secondary'
                }`}
              >
                AI Tutor
              </button>
              <button
                type="button"
                onClick={() => setRightTab('notes')}
                className={`rounded-md py-1.5 ${
                  rightTab === 'notes' ? 'bg-surface text-accent shadow-sm' : 'text-ink-secondary'
                }`}
              >
                Notes
              </button>
              <button
                type="button"
                onClick={() => setRightTab('resources')}
                className={`rounded-md py-1.5 ${
                  rightTab === 'resources' ? 'bg-surface text-accent shadow-sm' : 'text-ink-secondary'
                }`}
              >
                Resources
              </button>
            </div>

            {rightTab === 'tutor' && (
              <div className="mt-3 flex flex-1 flex-col space-y-3">
                <div className="flex items-center justify-between text-xs">
                  <span className="inline-flex items-center gap-1 font-semibold text-ink">
                    <Sparkles className="h-3.5 w-3.5 text-accent" /> Context Assistant
                  </span>
                  <Badge variant="warning">Mock Preview</Badge>
                </div>

                <div className="flex flex-wrap gap-1.5">
                  {[
                    'Explain this simply',
                    'Line-by-line code guide',
                    'Give me a quiz question',
                  ].map((chip) => (
                    <button
                      key={chip}
                      type="button"
                      onClick={() => handleAskTutor(chip)}
                      className="rounded-full border border-border bg-subtle px-2.5 py-1 text-[11px] text-ink-secondary hover:border-accent hover:text-accent"
                    >
                      {chip}
                    </button>
                  ))}
                </div>

                <div className="min-h-[180px] max-h-64 flex-1 space-y-2.5 overflow-y-auto rounded-lg bg-subtle p-3 text-xs">
                  {tutorMessages.length === 0 ? (
                    <p className="text-ink-muted">
                      Ask a question about &ldquo;{activeLesson.title}&rdquo;. Responses here use
                      frontend mock preview mode until Phase 10 connects Ollama / Cloud AI.
                    </p>
                  ) : (
                    tutorMessages.map((msg) => (
                      <div
                        key={msg.id}
                        className={`rounded-lg p-2.5 ${
                          msg.role === 'user'
                            ? 'ml-4 bg-accent text-white'
                            : 'mr-2 border border-border bg-surface text-ink'
                        }`}
                      >
                        <p className="whitespace-pre-wrap leading-relaxed">{msg.content}</p>
                      </div>
                    ))
                  )}
                </div>

                <div className="flex gap-1.5">
                  <input
                    type="text"
                    aria-label="Ask AI Tutor"
                    value={tutorQuestion}
                    onChange={(e) => setTutorQuestion(e.target.value)}
                    placeholder="Ask about this lesson..."
                    className="min-w-0 flex-1 rounded-lg border border-border-strong bg-surface px-2.5 py-1.5 text-xs text-ink"
                  />
                  <Button
                    size="sm"
                    isLoading={tutorBusy}
                    onClick={() => handleAskTutor()}
                    aria-label="Send tutor question"
                  >
                    <Send className="h-3.5 w-3.5" />
                  </Button>
                </div>
              </div>
            )}

            {rightTab === 'notes' && (
              <form onSubmit={handleSaveQuickNote} className="mt-3 space-y-2.5">
                <div className="flex items-center gap-1.5 text-xs font-semibold text-ink">
                  <FileText className="h-3.5 w-3.5 text-accent" /> Quick Lesson Note
                </div>
                <input
                  type="text"
                  aria-label="Quick note title"
                  value={noteTitle}
                  onChange={(e) => setNoteTitle(e.target.value)}
                  className="w-full rounded-lg border border-border-strong bg-surface px-2.5 py-1.5 text-xs text-ink"
                />
                <textarea
                  rows={6}
                  aria-label="Quick note content"
                  value={noteBody}
                  onChange={(e) => setNoteBody(e.target.value)}
                  placeholder="Write takeaways for this lesson..."
                  className="w-full rounded-lg border border-border-strong bg-surface p-2.5 text-xs text-ink"
                />
                {noteSavedFeedback && (
                  <p className="text-xs font-medium text-success">{noteSavedFeedback}</p>
                )}
                <div className="flex justify-between gap-2">
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() => navigate('/notes')}
                  >
                    Open Notes
                  </Button>
                  <Button type="submit" size="sm">
                    Save Note
                  </Button>
                </div>
              </form>
            )}

            {rightTab === 'resources' && (
              <div className="mt-3 space-y-4 text-xs">
                <div>
                  <h3 className="font-semibold text-ink">Key Takeaways</h3>
                  <ul className="mt-1.5 space-y-1 text-ink-secondary">
                    {activeLesson.takeaways.map((t, i) => (
                      <li key={i}>• {t}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <h3 className="font-semibold text-ink">Common Mistakes</h3>
                  <ul className="mt-1.5 space-y-1 text-ink-secondary">
                    {activeLesson.commonMistakes.map((m, i) => (
                      <li key={i}>• {m}</li>
                    ))}
                  </ul>
                </div>
              </div>
            )}
          </Card>
        </aside>
      </div>
    </div>
  );
};
