# CityPulse - Warehouse Entity Transformations

## Owner

Deekshith R

## Mission

Mission C - Warehouse Engineering
Mission D - Mobility Data Processing

## Objective

Transform raw mobility records into validated,
typed and deduplicated refined warehouse records.

## Supported Entities

1. Vehicles
2. Drivers
3. Trips
4. GPS events
5. Service incidents

Payment processing is handled by the existing
payment validation and incremental MERGE module.

Streaming lifecycle events are handled separately.

## Implementation

File:
src/warehouse/entity_transformations.py

Implemented capabilities:

- Mandatory field validation
- String normalization
- Integer conversion
- Decimal conversion
- Floating-point conversion
- Boolean conversion
- UTC timestamp conversion
- Business-rule validation
- Deterministic duplicate handling
- Persistent rejection records
- Replay-safe insertion
- Source-to-target count reconciliation
- Transaction management
- Rollback on processing failure
- Raw record preservation
- Metadata preservation

## Entity Validation Rules

### Vehicles

- Mandatory vehicle identifier
- Positive seating capacity
- Valid active flag
- Mandatory vehicle type and service zone

### Drivers

- Mandatory driver identifier
- Valid active flag
- Mandatory driver type and home zone

### Trips

- Mandatory trip and booking identifiers
- Valid lifecycle status
- Valid booking timestamp
- Non-negative expected fare when supplied
- Valid trip chronology
- Completed trip timestamp requirements
- Booking channel normalization
- Driver arrival chronology validation

### GPS Events

- Mandatory event identifier
- Valid event timestamp
- Latitude between -90 and 90
- Longitude between -180 and 180
- Non-negative speed
- Heading between 0 and less than 360
- Rejection of non-finite numeric values

### Service Incidents

- Mandatory incident identifier
- Valid incident timestamp
- Mandatory incident classification
- Resolution time cannot precede incident time

## Deduplication Strategy

Valid records are ordered deterministically using
ingestion metadata and record hashes.

The first valid record for each business key
is selected during processing.

Existing refined business keys are preserved
using ON CONFLICT DO NOTHING.

Repeated ingestion does not inflate refined
record counts.

Existing-key updates require an agreed versioning
policy and are not implemented by this module.

## Rejection Handling

Invalid records are persisted in:

citypulse_refined.rejected_events

Rejection records preserve:

- Source table
- Business key
- Reason code
- Raw payload
- Record hash
- Batch identifier
- Rejection timestamp

Deterministic rejection identifiers prevent
duplicate rejection records during replay.

## Transaction Management

All five entity transformations can execute
inside one database transaction.

A processing failure triggers rollback.

Previously uncommitted refined records and
rejection records are rolled back together.

## Verified Integration Results

Independent synthetic test fixtures:

Raw records: 15
Valid unique records: 5
Duplicate records: 5
Rejected records: 5

Reconciliation:

15 = 5 + 5 + 5

Result: PASS

## Replay Verification

Initial raw records: 15
Raw records after three additional replays: 60

Final refined records: 5
Final unique rejection records: 5

Result: PASS

## Automated Testing

Entity transformation unit tests:
26 passed in 0.03 seconds

Persistent entity integration tests:
17 passed in 1.31 seconds

Complete individual warehouse regression:
124 passed in 4.14 seconds

Regression pass rate:
100 percent

## Evidence

- evidence/screenshots/warehouse/23_entity_transformation_tests.png
- evidence/screenshots/warehouse/24_entity_integration_tests.png
- evidence/screenshots/warehouse/25_warehouse_full_regression.png

## Deployment Status

DuckDB local warehouse implementation:
Implemented and tested.

BigQuery equivalent table definitions:
Prepared.

Live BigQuery transformation execution:
Not verified.

## Limitations

- Existing-key updates require versioning rules.
- Cross-entity referential integrity remains pending.
- Conflicting duplicate investigation remains pending.
- Full team-generated dataset integration remains pending.
- Production-scale performance is not yet verified.
- Streaming event integration remains pending.
- Timezone-naive timestamps are interpreted as UTC.
- Trusted revenue publication is controlled separately
  by the reconciliation module.

