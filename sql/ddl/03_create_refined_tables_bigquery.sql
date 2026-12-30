-- CityPulse refined warehouse: bigquery
-- BigQuery keys are informational, not enforced.
-- BigQuery business checks require SQL validation.
CREATE TABLE IF NOT EXISTS `PROJECT_ID.citypulse_refined.trips` (
    trip_id STRING NOT NULL,
    booking_id STRING,
    rider_id STRING,
    driver_id STRING,
    vehicle_id STRING,
    pickup_zone STRING,
    drop_zone STRING,
    booking_time TIMESTAMP,
    trip_start_time TIMESTAMP,
    trip_end_time TIMESTAMP,
    trip_status STRING,
    expected_fare NUMERIC,
    booking_channel STRING,
    driver_arrival_time TIMESTAMP,
    batch_id STRING,
    record_hash STRING,
    updated_at TIMESTAMP,
    PRIMARY KEY (trip_id) NOT ENFORCED
)
PARTITION BY DATE(booking_time)
CLUSTER BY trip_id;

CREATE TABLE IF NOT EXISTS `PROJECT_ID.citypulse_refined.gps_events` (
    event_id STRING NOT NULL,
    trip_id STRING,
    vehicle_id STRING,
    event_time TIMESTAMP,
    latitude FLOAT64,
    longitude FLOAT64,
    speed_kmph FLOAT64,
    heading FLOAT64,
    device_id STRING,
    publish_time TIMESTAMP,
    processing_time TIMESTAMP,
    batch_id STRING,
    record_hash STRING,
    updated_at TIMESTAMP,
    PRIMARY KEY (event_id) NOT ENFORCED
)
PARTITION BY DATE(event_time)
CLUSTER BY trip_id, event_id;

CREATE TABLE IF NOT EXISTS `PROJECT_ID.citypulse_refined.payments` (
    payment_id STRING NOT NULL,
    trip_id STRING,
    payment_time TIMESTAMP,
    amount NUMERIC,
    payment_status STRING,
    payment_method STRING,
    transaction_reference STRING,
    batch_id STRING,
    record_hash STRING,
    updated_at TIMESTAMP,
    PRIMARY KEY (payment_id) NOT ENFORCED
)
PARTITION BY DATE(payment_time)
CLUSTER BY trip_id, payment_id;

CREATE TABLE IF NOT EXISTS `PROJECT_ID.citypulse_refined.vehicles` (
    vehicle_id STRING NOT NULL,
    vehicle_type STRING,
    capacity INT64,
    service_zone STRING,
    active_flag BOOL,
    batch_id STRING,
    record_hash STRING,
    updated_at TIMESTAMP,
    PRIMARY KEY (vehicle_id) NOT ENFORCED
)
CLUSTER BY vehicle_id;

CREATE TABLE IF NOT EXISTS `PROJECT_ID.citypulse_refined.drivers` (
    driver_id STRING NOT NULL,
    driver_type STRING,
    home_zone STRING,
    active_flag BOOL,
    batch_id STRING,
    record_hash STRING,
    updated_at TIMESTAMP,
    PRIMARY KEY (driver_id) NOT ENFORCED
)
CLUSTER BY driver_id;

CREATE TABLE IF NOT EXISTS `PROJECT_ID.citypulse_refined.service_incidents` (
    incident_id STRING NOT NULL,
    trip_id STRING,
    incident_time TIMESTAMP,
    incident_type STRING,
    severity STRING,
    resolution_status STRING,
    resolution_time TIMESTAMP,
    batch_id STRING,
    record_hash STRING,
    updated_at TIMESTAMP,
    PRIMARY KEY (incident_id) NOT ENFORCED
)
PARTITION BY DATE(incident_time)
CLUSTER BY trip_id, incident_id;

CREATE TABLE IF NOT EXISTS `PROJECT_ID.citypulse_refined.trip_events` (
    event_id STRING NOT NULL,
    trip_id STRING,
    trip_status STRING,
    event_time TIMESTAMP,
    publish_time TIMESTAMP,
    processing_time TIMESTAMP,
    source_sequence INT64,
    driver_id STRING,
    vehicle_id STRING,
    batch_id STRING,
    record_hash STRING,
    updated_at TIMESTAMP,
    PRIMARY KEY (event_id) NOT ENFORCED
)
PARTITION BY DATE(event_time)
CLUSTER BY trip_id, event_id;

CREATE TABLE IF NOT EXISTS `PROJECT_ID.citypulse_refined.trip_lifecycle` (
    trip_id STRING NOT NULL,
    current_status STRING,
    last_event_id STRING,
    last_event_time TIMESTAMP,
    last_source_sequence INT64,
    booked_at TIMESTAMP,
    assigned_at TIMESTAMP,
    arrived_at TIMESTAMP,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    cancelled_at TIMESTAMP,
    cancellation_stage STRING,
    wait_minutes FLOAT64,
    duration_minutes FLOAT64,
    invalid_sequence BOOL,
    driver_id STRING,
    vehicle_id STRING,
    batch_id STRING,
    record_hash STRING,
    updated_at TIMESTAMP,
    PRIMARY KEY (trip_id) NOT ENFORCED
)
PARTITION BY DATE(last_event_time)
CLUSTER BY trip_id;

CREATE TABLE IF NOT EXISTS `PROJECT_ID.citypulse_refined.rejected_events` (
    rejection_id STRING NOT NULL,
    source_table STRING,
    business_key STRING,
    reason_code STRING,
    reason_detail STRING,
    raw_payload STRING,
    rejected_at TIMESTAMP,
    batch_id STRING,
    record_hash STRING,
    updated_at TIMESTAMP,
    PRIMARY KEY (rejection_id) NOT ENFORCED
)
PARTITION BY DATE(rejected_at)
CLUSTER BY rejection_id;

CREATE TABLE IF NOT EXISTS `PROJECT_ID.citypulse_refined.processing_runs` (
    run_id STRING NOT NULL,
    pipeline_stage STRING,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    status STRING,
    input_count INT64,
    output_count INT64,
    rejected_count INT64,
    duplicate_count INT64,
    error_message STRING,
    batch_id STRING,
    record_hash STRING,
    updated_at TIMESTAMP,
    PRIMARY KEY (run_id) NOT ENFORCED
)
PARTITION BY DATE(started_at)
CLUSTER BY run_id;
