-- CityPulse raw warehouse tables
-- Engine: bigquery
-- Source values preserved as strings
-- No business-key uniqueness constraints
CREATE TABLE IF NOT EXISTS `PROJECT_ID.citypulse_raw.trips` (
    trip_id STRING,
    booking_id STRING,
    rider_id STRING,
    driver_id STRING,
    vehicle_id STRING,
    pickup_zone STRING,
    drop_zone STRING,
    booking_time STRING,
    trip_start_time STRING,
    trip_end_time STRING,
    trip_status STRING,
    expected_fare STRING,
    booking_channel STRING,
    driver_arrival_time STRING,
    batch_id STRING,
    source_file STRING,
    source_row_number INT64,
    ingestion_timestamp TIMESTAMP,
    ingestion_date DATE,
    record_hash STRING,
    schema_version STRING,
    raw_payload STRING
)
PARTITION BY ingestion_date
CLUSTER BY trip_id, pickup_zone;

CREATE TABLE IF NOT EXISTS `PROJECT_ID.citypulse_raw.gps_events` (
    event_id STRING,
    trip_id STRING,
    vehicle_id STRING,
    event_time STRING,
    latitude STRING,
    longitude STRING,
    speed_kmph STRING,
    heading STRING,
    device_id STRING,
    batch_id STRING,
    source_file STRING,
    source_row_number INT64,
    ingestion_timestamp TIMESTAMP,
    ingestion_date DATE,
    record_hash STRING,
    schema_version STRING,
    raw_payload STRING
)
PARTITION BY ingestion_date
CLUSTER BY trip_id, vehicle_id;

CREATE TABLE IF NOT EXISTS `PROJECT_ID.citypulse_raw.payments` (
    payment_id STRING,
    trip_id STRING,
    payment_time STRING,
    amount STRING,
    payment_status STRING,
    payment_method STRING,
    transaction_reference STRING,
    batch_id STRING,
    source_file STRING,
    source_row_number INT64,
    ingestion_timestamp TIMESTAMP,
    ingestion_date DATE,
    record_hash STRING,
    schema_version STRING,
    raw_payload STRING
)
PARTITION BY ingestion_date
CLUSTER BY trip_id, payment_id;

CREATE TABLE IF NOT EXISTS `PROJECT_ID.citypulse_raw.vehicles` (
    vehicle_id STRING,
    vehicle_type STRING,
    capacity STRING,
    service_zone STRING,
    active_flag STRING,
    batch_id STRING,
    source_file STRING,
    source_row_number INT64,
    ingestion_timestamp TIMESTAMP,
    ingestion_date DATE,
    record_hash STRING,
    schema_version STRING,
    raw_payload STRING
)
PARTITION BY ingestion_date
CLUSTER BY vehicle_id, service_zone;

CREATE TABLE IF NOT EXISTS `PROJECT_ID.citypulse_raw.drivers` (
    driver_id STRING,
    driver_type STRING,
    home_zone STRING,
    active_flag STRING,
    batch_id STRING,
    source_file STRING,
    source_row_number INT64,
    ingestion_timestamp TIMESTAMP,
    ingestion_date DATE,
    record_hash STRING,
    schema_version STRING,
    raw_payload STRING
)
PARTITION BY ingestion_date
CLUSTER BY driver_id, home_zone;

CREATE TABLE IF NOT EXISTS `PROJECT_ID.citypulse_raw.service_incidents` (
    incident_id STRING,
    trip_id STRING,
    incident_time STRING,
    incident_type STRING,
    severity STRING,
    resolution_status STRING,
    resolution_time STRING,
    batch_id STRING,
    source_file STRING,
    source_row_number INT64,
    ingestion_timestamp TIMESTAMP,
    ingestion_date DATE,
    record_hash STRING,
    schema_version STRING,
    raw_payload STRING
)
PARTITION BY ingestion_date
CLUSTER BY trip_id, severity;

CREATE TABLE IF NOT EXISTS `PROJECT_ID.citypulse_raw.stream_events` (
    event_id STRING,
    event_type STRING,
    event_time STRING,
    publish_time STRING,
    schema_version STRING,
    payload STRING,
    batch_id STRING,
    source_file STRING,
    source_row_number INT64,
    ingestion_timestamp TIMESTAMP,
    ingestion_date DATE,
    record_hash STRING,
    raw_payload STRING
)
PARTITION BY ingestion_date
CLUSTER BY event_type, event_id;
