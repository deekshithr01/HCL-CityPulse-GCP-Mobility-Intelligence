MERGE INTO citypulse_refined.trip_lifecycle AS target

USING lifecycle_stage AS source

ON target.trip_id = source.trip_id

WHEN MATCHED AND (

    target.last_event_time IS NULL

    OR source.last_event_time > target.last_event_time

    OR (
        source.last_event_time = target.last_event_time
        AND source.last_source_sequence >
            target.last_source_sequence
    )

    OR (
        source.last_event_time = target.last_event_time
        AND source.last_source_sequence =
            target.last_source_sequence
        AND source.last_event_id >= target.last_event_id
    )

)

AND (
    target.current_status NOT IN ('COMPLETED', 'CANCELLED')
    OR target.current_status = source.current_status
)

THEN UPDATE SET
    current_status = source.current_status,
    last_event_id = source.last_event_id,
    last_event_time = source.last_event_time,
    last_source_sequence = source.last_source_sequence,
    booked_at = source.booked_at,
    assigned_at = source.assigned_at,
    arrived_at = source.arrived_at,
    started_at = source.started_at,
    completed_at = source.completed_at,
    cancelled_at = source.cancelled_at,
    cancellation_stage = source.cancellation_stage,
    wait_minutes = source.wait_minutes,
    duration_minutes = source.duration_minutes,
    invalid_sequence = source.invalid_sequence,
    driver_id = source.driver_id,
    vehicle_id = source.vehicle_id,
    updated_at = CURRENT_TIMESTAMP

WHEN NOT MATCHED THEN

INSERT (
    trip_id,
    current_status,
    last_event_id,
    last_event_time,
    last_source_sequence,
    booked_at,
    assigned_at,
    arrived_at,
    started_at,
    completed_at,
    cancelled_at,
    cancellation_stage,
    wait_minutes,
    duration_minutes,
    invalid_sequence,
    driver_id,
    vehicle_id,
    updated_at
)

VALUES (
    source.trip_id,
    source.current_status,
    source.last_event_id,
    source.last_event_time,
    source.last_source_sequence,
    source.booked_at,
    source.assigned_at,
    source.arrived_at,
    source.started_at,
    source.completed_at,
    source.cancelled_at,
    source.cancellation_stage,
    source.wait_minutes,
    source.duration_minutes,
    source.invalid_sequence,
    source.driver_id,
    source.vehicle_id,
    CURRENT_TIMESTAMP
);
