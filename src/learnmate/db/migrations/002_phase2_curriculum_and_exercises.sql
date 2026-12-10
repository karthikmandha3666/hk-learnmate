-- HK LearnMate Phase 2 Migration (002): Syllabus Metadata & Exercise Progress

ALTER TABLE modules ADD COLUMN practical_exercise TEXT NOT NULL DEFAULT '';
ALTER TABLE modules ADD COLUMN assignment_text TEXT NOT NULL DEFAULT '';
ALTER TABLE modules ADD COLUMN tools_required TEXT NOT NULL DEFAULT '';
ALTER TABLE modules ADD COLUMN syllabus_items_json TEXT NOT NULL DEFAULT '[]';
ALTER TABLE modules ADD COLUMN source_tag TEXT NOT NULL DEFAULT 'flm_syllabus';

ALTER TABLE topics ADD COLUMN learning_objectives_json TEXT NOT NULL DEFAULT '[]';
ALTER TABLE topics ADD COLUMN key_concepts_json TEXT NOT NULL DEFAULT '[]';
ALTER TABLE topics ADD COLUMN assignment_info TEXT NOT NULL DEFAULT '';
ALTER TABLE topics ADD COLUMN tools_required TEXT NOT NULL DEFAULT '';
ALTER TABLE topics ADD COLUMN content_source TEXT NOT NULL DEFAULT 'draft_learning_material';

CREATE TABLE IF NOT EXISTS exercise_progress (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    module_id INTEGER NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'not_started'
        CHECK (status IN ('not_started', 'in_progress', 'completed')),
    personal_notes TEXT NOT NULL DEFAULT '',
    started_at TEXT,
    completed_at TEXT,
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (module_id) REFERENCES modules (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_exercise_progress_status ON exercise_progress (status);
