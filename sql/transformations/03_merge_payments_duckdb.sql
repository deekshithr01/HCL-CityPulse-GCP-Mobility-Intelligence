MERGE INTO citypulse_refined.payments AS target

USING valid_unique_payments AS source

ON target.payment_id = source.payment_id

WHEN MATCHED AND (
    source.typed_payment_time > target.payment_time
    OR target.payment_time IS NULL
)

THEN UPDATE SET
    trip_id = source.trip_id,
    payment_time = source.typed_payment_time,
    amount = source.typed_amount,
    payment_status = source.payment_status,
    payment_method = source.payment_method,
    transaction_reference = source.transaction_reference,
    batch_id = source.batch_id,
    record_hash = source.record_hash,
    updated_at = CURRENT_TIMESTAMP

WHEN NOT MATCHED THEN

INSERT (
    payment_id,
    trip_id,
    payment_time,
    amount,
    payment_status,
    payment_method,
    transaction_reference,
    batch_id,
    record_hash,
    updated_at
)

VALUES (
    source.payment_id,
    source.trip_id,
    source.typed_payment_time,
    source.typed_amount,
    source.payment_status,
    source.payment_method,
    source.transaction_reference,
    source.batch_id,
    source.record_hash,
    CURRENT_TIMESTAMP
);
