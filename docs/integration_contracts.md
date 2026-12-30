# CityPulse - Shared Integration Contracts

## Common Standards

- Encoding: UTF-8
- Timezone: UTC
- Timestamp format: ISO 8601
- Currency: INR
- Schema version: 1.0
- Synthetic data only
- Random seed: 42

## Input Datasets

All original source fields specified in the problem statement
must be preserved.

| Dataset | Business Key |
|---|---|
| trips.csv | trip_id |
| gps_events.json | event_id |
| payments.csv | payment_id |
| vehicles.csv | vehicle_id |
| drivers.csv | driver_id |
| service_incidents.csv | incident_id |
| stream_events.json | event_id |

JSON event files will use newline-delimited JSON (NDJSON).
CSV files will include column headers.

## Proposed Schema Extensions

Trips:
- expected_fare: decimal, non-negative
- booking_channel: WEB, MOBILE, CALL_CENTER
- driver_arrival_time: nullable UTC timestamp

Service incidents:
- resolution_time: nullable UTC timestamp

Trip status event payload:
- trip_id
- trip_status
- source_sequence
- driver_id
- vehicle_id

Payment events must preserve payment_id, trip_id,
amount, payment_status and transaction_reference.

## Trip Lifecycle

Supported states:

BOOKED
DRIVER_ASSIGNED
ARRIVED
STARTED
COMPLETED
CANCELLED

COMPLETED and CANCELLED are terminal states.

Invalid lifecycle transitions must be flagged or quarantined.

Events are ordered deterministically using event_time,
source_sequence and event_id.

## Streaming Standards

- Event-time window: 5 minutes
- Proposed allowed lateness: 10 minutes
- Deduplication key: event_id
- Preserve event_time, publish_time and processing_time
- Late events must remain recoverable through controlled backfill
- Invalid events must retain reason codes

## Module Handoffs

### Prajna to Kushi and Deekshith

- Seven synthetic source datasets
- GPS and trip event contracts
- Ingestion manifests
- Validated batch records
- Quarantined records

### Kushi to Deekshith

- Validated and deduplicated events
- Event processing metadata
- Late-event records
- Five-minute event-time aggregates

### Deekshith to Ankith

- Refined trip lifecycle records
- Refined payment records
- Vehicle and driver reference tables
- GPS and service incident records
- Processing audit records

### Ankith to Final Integration

- Payment reconciliation results
- Data-quality scorecards
- Revenue publication gate status
- Operational analytical outputs

### Karunesh to Final Integration

- IAM permission matrix
- Governance documentation
- Access-control validation evidence

## Publication Gate

Trusted revenue marts must not be published when
critical reconciliation checks fail.

The warehouse and reconciliation modules must
share an explicit publication gate result.

## Deployment Strategy

Local mode is the initial development configuration.

Live GCP components will be enabled after verifying
account permissions, quotas and billing availability.

All simulated components must have documented
GCP equivalents and justification.

## Change Management

Any shared schema or interface change must be
communicated to affected team members before implementation.
