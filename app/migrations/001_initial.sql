-- EduGuard AI initial schema (SQLite)
-- Every private record has an owner_id; all queries filter by it.

CREATE TABLE users (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    email               TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    full_name           TEXT    NOT NULL,
    password_hash       TEXT    NOT NULL,
    recovery_code_hash  TEXT,
    role                TEXT    NOT NULL DEFAULT 'advisor' CHECK (role IN ('advisor', 'admin')),
    language            TEXT    NOT NULL DEFAULT 'en' CHECK (language IN ('en', 'bn')),
    theme               TEXT    NOT NULL DEFAULT 'system' CHECK (theme IN ('system', 'light', 'dark')),
    is_active           INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    session_version     INTEGER NOT NULL DEFAULT 1,
    created_at          TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at          TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    last_login_at       TEXT
);

CREATE TABLE batches (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    public_id    TEXT    NOT NULL UNIQUE,
    owner_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    filename     TEXT    NOT NULL,
    row_count    INTEGER NOT NULL DEFAULT 0,
    error_count  INTEGER NOT NULL DEFAULT 0,
    created_at   TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
CREATE INDEX idx_batches_owner ON batches(owner_id, created_at DESC);

CREATE TABLE assessments (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    public_id       TEXT    NOT NULL UNIQUE,
    owner_id        INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    batch_id        INTEGER REFERENCES batches(id) ON DELETE SET NULL,
    student_ref     TEXT    NOT NULL,
    inputs_json     TEXT    NOT NULL,
    predicted_class TEXT    NOT NULL CHECK (predicted_class IN ('Dropout', 'Enrolled', 'Graduate')),
    p_dropout       REAL    NOT NULL CHECK (p_dropout BETWEEN 0 AND 1),
    p_enrolled      REAL    NOT NULL CHECK (p_enrolled BETWEEN 0 AND 1),
    p_graduate      REAL    NOT NULL CHECK (p_graduate BETWEEN 0 AND 1),
    risk_band       TEXT    NOT NULL CHECK (risk_band IN ('low', 'medium', 'high')),
    factors_json    TEXT    NOT NULL,
    model_version   TEXT    NOT NULL,
    status          TEXT    NOT NULL DEFAULT 'new'
                    CHECK (status IN ('new', 'in_review', 'support_planned', 'closed')),
    notes           TEXT    NOT NULL DEFAULT '',
    created_at      TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at      TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
CREATE INDEX idx_assessments_owner_created ON assessments(owner_id, created_at DESC);
CREATE INDEX idx_assessments_owner_band    ON assessments(owner_id, risk_band);
CREATE INDEX idx_assessments_owner_status  ON assessments(owner_id, status);
CREATE INDEX idx_assessments_owner_ref     ON assessments(owner_id, student_ref);
CREATE INDEX idx_assessments_batch         ON assessments(batch_id);

CREATE TABLE case_actions (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    assessment_id  INTEGER NOT NULL REFERENCES assessments(id) ON DELETE CASCADE,
    owner_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    action_key     TEXT    NOT NULL,
    note           TEXT    NOT NULL DEFAULT '',
    status         TEXT    NOT NULL DEFAULT 'planned' CHECK (status IN ('planned', 'done')),
    due_date       TEXT,
    created_at     TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    completed_at   TEXT
);
CREATE INDEX idx_actions_assessment ON case_actions(assessment_id);
CREATE INDEX idx_actions_owner_status ON case_actions(owner_id, status);

CREATE TABLE audit_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER REFERENCES users(id) ON DELETE SET NULL,
    action      TEXT    NOT NULL,
    entity      TEXT    NOT NULL DEFAULT '',
    entity_id   TEXT    NOT NULL DEFAULT '',
    detail      TEXT    NOT NULL DEFAULT '',
    created_at  TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
CREATE INDEX idx_audit_created ON audit_log(created_at DESC);
CREATE INDEX idx_audit_user ON audit_log(user_id, created_at DESC);

CREATE TABLE rate_limits (
    bucket        TEXT    PRIMARY KEY,
    window_start  INTEGER NOT NULL,
    hits          INTEGER NOT NULL
);
