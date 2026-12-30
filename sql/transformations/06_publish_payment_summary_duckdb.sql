DELETE FROM citypulse_mart.payment_processing_summary;

INSERT INTO citypulse_mart.payment_processing_summary (
    payment_date,
    payment_count,
    payment_amount,
    published_at
)

SELECT
    CAST(payment_time AT TIME ZONE 'UTC' AS DATE),
    COUNT(*),
    SUM(amount),
    CURRENT_TIMESTAMP

FROM citypulse_refined.payments

GROUP BY 1;
