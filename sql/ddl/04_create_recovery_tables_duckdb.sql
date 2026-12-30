CREATE TABLE IF NOT EXISTS citypulse_mart.payment_processing_summary (
    payment_date DATE PRIMARY KEY,
    payment_count BIGINT NOT NULL,
    payment_amount DECIMAL(38,2) NOT NULL,
    published_at TIMESTAMPTZ NOT NULL,
    CHECK (payment_count >= 0)
);

CREATE TABLE IF NOT EXISTS citypulse_refined.pipeline_checkpoints (
    batch_id VARCHAR PRIMARY KEY,
    refined_status VARCHAR NOT NULL,
    mart_status VARCHAR NOT NULL,
    pipeline_status VARCHAR NOT NULL,
    attempt_count BIGINT NOT NULL,
    last_error VARCHAR,
    updated_at TIMESTAMPTZ NOT NULL,
    CHECK (attempt_count >= 1)
);
