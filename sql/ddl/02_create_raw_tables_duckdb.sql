-- CityPulse raw warehouse tables
-- Engine: duckdb
-- Source values preserved as strings
-- No business-key uniqueness constraints
CREATE TABLE IF NOT EXISTS citypulse_raw.trips (
    trip_id VARCHAR,
    booking_id VARCHAR,
    rider_id VARCHAR,
    driver_id VARCHAR,
    vehicle_id VARCHAR,
    pickup_zone VARCHAR,
    drop_zone VARCHAR,
    booking_time VARCHAR,
    trip_start_time VARCHAR,
    trip_end_time VARCHAR,
    trip_status VARCHAR,
    expected_fare VARCHAR,
    booking_channel VARCHAR,
    driver_arrival_time VARCHAR,
    batch_id VARCHAR,
    source_file VARCHAR,
    source_row_number BIGINT,
    ingestion_timestamp TIMESTAMPTZ,
    ingestion_date DATE,
    record_hash VARCHAR,
    schema_version VARCHAR,
    raw_payload VARCHAR
);

CREATE TABLE IF NOT EXISTS citypulse_raw.gps_events (
    event_id VARCHAR,
    trip_id VARCHAR,
    vehicle_id VARCHAR,
    event_time VARCHAR,
    latitude VARCHAR,
    longitude VARCHAR,
    speed_kmph VARCHAR,
    heading VARCHAR,
    device_id VARCHAR,
    batch_id VARCHAR,
    source_file VARCHAR,
    source_row_number BIGINT,
    ingestion_timestamp TIMESTAMPTZ,
    ingestion_date DATE,
    record_hash VARCHAR,
    schema_version VARCHAR,
    raw_payload VARCHAR
);

CREATE TABLE IF NOT EXISTS citypulse_raw.payments (
    payment_id VARCHAR,
    trip_id VARCHAR,
    payment_time VARCHAR,
    amount VARCHAR,
    payment_status VARCHAR,
    payment_method VARCHAR,
    transaction_reference VARCHAR,
    batch_id VARCHAR,
    source_file VARCHAR,
    source_row_number BIGINT,
    ingestion_timestamp TIMESTAMPTZ,
    ingestion_date DATE,
    record_hash VARCHAR,
    schema_version VARCHAR,
    raw_payload VARCHAR
);

CREATE TABLE IF NOT EXISTS citypulse_raw.vehicles (
    vehicle_id VARCHAR,
    vehicle_type VARCHAR,
    capacity VARCHAR,
    service_zone VARCHAR,
    active_flag VARCHAR,
    batch_id VARCHAR,
    source_file VARCHAR,
    source_row_number BIGINT,
    ingestion_timestamp TIMESTAMPTZ,
    ingestion_date DATE,
    record_hash VARCHAR,
    schema_version VARCHAR,
    raw_payload VARCHAR
);

CREATE TABLE IF NOT EXISTS citypulse_raw.drivers (
    driver_id VARCHAR,
    driver_type VARCHAR,
    home_zone VARCHAR,
    active_flag VARCHAR,
    batch_id VARCHAR,
    source_file VARCHAR,
    source_row_number BIGINT,
    ingestion_timestamp TIMESTAMPTZ,
    ingestion_date DATE,
    record_hash VARCHAR,
    schema_version VARCHAR,
    raw_payload VARCHAR
);

CREATE TABLE IF NOT EXISTS citypulse_raw.service_incidents (
    incident_id VARCHAR,
    trip_id VARCHAR,
    incident_time VARCHAR,
    incident_type VARCHAR,
    severity VARCHAR,
    resolution_status VARCHAR,
    resolution_time VARCHAR,
    batch_id VARCHAR,
    source_file VARCHAR,
    source_row_number BIGINT,
    ingestion_timestamp TIMESTAMPTZ,
    ingestion_date DATE,
    record_hash VARCHAR,
    schema_version VARCHAR,
    raw_payload VARCHAR
);

CREATE TABLE IF NOT EXISTS citypulse_raw.stream_events (
    event_id VARCHAR,
    event_type VARCHAR,
    event_time VARCHAR,
    publish_time VARCHAR,
    schema_version VARCHAR,
    payload VARCHAR,
    batch_id VARCHAR,
    source_file VARCHAR,
    source_row_number BIGINT,
    ingestion_timestamp TIMESTAMPTZ,
    ingestion_date DATE,
    record_hash VARCHAR,
    raw_payload VARCHAR
);
