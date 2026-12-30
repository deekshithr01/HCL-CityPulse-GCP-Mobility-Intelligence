# CityPulse - Trip Lifecycle Reconstruction

## Owner

Deekshith R

## Mission

Mission D - Trip Lifecycle and Event Processing

## Failure Scenario

INC-02 - Out-of-Order Trip Events

## Supported Lifecycle

BOOKED -> DRIVER_ASSIGNED -> ARRIVED ->
STARTED -> COMPLETED

Cancellation is permitted before completion.

COMPLETED and CANCELLED are terminal states.

## Deterministic Ordering

Events are ordered using:

1. event_time
2. source_sequence
3. event_id

Arrival order does not determine lifecycle state.

## Implemented Features

- SQL-based event ordering
- Duplicate event suppression
- Lifecycle transition validation
- Terminal-state protection
- Invalid sequence detection
- Cancellation-stage identification
- Pickup waiting-time calculation
- Trip duration calculation
- Late-event reconstruction

## Metric Definitions

Pickup waiting time:
arrived_at minus booked_at.

Trip duration:
completed_at minus started_at.

## Late Event Correction

The lifecycle is reconstructed from the complete
available event history.

A missing intermediate event may initially cause
an invalid-sequence flag.

When the missing event arrives, reconstruction
can correct the lifecycle.

## Testing

python -m pytest tests/unit/test_trip_lifecycle.py -v

Expected lifecycle tests: 12

Expected cumulative warehouse regression tests: 35

## Evidence

- evidence/screenshots/warehouse/09_trip_lifecycle_tests.png
- evidence/screenshots/warehouse/10_warehouse_regression_tests.png

## Current Scope

Local SQL event ordering and Python state reconstruction.

Persistent lifecycle MERGE, durable invalid-event auditing,
database integration testing and live BigQuery execution
remain subsequent implementation milestones.

INC-02 unit-level coverage is implemented.
Full acceptance requires persistent warehouse testing.
