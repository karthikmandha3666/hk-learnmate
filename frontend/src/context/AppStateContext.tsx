import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import {
  DEMO_USER,
  INITIAL_ACTIVITY,
  INITIAL_ADVISOR_HISTORY,
  INITIAL_ENROLMENTS,
  INITIAL_NOTES,
  INITIAL_PLAN_DRAFT,
  SAMPLE_COURSES,
} from '../data/mockData';
import { learningService } from '../services/learningService';
import type {
  ActivityEvent,
  AdvisorTurn,
  CourseDefinition,
  CourseEnrolment,
  DifficultyLevel,
  LearnerNote,
  LearningPlanDraft,
  LearningPlanModuleDraft,
  Lesson,
  LessonStatus,
  UserProfile,
} from '../types/learning';

export type ThemeMode = 'light' | 'dark';

export interface CourseProgressSummary {
  totalLessons: number;
  completedLessons: number;
  inProgressLessons: number;
  percentage: number;
}

interface AppStateContextValue {
  theme: ThemeMode;
  toggleTheme: () => void;
  setTheme: (mode: ThemeMode) => void;
  user: UserProfile | null;
  isLoading: boolean;
  globalError: string | null;
  clearError: () => void;
  setError: (msg: string | null) => void;
  courses: CourseDefinition[];
  enrolments: CourseEnrolment[];
  draftPlan: LearningPlanDraft;
  advisorHistory: AdvisorTurn[];
  notes: LearnerNote[];
  activities: ActivityEvent[];
  login: (email: string, password: string) => Promise<void>;
  register: (name: string, email: string, password: string) => Promise<void>;
  logout: () => void;
  updateProfile: (patch: Partial<UserProfile>) => void;
  sendAdvisorGoal: (params: {
    goal: string;
    currentLevel: DifficultyLevel;
    dailyHours: number;
  }) => Promise<void>;
  updateDraftPlan: (updater: (prev: LearningPlanDraft) => LearningPlanDraft) => void;
  approveDraftPlanLocally: () => void;
  enrolInCourse: (courseId: string) => CourseEnrolment;
  setLessonStatus: (courseId: string, lessonId: string, status: LessonStatus) => void;
  toggleVideoWatched: (courseId: string, videoId: string) => void;
  togglePracticeComplete: (courseId: string, lessonId: string) => void;
  saveNote: (input: {
    id?: string;
    courseId: string;
    lessonId?: string;
    title: string;
    content: string;
    tags: string[];
    isBookmarked?: boolean;
  }) => LearnerNote;
  deleteNote: (noteId: string) => void;
  toggleBookmarkNote: (noteId: string) => void;
  getCourseById: (courseId: string) => CourseDefinition | undefined;
  getEnrolmentForCourse: (courseId: string) => CourseEnrolment | undefined;
  getCourseProgress: (courseId: string) => CourseProgressSummary;
  getLessonStatus: (courseId: string, lessonId: string) => LessonStatus;
  getAllLessonsFlat: (course: CourseDefinition) => Lesson[];
}

const AppStateContext = createContext<AppStateContextValue | undefined>(undefined);

export function getCourseLessonsFlat(course: CourseDefinition): Lesson[] {
  const result: Lesson[] = [];
  for (const mod of course.modules) {
    for (const topic of mod.topics) {
      result.push(...topic.lessons);
    }
  }
  return result;
}

function readInitialTheme(): ThemeMode {
  try {
    const saved = window.localStorage.getItem('hk-learnmate-theme');
    if (saved === 'dark' || saved === 'light') return saved;
  } catch {
    // Ignore storage unavailability in constrained test/sandbox environments
  }
  return 'light';
}

