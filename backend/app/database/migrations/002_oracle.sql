
BEGIN;

CREATE TABLE IF NOT EXISTS oracle_diagnoses (

    event_id BIGINT PRIMARY KEY
        REFERENCES system_events(id),

    status VARCHAR(20) NOT NULL
        DEFAULT 'pending',

    model VARCHAR(150),

    attempts INTEGER NOT NULL DEFAULT 0,

    context JSONB,

    diagnosis JSONB,

    error_message TEXT,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    next_retry_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    completed_at TIMESTAMPTZ,

    CONSTRAINT valid_diagnosis_status
        CHECK (
            status IN (
                'pending',
                'processing',
                'completed',
                'failed'
            )
        ),

    CONSTRAINT valid_diagnosis_attempts
        CHECK (attempts >= 0)

);


CREATE INDEX IF NOT EXISTS idx_oracle_pending
ON oracle_diagnoses (
    status,
    next_retry_at
);


CREATE INDEX IF NOT EXISTS idx_oracle_completed
ON oracle_diagnoses (
    completed_at DESC
);


COMMIT;
