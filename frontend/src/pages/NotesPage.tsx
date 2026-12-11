import React, { useMemo, useState } from 'react';
import { Bookmark, Download, FileText, Plus, Search, Trash2 } from 'lucide-react';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Card, PageHeader } from '../components/ui/Card';
import { EmptyState } from '../components/ui/Feedback';
import { useAppState } from '../context/AppStateContext';

export const NotesPage: React.FC = () => {
  const { courses, notes, saveNote, deleteNote, toggleBookmarkNote } = useAppState();
  const [selectedId, setSelectedId] = useState<string | null>(notes[0]?.id ?? null);
  const [search, setSearch] = useState('');
  const [courseFilter, setCourseFilter] = useState<string>('all');
  const [bookmarkedOnly, setBookmarkedOnly] = useState(false);

  const selectedNote = notes.find((n) => n.id === selectedId) ?? null;

  const [title, setTitle] = useState(selectedNote?.title ?? '');
  const [courseId, setCourseId] = useState(
    selectedNote?.courseId ?? courses[0]?.id ?? 'course-python-dev'
  );
  const [tagsText, setTagsText] = useState(selectedNote?.tags.join(', ') ?? '');
  const [content, setContent] = useState(selectedNote?.content ?? '');
  const [feedback, setFeedback] = useState<string | null>(null);

  const selectNote = (noteId: string) => {
    const found = notes.find((n) => n.id === noteId);
    if (!found) return;
    setSelectedId(found.id);
    setTitle(found.title);
    setCourseId(found.courseId);
    setTagsText(found.tags.join(', '));
    setContent(found.content);
    setFeedback(null);
  };

  const startNewNote = () => {
    setSelectedId(null);
    setTitle('');
    setCourseId(courses[0]?.id ?? 'course-python-dev');
    setTagsText('');
    setContent('');
    setFeedback(null);
  };

  const filteredNotes = useMemo(() => {
    const q = search.trim().toLowerCase();
    return notes.filter((n) => {
      if (courseFilter !== 'all' && n.courseId !== courseFilter) return false;
      if (bookmarkedOnly && !n.isBookmarked) return false;
      if (!q) return true;
      return (
        n.title.toLowerCase().includes(q) ||
        n.content.toLowerCase().includes(q) ||
        n.tags.some((t) => t.toLowerCase().includes(q))
      );
    });
  }, [notes, search, courseFilter, bookmarkedOnly]);

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() && !content.trim()) {
      setFeedback('Enter a note title or content before saving.');
      return;
    }
    const tags = tagsText
      .split(',')
      .map((t) => t.trim())
      .filter(Boolean);
    const saved = saveNote({
      id: selectedId ?? undefined,
      courseId,
      title: title.trim() || 'Untitled Note',
      content,
      tags,
    });
    setSelectedId(saved.id);
    setFeedback('Saved in frontend state.');
  };

  const handleDelete = () => {
    if (!selectedId) return;
    deleteNote(selectedId);
    startNewNote();
    setFeedback('Deleted note.');
  };

  const handleExportMarkdown = () => {
    const body = `# ${title || 'Untitled Note'}\n\n${content}`;
    const blob = new Blob([body], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = `${(title || 'learnmate-note').toLowerCase().replace(/[^a-z0-9]+/g, '-')}.md`;
    anchor.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Notes"
        subtitle="Capture personal study notes, bookmark key takeaways, and export Markdown."
        actions={
          <Button onClick={startNewNote}>
            <Plus className="h-4 w-4" aria-hidden="true" />
            New Note
          </Button>
        }
      />

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left List */}
        <div className="space-y-3 lg:col-span-5">
          <Card padding="sm" className="space-y-2.5">
            <div className="relative">
              <Search
                className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-muted"
                aria-hidden="true"
              />
              <input
                type="search"
                aria-label="Search notes"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search notes by keyword or tag..."
                className="w-full rounded-lg border border-border-strong bg-surface py-2 pl-9 pr-3 text-sm text-ink"
              />
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <select
                aria-label="Filter notes by course"
                value={courseFilter}
                onChange={(e) => setCourseFilter(e.target.value)}
                className="flex-1 rounded-lg border border-border-strong bg-surface px-2.5 py-1.5 text-xs text-ink"
              >
                <option value="all">All Courses</option>
                {courses.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.title}
                  </option>
                ))}
              </select>

              <button
                type="button"
                onClick={() => setBookmarkedOnly((prev) => !prev)}
                className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1.5 text-xs font-medium ${
                  bookmarkedOnly
                    ? 'border-accent bg-accent-soft text-accent'
                    : 'border-border bg-surface text-ink-secondary'
                }`}
              >
                <Bookmark className="h-3.5 w-3.5" aria-hidden="true" />
                Bookmarked
              </button>
            </div>
          </Card>

          {filteredNotes.length === 0 ? (
            <EmptyState
              icon={<FileText className="h-5 w-5" />}
              title="No notes match"
              description="Create a new study note or clear search filters."
            />
          ) : (
            <div className="space-y-2.5">
              {filteredNotes.map((note) => {
                const courseTitle = courses.find((c) => c.id === note.courseId)?.title ?? 'General';
                const active = note.id === selectedId;
                return (
                  <Card
                    key={note.id}
                    padding="sm"
                    className={`cursor-pointer transition-colors ${
                      active ? 'border-accent bg-accent-soft/30' : 'hover:bg-subtle/40'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <button
                        type="button"
                        onClick={() => selectNote(note.id)}
                        className="min-w-0 flex-1 text-left"
                      >
                        <p className="truncate text-sm font-semibold text-ink">{note.title}</p>
                        <p className="mt-0.5 truncate text-xs text-ink-muted">{courseTitle}</p>
                      </button>
                      <button
                        type="button"
                        aria-label={`Bookmark ${note.title}`}
                        onClick={() => toggleBookmarkNote(note.id)}
                        className={`rounded p-1 ${
                          note.isBookmarked ? 'text-accent' : 'text-ink-muted hover:text-ink'
                        }`}
                      >
                        <Bookmark className="h-4 w-4" />
                      </button>
                    </div>
                    <div className="mt-2 flex flex-wrap items-center gap-1.5">
                      {note.tags.map((t) => (
                        <Badge key={t} variant="neutral">
                          #{t}
                        </Badge>
                      ))}
                      <span className="ml-auto text-[11px] text-ink-muted">{note.updatedAt}</span>
                    </div>
                  </Card>
                );
              })}
            </div>
          )}
        </div>

        {/* Right Editor */}
        <div className="lg:col-span-7">
          <Card>
            <form onSubmit={handleSave} className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-base font-semibold text-ink">
                  {selectedId ? 'Edit Note' : 'Create Note'}
                </h2>
                <Badge variant="neutral">Frontend Local State</Badge>
              </div>

              <div>
                <label htmlFor="note-title" className="mb-1 block text-xs font-medium text-ink-secondary">
                  Note Title
                </label>
                <input
                  id="note-title"
                  type="text"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="Enter note title..."
                  className="w-full rounded-lg border border-border-strong bg-surface px-3 py-2 text-sm text-ink"
                />
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label htmlFor="note-course" className="mb-1 block text-xs font-medium text-ink-secondary">
                    Linked Course
                  </label>
                  <select
                    id="note-course"
                    value={courseId}
                    onChange={(e) => setCourseId(e.target.value)}
                    className="w-full rounded-lg border border-border-strong bg-surface px-3 py-2 text-sm text-ink"
                  >
                    {courses.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.title}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label htmlFor="note-tags" className="mb-1 block text-xs font-medium text-ink-secondary">
                    Tags (comma-separated)
                  </label>
                  <input
                    id="note-tags"
                    type="text"
                    value={tagsText}
                    onChange={(e) => setTagsText(e.target.value)}
                    placeholder="python, testing, rag"
                    className="w-full rounded-lg border border-border-strong bg-surface px-3 py-2 text-sm text-ink"
                  />
                </div>
              </div>

              <div>
                <label htmlFor="note-content" className="mb-1 block text-xs font-medium text-ink-secondary">
                  Markdown Content
                </label>
                <textarea
                  id="note-content"
                  rows={10}
                  value={content}
                  onChange={(e) => setContent(e.target.value)}
                  placeholder="Write your study notes here..."
                  className="w-full rounded-lg border border-border-strong bg-surface p-3 font-mono text-xs leading-relaxed text-ink"
                />
              </div>

              {feedback && <p className="text-xs font-medium text-accent">{feedback}</p>}

              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border pt-4">
                <div className="flex gap-2">
                  <Button type="submit">Save Note</Button>
                  <Button
                    variant="secondary"
                    onClick={handleExportMarkdown}
                    disabled={!title && !content}
                  >
                    <Download className="h-4 w-4" aria-hidden="true" />
                    Export .md
                  </Button>
                </div>

                {selectedId && (
                  <Button variant="danger" onClick={handleDelete}>
                    <Trash2 className="h-4 w-4" aria-hidden="true" />
                    Delete
                  </Button>
                )}
              </div>
            </form>
          </Card>
        </div>
      </div>
    </div>
  );
};
