CREATE TABLE record_ids (
    record_id TEXT PRIMARY KEY,
    record_type TEXT NOT NULL,
    created_at_utc TEXT NOT NULL
);

CREATE TABLE record_versions (
    record_id TEXT NOT NULL REFERENCES record_ids(record_id),
    version INTEGER NOT NULL CHECK (version > 0),
    schema_version TEXT NOT NULL,
    created_at_utc TEXT NOT NULL,
    source TEXT NOT NULL,
    run_id TEXT REFERENCES record_ids(record_id),
    parent_id TEXT REFERENCES record_ids(record_id),
    provenance_json TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    payload_sha256 TEXT NOT NULL,
    record_sha256 TEXT NOT NULL,
    PRIMARY KEY (record_id, version)
);

CREATE TABLE events (
    event_id TEXT PRIMARY KEY,
    sequence INTEGER NOT NULL UNIQUE CHECK (sequence > 0),
    event_type TEXT NOT NULL,
    schema_version TEXT NOT NULL,
    timestamp_utc TEXT NOT NULL,
    monotonic_ns INTEGER CHECK (monotonic_ns IS NULL OR monotonic_ns >= 0),
    run_id TEXT REFERENCES record_ids(record_id),
    episode_id TEXT REFERENCES record_ids(record_id),
    step_id TEXT REFERENCES record_ids(record_id),
    frame_id TEXT REFERENCES record_ids(record_id),
    branch_id TEXT REFERENCES record_ids(record_id),
    correlation_id TEXT,
    source TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('debug','info','warning','error','critical')),
    provenance_json TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    payload_sha256 TEXT NOT NULL,
    input_sha256 TEXT NOT NULL,
    previous_hash TEXT NOT NULL,
    event_sha256 TEXT NOT NULL
);

CREATE INDEX events_run_sequence_idx ON events(run_id, sequence);
CREATE INDEX events_episode_sequence_idx ON events(episode_id, sequence);
CREATE INDEX events_type_sequence_idx ON events(event_type, sequence);
CREATE INDEX record_versions_type_id_idx ON record_ids(record_type, record_id);
CREATE INDEX record_versions_run_idx ON record_versions(run_id, record_id, version);

CREATE TABLE blobs (
    sha256 TEXT PRIMARY KEY,
    relative_path TEXT NOT NULL UNIQUE,
    size_bytes INTEGER NOT NULL CHECK (size_bytes >= 0),
    media_type TEXT NOT NULL,
    retention_class TEXT NOT NULL,
    access_namespace TEXT NOT NULL,
    created_at_utc TEXT NOT NULL,
    source TEXT NOT NULL,
    provenance_json TEXT NOT NULL
);

CREATE TRIGGER record_ids_no_update BEFORE UPDATE ON record_ids
BEGIN SELECT RAISE(ABORT, 'record_ids is append-only'); END;
CREATE TRIGGER record_ids_no_delete BEFORE DELETE ON record_ids
BEGIN SELECT RAISE(ABORT, 'record_ids is append-only'); END;
CREATE TRIGGER record_versions_no_update BEFORE UPDATE ON record_versions
BEGIN SELECT RAISE(ABORT, 'record_versions is append-only'); END;
CREATE TRIGGER record_versions_no_delete BEFORE DELETE ON record_versions
BEGIN SELECT RAISE(ABORT, 'record_versions is append-only'); END;
CREATE TRIGGER events_no_update BEFORE UPDATE ON events
BEGIN SELECT RAISE(ABORT, 'events is append-only'); END;
CREATE TRIGGER events_no_delete BEFORE DELETE ON events
BEGIN SELECT RAISE(ABORT, 'events is append-only'); END;
CREATE TRIGGER blobs_no_update BEFORE UPDATE ON blobs
BEGIN SELECT RAISE(ABORT, 'blobs is append-only'); END;
CREATE TRIGGER blobs_no_delete BEFORE DELETE ON blobs
BEGIN SELECT RAISE(ABORT, 'blobs is append-only'); END;