export const AppStateProvider: React.FC<{
  children: React.ReactNode;
  initialAuthenticated?: boolean;
}> = ({ children, initialAuthenticated = false }) => {
  const [theme, setThemeState] = useState<ThemeMode>(readInitialTheme);
  const [user, setUser] = useState<UserProfile | null>(
    initialAuthenticated ? DEMO_USER : null
  );
  const [isLoading, setIsLoading] = useState(false);
  const [globalError, setGlobalError] = useState<string | null>(null);
  const [courses, setCourses] = useState<CourseDefinition[]>(SAMPLE_COURSES);
  const [enrolments, setEnrolments] = useState<CourseEnrolment[]>(INITIAL_ENROLMENTS);
  const [draftPlan, setDraftPlan] = useState<LearningPlanDraft>(INITIAL_PLAN_DRAFT);
  const [advisorHistory, setAdvisorHistory] = useState<AdvisorTurn[]>(INITIAL_ADVISOR_HISTORY);
  const [notes, setNotes] = useState<LearnerNote[]>(INITIAL_NOTES);
  const [activities, setActivities] = useState<ActivityEvent[]>(INITIAL_ACTIVITY);

  useEffect(() => {
    const root = document.documentElement;
    if (theme === 'dark') {
      root.classList.add('dark');
    } else {
      root.classList.remove('dark');
    }
    try {
      window.localStorage.setItem('hk-learnmate-theme', theme);
    } catch {
      // Ignore storage errors
    }
  }, [theme]);

  useEffect(() => {
    let cancelled = false;
    async function hydrateInitialData() {
      try {
        const [loadedCourses, loadedEnrolments, loadedNotes, loadedAdvisor] =
          await Promise.all([
            learningService.listCourses(),
            learningService.listEnrolments(),
            learningService.listNotes(),
            learningService.listAdvisorHistory(),
          ]);
        if (!cancelled) {
          setCourses(loadedCourses);
          setEnrolments(loadedEnrolments);
          setNotes(loadedNotes);
          setAdvisorHistory(loadedAdvisor);
        }
      } catch (err) {
        if (!cancelled) {
          setGlobalError(
            err instanceof Error ? err.message : 'Failed to load initial platform preview data.'
          );
        }
      }
    }
    void hydrateInitialData();
    return () => {
      cancelled = true;
    };
  }, []);

  const setTheme = useCallback((mode: ThemeMode) => {
    setThemeState(mode);
  }, []);

  const toggleTheme = useCallback(() => {
    setThemeState((prev) => (prev === 'light' ? 'dark' : 'light'));
  }, []);

  const clearError = useCallback(() => setGlobalError(null), []);
  const setError = useCallback((msg: string | null) => setGlobalError(msg), []);

  const login = useCallback(async (email: string, password: string) => {
    setIsLoading(true);
    setGlobalError(null);
    try {
      const profile = await learningService.login(email, password);
      setUser(profile);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Unable to sign in.';
      setGlobalError(message);
      throw err;
    } finally {
      setIsLoading(false);
    }
  }, []);

  const register = useCallback(async (name: string, email: string, password: string) => {
    setIsLoading(true);
    setGlobalError(null);
    try {
      const profile = await learningService.register(name, email, password);
      setUser(profile);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Unable to create account.';
      setGlobalError(message);
      throw err;
    } finally {
      setIsLoading(false);
    }
  }, []);

  const logout = useCallback(() => {
    setUser(null);
    setGlobalError(null);
  }, []);

  const updateProfile = useCallback((patch: Partial<UserProfile>) => {
    setUser((prev) => (prev ? { ...prev, ...patch } : prev));
  }, []);

  const sendAdvisorGoal = useCallback(
    async (params: { goal: string; currentLevel: DifficultyLevel; dailyHours: number }) => {
      const trimmed = params.goal.trim();
      if (!trimmed) {
        setGlobalError('Describe your learning goal before generating a plan.');
        return;
      }
      setIsLoading(true);
      setGlobalError(null);
      const userTurn: AdvisorTurn = {
        id: `adv-u-${Date.now()}`,
        role: 'user',
        content: trimmed,
        createdAt: 'Just now',
      };
      setAdvisorHistory((prev) => [...prev, userTurn]);

      try {
        const result = await learningService.generateLearningPlan({
          goal: trimmed,
          currentLevel: params.currentLevel,
          dailyHours: params.dailyHours,
        });
        const aiTurn: AdvisorTurn = {
          id: `adv-a-${Date.now()}`,
          role: 'advisor',
          content: result.reply,
          createdAt: 'Just now',
          isMockPreview: true,
        };
        setAdvisorHistory((prev) => [...prev, aiTurn]);
        setDraftPlan(result.plan);
      } catch (err) {
        setGlobalError(err instanceof Error ? err.message : 'Plan generation failed.');
      } finally {
        setIsLoading(false);
      }
    },
    []
  );

  const updateDraftPlan = useCallback(
    (updater: (prev: LearningPlanDraft) => LearningPlanDraft) => {
      setDraftPlan((prev) => {
        const next = updater(prev);
        const normalizedModules: LearningPlanModuleDraft[] = next.modules.map((m, idx) => ({
          ...m,
          orderIndex: idx + 1,
        }));
        return {
          ...next,
          modules: normalizedModules,
          updatedAt: 'Edited in Browser State (Not Yet Saved to Backend)',
        };
      });
    },
    []
  );

  const approveDraftPlanLocally = useCallback(() => {
    setDraftPlan((prev) => ({
      ...prev,
      status: 'locally_approved_preview',
      updatedAt: 'Approved in Local UI State Only (Pending Phase 5 Backend)',
    }));
    setActivities((prev) => [
      {
        id: `act-${Date.now()}`,
        label: `Reviewed learning plan: ${draftPlan.title}`,
        courseTitle: 'AI Learning Advisor',
        category: 'plan',
        timestampLabel: 'Just now',
      },
      ...prev,
    ]);
  }, [draftPlan.title]);

  const enrolInCourse = useCallback(
    (courseId: string): CourseEnrolment => {
      const existing = enrolments.find((e) => e.courseId === courseId);
      if (existing) return existing;

      const course = courses.find((c) => c.id === courseId);
      const firstLesson = course ? getCourseLessonsFlat(course)[0] : undefined;
      const created: CourseEnrolment = {
        id: `enr-${Date.now()}`,
        courseId,
        enrolledAt: 'Today',
        lastAccessedAt: 'Just now',
        lastLessonId: firstLesson?.id ?? '',
        completedLessonIds: [],
        inProgressLessonIds: firstLesson ? [firstLesson.id] : [],
        watchedVideoIds: [],
        completedPracticeIds: [],
      };
      setEnrolments((prev) => [created, ...prev]);
      if (course) {
        setActivities((prev) => [
          {
            id: `act-${Date.now()}`,
            label: `Enrolled in ${course.title} (Frontend Preview)`,
            courseTitle: course.title,
            category: 'lesson',
            timestampLabel: 'Just now',
          },
          ...prev,
        ]);
      }
      return created;
    },
    [courses, enrolments]
  );

  const setLessonStatus = useCallback(
    (courseId: string, lessonId: string, status: LessonStatus) => {
      const course = courses.find((c) => c.id === courseId);
      const lesson = course ? getCourseLessonsFlat(course).find((l) => l.id === lessonId) : undefined;

      setEnrolments((prev) =>
        prev.map((enr) => {
          if (enr.courseId !== courseId) return enr;
          const completed = new Set(enr.completedLessonIds);
          const inProgress = new Set(enr.inProgressLessonIds);
          if (status === 'completed') {
            completed.add(lessonId);
            inProgress.delete(lessonId);
          } else if (status === 'in_progress') {
            completed.delete(lessonId);
            inProgress.add(lessonId);
          } else {
            completed.delete(lessonId);
            inProgress.delete(lessonId);
          }
          return {
            ...enr,
            lastLessonId: lessonId,
            lastAccessedAt: 'Just now',
            completedLessonIds: Array.from(completed),
            inProgressLessonIds: Array.from(inProgress),
          };
        })
      );

      if (course && lesson && status === 'completed') {
        setActivities((prev) => [
          {
            id: `act-${Date.now()}`,
            label: `Completed lesson: ${lesson.title}`,
            courseTitle: course.title,
            category: 'lesson',
            timestampLabel: 'Just now',
          },
          ...prev,
        ]);
      }
    },
    [courses]
  );

  const toggleVideoWatched = useCallback((courseId: string, videoId: string) => {
    setEnrolments((prev) =>
      prev.map((enr) => {
        if (enr.courseId !== courseId) return enr;
        const watched = new Set(enr.watchedVideoIds);
        if (watched.has(videoId)) {
          watched.delete(videoId);
        } else {
          watched.add(videoId);
        }
        return { ...enr, watchedVideoIds: Array.from(watched), lastAccessedAt: 'Just now' };
      })
    );
  }, []);

  const togglePracticeComplete = useCallback(
    (courseId: string, lessonId: string) => {
      const course = courses.find((c) => c.id === courseId);
      setEnrolments((prev) =>
        prev.map((enr) => {
          if (enr.courseId !== courseId) return enr;
          const practiced = new Set(enr.completedPracticeIds);
          if (practiced.has(lessonId)) {
            practiced.delete(lessonId);
          } else {
            practiced.add(lessonId);
          }
          return { ...enr, completedPracticeIds: Array.from(practiced), lastAccessedAt: 'Just now' };
        })
      );
      if (course) {
        setActivities((prev) => [
          {
            id: `act-${Date.now()}`,
            label: 'Updated coding practice completion status',
            courseTitle: course.title,
            category: 'practice',
            timestampLabel: 'Just now',
          },
          ...prev,
        ]);
      }
    },
    [courses]
  );

  const saveNote = useCallback(
    (input: {
      id?: string;
      courseId: string;
      lessonId?: string;
      title: string;
      content: string;
      tags: string[];
      isBookmarked?: boolean;
    }): LearnerNote => {
      const nowLabel = 'Just now';
      if (input.id) {
        let updatedNote: LearnerNote = {
          id: input.id,
          courseId: input.courseId,
          lessonId: input.lessonId,
          title: input.title.trim() || 'Untitled Note',
          content: input.content,
          tags: input.tags,
          isBookmarked: Boolean(input.isBookmarked),
          updatedAt: nowLabel,
        };
        setNotes((prev) =>
          prev.map((n) => {
            if (n.id !== input.id) return n;
            updatedNote = {
              ...n,
              courseId: input.courseId,
              lessonId: input.lessonId,
              title: input.title.trim() || 'Untitled Note',
              content: input.content,
              tags: input.tags,
              isBookmarked: input.isBookmarked ?? n.isBookmarked,
              updatedAt: nowLabel,
            };
            return updatedNote;
          })
        );
        return updatedNote;
      }

      const created: LearnerNote = {
        id: `note-${Date.now()}`,
        courseId: input.courseId,
        lessonId: input.lessonId,
        title: input.title.trim() || 'Untitled Note',
        content: input.content,
        tags: input.tags,
        isBookmarked: Boolean(input.isBookmarked),
        updatedAt: nowLabel,
      };
      setNotes((prev) => [created, ...prev]);
      return created;
    },
    []
  );

  const deleteNote = useCallback((noteId: string) => {
    setNotes((prev) => prev.filter((n) => n.id !== noteId));
  }, []);

  const toggleBookmarkNote = useCallback((noteId: string) => {
    setNotes((prev) =>
      prev.map((n) => (n.id === noteId ? { ...n, isBookmarked: !n.isBookmarked } : n))
    );
  }, []);

  const getCourseById = useCallback(
    (courseId: string) => courses.find((c) => c.id === courseId),
    [courses]
  );

  const getEnrolmentForCourse = useCallback(
    (courseId: string) => enrolments.find((e) => e.courseId === courseId),
    [enrolments]
  );

  const getCourseProgress = useCallback(
    (courseId: string): CourseProgressSummary => {
      const course = courses.find((c) => c.id === courseId);
      if (!course) {
        return { totalLessons: 0, completedLessons: 0, inProgressLessons: 0, percentage: 0 };
      }
      const totalLessons = getCourseLessonsFlat(course).length;
      const enrolment = enrolments.find((e) => e.courseId === courseId);
      if (!enrolment || totalLessons === 0) {
        return { totalLessons, completedLessons: 0, inProgressLessons: 0, percentage: 0 };
      }
      const completedLessons = enrolment.completedLessonIds.length;
      const inProgressLessons = enrolment.inProgressLessonIds.length;
      const percentage = Math.round((completedLessons / totalLessons) * 100);
      return { totalLessons, completedLessons, inProgressLessons, percentage };
    },
    [courses, enrolments]
  );

  const getLessonStatus = useCallback(
    (courseId: string, lessonId: string): LessonStatus => {
      const enrolment = enrolments.find((e) => e.courseId === courseId);
      if (!enrolment) return 'not_started';
      if (enrolment.completedLessonIds.includes(lessonId)) return 'completed';
      if (enrolment.inProgressLessonIds.includes(lessonId)) return 'in_progress';
      return 'not_started';
    },
    [enrolments]
  );

  const value = useMemo<AppStateContextValue>(
    () => ({
      theme,
      toggleTheme,
      setTheme,
      user,
      isLoading,
      globalError,
      clearError,
      setError,
      courses,
      enrolments,
      draftPlan,
      advisorHistory,
      notes,
      activities,
      login,
      register,
      logout,
      updateProfile,
      sendAdvisorGoal,
      updateDraftPlan,
      approveDraftPlanLocally,
      enrolInCourse,
      setLessonStatus,
      toggleVideoWatched,
      togglePracticeComplete,
      saveNote,
      deleteNote,
      toggleBookmarkNote,
      getCourseById,
      getEnrolmentForCourse,
      getCourseProgress,
      getLessonStatus,
      getAllLessonsFlat: getCourseLessonsFlat,
    }),
    [
      theme,
      toggleTheme,
      setTheme,
      user,
      isLoading,
      globalError,
      clearError,
      setError,
      courses,
      enrolments,
      draftPlan,
      advisorHistory,
      notes,
      activities,
      login,
      register,
      logout,
      updateProfile,
      sendAdvisorGoal,
      updateDraftPlan,
      approveDraftPlanLocally,
      enrolInCourse,
      setLessonStatus,
      toggleVideoWatched,
      togglePracticeComplete,
      saveNote,
      deleteNote,
      toggleBookmarkNote,
      getCourseById,
      getEnrolmentForCourse,
      getCourseProgress,
      getLessonStatus,
    ]
  );

  return <AppStateContext.Provider value={value}>{children}</AppStateContext.Provider>;
};

export function useAppState(): AppStateContextValue {
  const ctx = useContext(AppStateContext);
  if (!ctx) {
    throw new Error('useAppState must be used inside AppStateProvider');
  }
  return ctx;
}
