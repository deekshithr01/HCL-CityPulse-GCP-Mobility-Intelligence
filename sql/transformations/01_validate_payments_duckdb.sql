CREATE OR REPLACE TEMP VIEW payment_validation AS

WITH typed AS (
    SELECT
        *,
        TRY_CAST(amount AS DECIMAL(18,2)) AS typed_amount,
        TRY_CAST(payment_time AS TIMESTAMPTZ) AS typed_payment_time
    FROM citypulse_raw.payments
),

validated AS (
    SELECT
        *,
        CASE
            WHEN payment_id IS NULL
                OR TRIM(payment_id) = ''
                THEN 'MISSING_PAYMENT_ID'

            WHEN trip_id IS NULL
                OR TRIM(trip_id) = ''
                THEN 'MISSING_TRIP_ID'

            WHEN typed_payment_time IS NULL
                THEN 'INVALID_PAYMENT_TIME'

            WHEN typed_amount IS NULL
                THEN 'INVALID_AMOUNT'

            WHEN typed_amount < 0
                THEN 'NEGATIVE_AMOUNT'

            ELSE NULL
        END AS reason_code
    FROM typed
)

SELECT *
FROM validated;


CREATE OR REPLACE TEMP VIEW payment_deduplication AS

SELECT
    *,
    ROW_NUMBER() OVER (
        PARTITION BY payment_id
        ORDER BY
            typed_payment_time DESC,
            ingestion_timestamp DESC,
            batch_id DESC,
            source_file DESC,
            source_row_number DESC,
            record_hash DESC
    ) AS row_rank

FROM payment_validation

WHERE reason_code IS NULL;


CREATE OR REPLACE TEMP VIEW valid_unique_payments AS

SELECT *
FROM payment_deduplication
WHERE row_rank = 1;


CREATE OR REPLACE TEMP VIEW duplicate_payments AS

SELECT *
FROM payment_deduplication
WHERE row_rank > 1;


CREATE OR REPLACE TEMP VIEW invalid_payments AS

SELECT *
FROM payment_validation
WHERE reason_code IS NOT NULL;
