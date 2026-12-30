-- CityPulse refined warehouse: duckdb
-- BigQuery keys are informational, not enforced.
-- BigQuery business checks require SQL validation.
CREATE TABLE IF NOT EXISTS citypulse_refined.trips (
    trip_id VARCHAR NOT NULL,
    booking_id VARCHAR,
    rider_id VARCHAR,
    driver_id VARCHAR,
    vehicle_id VARCHAR,
    pickup_zone VARCHAR,
    drop_zone VARCHAR,
    booking_time TIMESTAMPTZ,
    trip_start_time TIMESTAMPTZ,
    trip_end_time TIMESTAMPTZ,
    trip_status VARCHAR,
    expected_fare DECIMAL(18,2),
    booking_channel VARCHAR,
    driver_arrival_time TIMESTAMPTZ,
    batch_id VARCHAR,
    record_hash VARCHAR,
    updated_at TIMESTAMPTZ,
    PRIMARY KEY (trip_id),
    CHECK (expected_fare >= 0),
    CHECK (trip_status IN ('BOOKED', 'DRIVER_ASSIGNED', 'ARRIVED', 'STARTED', 'COMPLETED', 'CANCELLED')),
    CHECK (trip_end_time >= trip_start_time)
);

CREATE TABLE IF NOT EXISTS citypulse_refined.gps_events (
    event_id VARCHAR NOT NULL,
    trip_id VARCHAR,
    vehicle_id VARCHAR,
    event_time TIMESTAMPTZ,
    latitude DOUBLE,
    longitude DOUBLE,
    speed_kmph DOUBLE,
    heading DOUBLE,
    device_id VARCHAR,
    publish_time TIMESTAMPTZ,
    processing_time TIMESTAMPTZ,
    batch_id VARCHAR,
    record_hash VARCHAR,
    updated_at TIMESTAMPTZ,
    PRIMARY KEY (event_id),
    CHECK (latitude BETWEEN -90 AND 90),
    CHECK (longitude BETWEEN -180 AND 180),
    CHECK (speed_kmph >= 0),
    CHECK (heading >= 0 AND heading < 360)
);

CREATE TABLE IF NOT EXISTS citypulse_refined.payments (
    payment_id VARCHAR NOT NULL,
    trip_id VARCHAR,
    payment_time TIMESTAMPTZ,
    amount DECIMAL(18,2),
    payment_status VARCHAR,
    payment_method VARCHAR,
    transaction_reference VARCHAR,
    batch_id VARCHAR,
    record_hash VARCHAR,
    updated_at TIMESTAMPTZ,
    PRIMARY KEY (payment_id),
    CHECK (amount >= 0)
);

CREATE TABLE IF NOT EXISTS citypulse_refined.vehicles (
    vehicle_id VARCHAR NOT NULL,
    vehicle_type VARCHAR,
    capacity BIGINT,
    service_zone VARCHAR,
    active_flag BOOLEAN,
    batch_id VARCHAR,
    record_hash VARCHAR,
    updated_at TIMESTAMPTZ,
    PRIMARY KEY (vehicle_id),
    CHECK (capacity > 0)
);

CREATE TABLE IF NOT EXISTS citypulse_refined.drivers (
    driver_id VARCHAR NOT NULL,
    driver_type VARCHAR,
    home_zone VARCHAR,
    active_flag BOOLEAN,
    batch_id VARCHAR,
    record_hash VARCHAR,
    updated_at TIMESTAMPTZ,
    PRIMARY KEY (driver_id)
);

CREATE TABLE IF NOT EXISTS citypulse_refined.service_incidents (
    incident_id VARCHAR NOT NULL,
    trip_id VARCHAR,
    incident_time TIMESTAMPTZ,
    incident_type VARCHAR,
    severity VARCHAR,
    resolution_status VARCHAR,
    resolution_time TIMESTAMPTZ,
    batch_id VARCHAR,
    record_hash VARCHAR,
    updated_at TIMESTAMPTZ,
    PRIMARY KEY (incident_id),
    CHECK (resolution_time >= incident_time)
);

CREATE TABLE IF NOT EXISTS citypulse_refined.trip_events (
    event_id VARCHAR NOT NULL,
    trip_id VARCHAR,
    trip_status VARCHAR,
    event_time TIMESTAMPTZ,
    publish_time TIMESTAMPTZ,
    processing_time TIMESTAMPTZ,
    source_sequence BIGINT,
    driver_id VARCHAR,
    vehicle_id VARCHAR,
    batch_id VARCHAR,
    record_hash VARCHAR,
    updated_at TIMESTAMPTZ,
    PRIMARY KEY (event_id),
    CHECK (source_sequence >= 0),
    CHECK (trip_status IN ('BOOKED', 'DRIVER_ASSIGNED', 'ARRIVED', 'STARTED', 'COMPLETED', 'CANCELLED'))
);

CREATE TABLE IF NOT EXISTS citypulse_refined.trip_lifecycle (
    trip_id VARCHAR NOT NULL,
    current_status VARCHAR,
    last_event_id VARCHAR,
    last_event_time TIMESTAMPTZ,
    last_source_sequence BIGINT,
    booked_at TIMESTAMPTZ,
    assigned_at TIMESTAMPTZ,
    arrived_at TIMESTAMPTZ,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    cancelled_at TIMESTAMPTZ,
    cancellation_stage VARCHAR,
    wait_minutes DOUBLE,
    duration_minutes DOUBLE,
    invalid_sequence BOOLEAN,
    driver_id VARCHAR,
    vehicle_id VARCHAR,
    batch_id VARCHAR,
    record_hash VARCHAR,
    updated_at TIMESTAMPTZ,
    PRIMARY KEY (trip_id),
    CHECK (wait_minutes >= 0),
    CHECK (duration_minutes >= 0),
    CHECK (current_status IN ('BOOKED', 'DRIVER_ASSIGNED', 'ARRIVED', 'STARTED', 'COMPLETED', 'CANCELLED'))
);

CREATE TABLE IF NOT EXISTS citypulse_refined.rejected_events (
    rejection_id VARCHAR NOT NULL,
    source_table VARCHAR,
    business_key VARCHAR,
    reason_code VARCHAR,
    reason_detail VARCHAR,
    raw_payload VARCHAR,
    rejected_at TIMESTAMPTZ,
    batch_id VARCHAR,
    record_hash VARCHAR,
    updated_at TIMESTAMPTZ,
    PRIMARY KEY (rejection_id)
);

CREATE TABLE IF NOT EXISTS citypulse_refined.processing_runs (
    run_id VARCHAR NOT NULL,
    pipeline_stage VARCHAR,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    status VARCHAR,
    input_count BIGINT,
    output_count BIGINT,
    rejected_count BIGINT,
    duplicate_count BIGINT,
    error_message VARCHAR,
    batch_id VARCHAR,
    record_hash VARCHAR,
    updated_at TIMESTAMPTZ,
    PRIMARY KEY (run_id),
    CHECK (input_count >= 0),
    CHECK (output_count >= 0),
    CHECK (rejected_count >= 0),
    CHECK (duplicate_count >= 0)
);
