import React, { useMemo, useState } from 'react';
import { Library, Search } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { PageHeader } from '../components/ui/Card';
import { CourseCard } from '../components/ui/CourseCard';
import { EmptyState } from '../components/ui/Feedback';
import { useAppState } from '../context/AppStateContext';
import type { DifficultyLevel } from '../types/learning';

export const CourseLibraryPage: React.FC = () => {
  const { courses, getEnrolmentForCourse, getCourseProgress, enrolInCourse } = useAppState();
  const navigate = useNavigate();

  const [query, setQuery] = useState('');
  const [difficultyFilter, setDifficultyFilter] = useState<'all' | DifficultyLevel>('all');
  const [categoryFilter, setCategoryFilter] = useState<string>('all');

  const categories = useMemo(
    () => Array.from(new Set(courses.map((c) => c.category))),
    [courses]
  );

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return courses.filter((course) => {
      if (difficultyFilter !== 'all' && course.difficulty !== difficultyFilter) {
        return false;
      }
      if (categoryFilter !== 'all' && course.category !== categoryFilter) {
        return false;
      }
      if (!q) return true;
      return (
        course.title.toLowerCase().includes(q) ||
        course.description.toLowerCase().includes(q) ||
        course.category.toLowerCase().includes(q)
      );
    });
  }, [courses, query, difficultyFilter, categoryFilter]);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Course Library"
        subtitle="Explore reusable sample courses and FLM syllabus references ready for learner enrolment."
      />

      {/* Search & Filters */}
      <div className="grid gap-3 rounded-xl border border-border bg-surface p-4 shadow-card sm:grid-cols-3">
        <div className="relative">
          <Search
            className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-muted"
            aria-hidden="true"
          />
          <input
            type="search"
            aria-label="Search courses"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search courses by title or skill..."
            className="w-full rounded-lg border border-border-strong bg-surface py-2 pl-9 pr-3 text-sm text-ink"
          />
        </div>

        <select
          aria-label="Filter by difficulty"
          value={difficultyFilter}
          onChange={(e) => setDifficultyFilter(e.target.value as 'all' | DifficultyLevel)}
          className="rounded-lg border border-border-strong bg-surface px-3 py-2 text-sm text-ink"
        >
          <option value="all">All Difficulty Levels</option>
          <option value="beginner">Beginner</option>
          <option value="intermediate">Intermediate</option>
          <option value="advanced">Advanced</option>
        </select>

        <select
          aria-label="Filter by category"
          value={categoryFilter}
          onChange={(e) => setCategoryFilter(e.target.value)}
          className="rounded-lg border border-border-strong bg-surface px-3 py-2 text-sm text-ink"
        >
          <option value="all">All Categories</option>
          {categories.map((cat) => (
            <option key={cat} value={cat}>
              {cat}
            </option>
          ))}
        </select>
      </div>

      {filtered.length === 0 ? (
        <EmptyState
          icon={<Library className="h-6 w-6" />}
          title="No matching courses found"
          description="Try clearing your search query or switching difficulty/category filters."
        />
      ) : (
        <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {filtered.map((course) => {
            const enrolment = getEnrolmentForCourse(course.id);
            const prog = getCourseProgress(course.id);
            return (
              <CourseCard
                key={course.id}
                course={course}
                isEnrolled={Boolean(enrolment)}
                progressPercent={prog.percentage}
                onViewCourse={(id) => navigate(`/courses/${id}`)}
                onPrimaryAction={(id) => {
                  if (!enrolment) enrolInCourse(id);
                  navigate(`/classroom/${id}`);
                }}
                primaryActionLabel={enrolment ? 'Open Classroom' : 'Enrol'}
              />
            );
          })}
        </div>
      )}
    </div>
  );
};
