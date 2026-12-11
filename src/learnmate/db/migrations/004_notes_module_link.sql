-- HK LearnMate Phase 4 Migration (004): Module-level Note Association

ALTER TABLE notes ADD COLUMN module_id INTEGER REFERENCES modules (id) ON DELETE SET NULL;

CREATE INDEX IF NOT EXISTS idx_notes_module_id ON notes (module_id);
