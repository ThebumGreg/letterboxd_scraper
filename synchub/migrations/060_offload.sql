-- Offload batches: whole folders of the library moved (copied exactly, then the original deleted only after the verify gate and a yes) to another share, a few at a time, at night.
CREATE TABLE offload_batch (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    source_root TEXT NOT NULL,
    folder TEXT NOT NULL DEFAULT '',                 -- only files under this folder of the source share ('' = the whole share)
    dest_root TEXT NOT NULL,
    profile_id INTEGER NOT NULL,                     -- always the built-in "Move only" profile
    status TEXT NOT NULL DEFAULT 'running',          -- running | paused | review (pilot finished, waiting for a person) | done | stopped
    pilot_limit INTEGER,                             -- NULL once the whole folder is released
    created_at TEXT NOT NULL,
    created_by TEXT,
    finished_at TEXT,
    snapshot_confirmed_at TEXT,                      -- a person ticked "I took a snapshot of the NAS after the copies were verified"
    snapshot_confirmed_by TEXT
);
ALTER TABLE library_file ADD COLUMN offload_batch_id INTEGER;
ALTER TABLE library_file ADD COLUMN offload_queued_at TEXT;
ALTER TABLE library_file ADD COLUMN offload_night TEXT;   -- the date the night's window opened when this file's job was released (for the GB-per-night cap)
CREATE INDEX ix_library_file_offload ON library_file (offload_batch_id);
