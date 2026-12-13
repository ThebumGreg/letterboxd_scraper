-- The verify gate: every check that must pass before an original is deleted, kept as a record, plus the person's approval to delete.
CREATE TABLE library_verification (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    library_file_id INTEGER NOT NULL,
    job_id          INTEGER,
    checked_at      TEXT NOT NULL,
    result          TEXT NOT NULL CHECK (result IN ('passed', 'blocked', 'failed')),   -- blocked = only something that may still happen (Jellyfin has not listed the file yet)
    checks_json     TEXT NOT NULL,                                                      -- [{"name", "status", "detail"}]
    dest_path       TEXT,
    dest_bytes      INTEGER,
    dest_sha256     TEXT
);
CREATE INDEX ix_library_verification_file ON library_verification (library_file_id, id);
ALTER TABLE library_file ADD COLUMN gate_status TEXT;          -- passed, blocked or failed (the newest check)
ALTER TABLE library_file ADD COLUMN gate_checked_at TEXT;
ALTER TABLE library_file ADD COLUMN gate_message TEXT;
ALTER TABLE library_file ADD COLUMN delete_approved_at TEXT;   -- a person said "yes, delete this original"
ALTER TABLE library_file ADD COLUMN delete_approved_by TEXT;
