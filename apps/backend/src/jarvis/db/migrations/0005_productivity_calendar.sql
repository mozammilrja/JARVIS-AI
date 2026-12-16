-- Phase 9: local calendar (PROD-001). The baseline schema had no calendar table;
-- DATABASE-SCHEMA.md §calendar_events documents this addition.
CREATE TABLE calendar_events (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  starts_at TEXT NOT NULL,
  ends_at TEXT,
  all_day INTEGER NOT NULL DEFAULT 0,
  location TEXT,
  description TEXT NOT NULL DEFAULT '',
  source TEXT NOT NULL DEFAULT 'local' CHECK (source IN ('local','ics')),
  external_uid TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  UNIQUE (source, external_uid)
);
CREATE INDEX idx_calendar_starts ON calendar_events(starts_at);
ALTER TABLE tasks_reminders ADD COLUMN reminded_at TEXT;
