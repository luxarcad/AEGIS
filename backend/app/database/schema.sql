
-- ==========================================
-- AEGIS DATABASE SCHEMA
-- Version: 0.1.0
-- ==========================================

CREATE TABLE IF NOT EXISTS system_metrics (
    id BIGSERIAL PRIMARY KEY,

    server_id VARCHAR(150) NOT NULL,

    recorded_at TIMESTAMPTZ NOT NULL,

    cpu_percent DOUBLE PRECISION NOT NULL,

    ram_percent DOUBLE PRECISION NOT NULL,
    ram_total_bytes BIGINT NOT NULL,
    ram_available_bytes BIGINT NOT NULL,

    disk_percent DOUBLE PRECISION NOT NULL,
    disk_total_bytes BIGINT NOT NULL,
    disk_free_bytes BIGINT NOT NULL,

    swap_percent DOUBLE PRECISION NOT NULL,

    uptime_seconds BIGINT NOT NULL,

    network_sent_bytes BIGINT NOT NULL,
    network_recv_bytes BIGINT NOT NULL,

    services JSONB NOT NULL DEFAULT '{}'::jsonb
);


CREATE INDEX IF NOT EXISTS idx_metrics_server_time
ON system_metrics (
    server_id,
    recorded_at DESC,
    id DESC
);


CREATE TABLE IF NOT EXISTS system_logs (
    id BIGSERIAL PRIMARY KEY,

    server_id VARCHAR(150) NOT NULL,

    recorded_at TIMESTAMPTZ NOT NULL,

    source VARCHAR(100) NOT NULL,

    service VARCHAR(255),

    severity VARCHAR(20) NOT NULL,

    message TEXT NOT NULL,

    journal_cursor TEXT,

    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (server_id, journal_cursor)
);


CREATE INDEX IF NOT EXISTS idx_logs_server_time
ON system_logs (
    server_id,
    recorded_at DESC,
    id DESC
);


CREATE INDEX IF NOT EXISTS idx_logs_severity
ON system_logs (severity);


CREATE TABLE IF NOT EXISTS system_events (
    id BIGSERIAL PRIMARY KEY,

    server_id VARCHAR(150) NOT NULL,

    agent VARCHAR(100) NOT NULL,

    event_type VARCHAR(100) NOT NULL,

    severity VARCHAR(20) NOT NULL,

    message TEXT NOT NULL,

    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


CREATE INDEX IF NOT EXISTS idx_events_server_time
ON system_events (
    server_id,
    created_at DESC,
    id DESC
);


CREATE TABLE IF NOT EXISTS alert_states (
    server_id VARCHAR(150) NOT NULL,

    rule_id VARCHAR(255) NOT NULL,

    is_active BOOLEAN NOT NULL,

    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    PRIMARY KEY (server_id, rule_id)
);
