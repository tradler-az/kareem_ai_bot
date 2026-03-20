-- ═══════════════════════════════════════════════════════════
-- KAREEM AI — PostgreSQL Database Schema
-- Run on first startup to create all tables and indexes
-- ═══════════════════════════════════════════════════════════

-- Enable extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "vector";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";  -- For fuzzy text search

-- ─── USERS ────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email           VARCHAR(255) UNIQUE NOT NULL,
    username        VARCHAR(100) NOT NULL,
    password_hash   VARCHAR(255) NOT NULL,
    role            VARCHAR(50) NOT NULL DEFAULT 'user',
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    is_verified     BOOLEAN NOT NULL DEFAULT FALSE,
    mfa_secret      VARCHAR(255),
    mfa_enabled     BOOLEAN DEFAULT FALSE,
    last_login      TIMESTAMPTZ,
    login_count     INTEGER DEFAULT 0,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    deleted_at      TIMESTAMPTZ  -- soft delete for GDPR
);

CREATE INDEX idx_users_email      ON users(email);
CREATE INDEX idx_users_active     ON users(is_active, deleted_at);
COMMENT ON TABLE users IS 'User accounts with RBAC and MFA support';

-- ─── USER PREFERENCES ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS user_preferences (
    user_id         UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    display_name    VARCHAR(255),
    timezone        VARCHAR(100) DEFAULT 'UTC',
    language        VARCHAR(10)  DEFAULT 'en',
    tone_preference VARCHAR(50)  DEFAULT 'balanced',
    voice_enabled   BOOLEAN DEFAULT FALSE,
    pc_control      BOOLEAN DEFAULT FALSE,
    notifications   JSONB DEFAULT '{"email": true, "push": true, "proactive": true}'::jsonb,
    privacy         JSONB DEFAULT '{"analytics": false, "cloud_sync": true}'::jsonb,
    preferences     JSONB DEFAULT '{}'::jsonb,
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

-- ─── SESSIONS ─────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS sessions (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title           VARCHAR(500),
    message_count   INTEGER DEFAULT 0,
    total_tokens    INTEGER DEFAULT 0,
    avg_latency_ms  FLOAT,
    started_at      TIMESTAMPTZ DEFAULT NOW(),
    last_active_at  TIMESTAMPTZ DEFAULT NOW(),
    ended_at        TIMESTAMPTZ,
    metadata        JSONB DEFAULT '{}'::jsonb
);

CREATE INDEX idx_sessions_user    ON sessions(user_id, last_active_at DESC);
CREATE INDEX idx_sessions_active  ON sessions(user_id) WHERE ended_at IS NULL;

-- ─── EPISODIC MEMORIES ────────────────────────────────────────
CREATE TABLE IF NOT EXISTS episodic_memories (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id             UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    session_id          UUID REFERENCES sessions(id) ON DELETE SET NULL,
    user_input          TEXT NOT NULL,
    assistant_response  TEXT NOT NULL,
    summary             TEXT,                 -- Short summary for quick retrieval
    intent              VARCHAR(100),
    emotion             VARCHAR(100),
    sentiment_score     FLOAT,
    importance          FLOAT DEFAULT 0.5,    -- 0.0 - 1.0, used for memory decay
    access_count        INTEGER DEFAULT 0,    -- How often this memory was accessed
    last_accessed       TIMESTAMPTZ,
    metadata            JSONB DEFAULT '{}'::jsonb,
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_episodic_user        ON episodic_memories(user_id, created_at DESC);
CREATE INDEX idx_episodic_intent      ON episodic_memories(user_id, intent);
CREATE INDEX idx_episodic_importance  ON episodic_memories(user_id, importance DESC);
CREATE INDEX idx_episodic_summary_gin ON episodic_memories USING GIN(to_tsvector('english', summary));
COMMENT ON TABLE episodic_memories IS 'Timeline of all user-Kareem interactions (episodic memory)';

-- ─── KNOWLEDGE DOCUMENTS ──────────────────────────────────────
CREATE TABLE IF NOT EXISTS knowledge_documents (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title       VARCHAR(500),
    source      VARCHAR(1000),
    doc_type    VARCHAR(50),       -- pdf, text, code, web, etc.
    chunk_count INTEGER DEFAULT 0,
    file_size   BIGINT,
    checksum    VARCHAR(64),       -- MD5 hash for dedup
    status      VARCHAR(50) DEFAULT 'pending',  -- pending|processing|indexed|failed
    error       TEXT,
    metadata    JSONB DEFAULT '{}'::jsonb,
    created_at  TIMESTAMPTZ DEFAULT NOW(),
    indexed_at  TIMESTAMPTZ
);

CREATE INDEX idx_docs_user    ON knowledge_documents(user_id, created_at DESC);
CREATE INDEX idx_docs_status  ON knowledge_documents(status);
CREATE INDEX idx_docs_type    ON knowledge_documents(user_id, doc_type);

-- ─── TASKS ────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS tasks (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title       TEXT NOT NULL,
    description TEXT,
    status      VARCHAR(50) DEFAULT 'pending',  -- pending|in_progress|done|cancelled
    priority    INTEGER DEFAULT 2,              -- 1=high, 2=medium, 3=low
    due_at      TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    tags        TEXT[] DEFAULT '{}',
    metadata    JSONB DEFAULT '{}'::jsonb,
    created_at  TIMESTAMPTZ DEFAULT NOW(),
    updated_at  TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_tasks_user     ON tasks(user_id, status, priority);
CREATE INDEX idx_tasks_due      ON tasks(due_at) WHERE status = 'pending';

-- ─── PC ACTIONS AUDIT LOG ────────────────────────────────────
CREATE TABLE IF NOT EXISTS pc_audit_log (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    action_type     VARCHAR(100) NOT NULL,
    description     TEXT,
    params          JSONB DEFAULT '{}'::jsonb,
    success         BOOLEAN NOT NULL,
    error_message   TEXT,
    screenshot_key  VARCHAR(500),  -- MinIO object key for screenshot
    executed_at     TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_pc_audit_user  ON pc_audit_log(user_id, executed_at DESC);
CREATE INDEX idx_pc_audit_type  ON pc_audit_log(action_type, success);

-- ─── FEEDBACK ────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS response_feedback (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    session_id      UUID,
    message_index   INTEGER,
    rating          SMALLINT CHECK (rating BETWEEN 1 AND 5),
    comment         TEXT,
    response_quality VARCHAR(50),  -- helpful|accurate|creative|fast
    improvement_note TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- ─── API KEYS ─────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS api_keys (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name            VARCHAR(255) NOT NULL,
    key_hash        VARCHAR(255) NOT NULL UNIQUE,  -- Never store plaintext
    prefix          VARCHAR(10) NOT NULL,           -- e.g., "kar_"
    permissions     TEXT[] DEFAULT '{"read", "write"}',
    last_used_at    TIMESTAMPTZ,
    expires_at      TIMESTAMPTZ,
    is_active       BOOLEAN DEFAULT TRUE,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_api_keys_hash  ON api_keys(key_hash);
CREATE INDEX idx_api_keys_user  ON api_keys(user_id, is_active);

-- ─── CONSENT RECORDS (GDPR) ──────────────────────────────────
CREATE TABLE IF NOT EXISTS consent_records (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    consent_type    VARCHAR(100) NOT NULL,  -- analytics|cloud_sync|voice|marketing
    granted         BOOLEAN NOT NULL,
    ip_address      INET,
    user_agent      TEXT,
    recorded_at     TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_consent_user   ON consent_records(user_id, consent_type);

-- ─── HELPER FUNCTIONS ─────────────────────────────────────────

-- Auto-update updated_at timestamps
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER tasks_updated_at
    BEFORE UPDATE ON tasks
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- Memory decay function (run nightly to reduce importance of old memories)
CREATE OR REPLACE FUNCTION decay_memory_importance()
RETURNS void AS $$
BEGIN
    UPDATE episodic_memories
    SET importance = GREATEST(importance * 0.95, 0.1)
    WHERE created_at < NOW() - INTERVAL '7 days'
      AND access_count = 0;
END;
$$ LANGUAGE plpgsql;

-- ─── INITIAL DATA ─────────────────────────────────────────────

-- Default admin user (change password immediately!)
INSERT INTO users (id, email, username, password_hash, role, is_active, is_verified)
VALUES (
    uuid_generate_v4(),
    'admin@kareem.ai',
    'Kareem Admin',
    '$2b$12$placeholder_change_me_immediately',
    'admin',
    true,
    true
) ON CONFLICT (email) DO NOTHING;

-- Notify completion
DO $$
BEGIN
    RAISE NOTICE '✅ Kareem AI database schema initialized successfully';
END $$;
