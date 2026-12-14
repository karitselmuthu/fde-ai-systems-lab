-- Enable pgvector extension for local retrieval and embedding experiments
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS audit_events (
    event_id TEXT PRIMARY KEY,
    correlation_id TEXT NOT NULL,
    tenant_id TEXT NOT NULL,
    component TEXT NOT NULL,
    event_type TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    payload JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_audit_events_tenant_corr
    ON audit_events (tenant_id, correlation_id);

CREATE TABLE IF NOT EXISTS review_items (
    review_id TEXT PRIMARY KEY,
    correlation_id TEXT NOT NULL,
    tenant_id TEXT NOT NULL,
    document_id TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    reasons JSONB NOT NULL DEFAULT '[]'::jsonb,
    flagged_fields JSONB NOT NULL DEFAULT '[]'::jsonb,
    proposed_extraction JSONB NOT NULL DEFAULT '{}'::jsonb,
    validation_issues JSONB NOT NULL DEFAULT '[]'::jsonb,
    reviewer TEXT,
    corrected_fields JSONB NOT NULL DEFAULT '{}'::jsonb,
    resolution_notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_review_items_tenant_status
    ON review_items (tenant_id, status);

CREATE TABLE IF NOT EXISTS policy_chunks (
    chunk_id TEXT PRIMARY KEY,
    doc_id TEXT NOT NULL,
    tenant_id TEXT NOT NULL,
    title TEXT NOT NULL,
    department TEXT NOT NULL,
    acl_groups TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    sensitivity TEXT NOT NULL,
    section TEXT NOT NULL,
    text TEXT NOT NULL,
    embedding vector(384)
);

CREATE INDEX IF NOT EXISTS idx_policy_chunks_tenant
    ON policy_chunks (tenant_id);

CREATE INDEX IF NOT EXISTS idx_policy_chunks_acl_gin
    ON policy_chunks USING GIN (acl_groups);
