MERGE INTO citypulse_refined.rejected_events AS target

USING (

    SELECT
        SHA256(
            CONCAT_WS(
                '|',
                'payments',
                COALESCE(record_hash, SHA256(raw_payload)),
                reason_code
            )
        ) AS rejection_id,

        'payments' AS source_table,

        payment_id AS business_key,

        reason_code,

        'Payment record failed warehouse validation'
            AS reason_detail,

        raw_payload,

        batch_id,

        record_hash

    FROM invalid_payments

    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY
            COALESCE(record_hash, SHA256(raw_payload)),
            reason_code
        ORDER BY
            ingestion_timestamp DESC NULLS LAST,
            batch_id DESC NULLS LAST,
            source_row_number DESC NULLS LAST
    ) = 1

) AS source

ON target.rejection_id = source.rejection_id

WHEN NOT MATCHED THEN

INSERT (
    rejection_id,
    source_table,
    business_key,
    reason_code,
    reason_detail,
    raw_payload,
    rejected_at,
    batch_id,
    record_hash,
    updated_at
)

VALUES (
    source.rejection_id,
    source.source_table,
    source.business_key,
    source.reason_code,
    source.reason_detail,
    source.raw_payload,
    CURRENT_TIMESTAMP,
    source.batch_id,
    source.record_hash,
    CURRENT_TIMESTAMP
);
