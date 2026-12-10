-- HK LearnMate Phase 2.1 Migration (003): First-class Independent Exercises

CREATE TABLE IF NOT EXISTS exercises (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exercise_key TEXT NOT NULL UNIQUE,
    module_id INTEGER NOT NULL,
    topic_id INTEGER,
    order_index INTEGER NOT NULL CHECK (order_index > 0),
    exercise_type TEXT NOT NULL
        CHECK (exercise_type IN ('live_practical', 'assignment', 'final_capstone', 'topic_exercise')),
    title TEXT NOT NULL,
    instructions TEXT NOT NULL DEFAULT '',
    tools_required TEXT NOT NULL DEFAULT '',
    source_tag TEXT NOT NULL DEFAULT 'flm_syllabus',
    UNIQUE (module_id, order_index),
    FOREIGN KEY (module_id) REFERENCES modules (id) ON DELETE CASCADE,
    FOREIGN KEY (topic_id) REFERENCES topics (id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_exercises_module_id ON exercises (module_id);
CREATE INDEX IF NOT EXISTS idx_exercises_topic_id ON exercises (topic_id);
CREATE INDEX IF NOT EXISTS idx_exercises_type ON exercises (exercise_type);

-- Preserve legacy module-scoped exercise progress rows for backfill during seed.
ALTER TABLE exercise_progress RENAME TO exercise_progress_legacy;

CREATE TABLE IF NOT EXISTS exercise_progress (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exercise_id INTEGER NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'not_started'
        CHECK (status IN ('not_started', 'in_progress', 'completed')),
    personal_notes TEXT NOT NULL DEFAULT '',
    started_at TEXT,
    completed_at TEXT,
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (exercise_id) REFERENCES exercises (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_exercise_progress_status ON exercise_progress (status);
