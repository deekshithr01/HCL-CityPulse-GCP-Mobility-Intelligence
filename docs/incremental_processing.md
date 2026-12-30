# CityPulse - Incremental Warehouse Processing

## Owner

Deekshith R

## Mission

Mission C - BigQuery Warehouse
Mission D - Trip Lifecycle Processing

## Implementation

Persistent DuckDB MERGE operations are implemented
for payments and trip lifecycle records.

## Payment Processing

- SQL-based source validation
- Deterministic payment deduplication
- Insert new payment identifiers
- Update eligible newer payment records
- Prevent older payment updates
- Preserve payment totals during batch replay

## Lifecycle Processing

- Reconstruct state from available event history
- Persist one lifecycle record per trip
- Prevent stale state updates
- Protect terminal states
- Support late-event reconstruction

## Transaction Management

Payment and lifecycle MERGE operations execute
within a shared transaction.

A processing exception triggers rollback.

## Expected Integration Results

- Payment replay: 4 unique payments
- Payment total after replay: INR 1200
- Raw arrivals after three replays: 30
- Repeated lifecycle processing: 1 trip
- Out-of-order lifecycle: COMPLETED
- Transaction failure: rollback

## Testing

python -m pytest tests/integration/test_incremental_merge.py -v

Expected integration tests: 11
Expected cumulative regression tests: 46

## Evidence

- evidence/screenshots/warehouse/11_incremental_merge_tests.png
- evidence/screenshots/warehouse/12_incremental_regression_results.png

## Limitations

This implementation uses local DuckDB.

Payment timestamp is used as the update-ordering field.
Conflicting equal-timestamp updates require investigation.

Lifecycle corrections that change an existing terminal
state require a controlled correction procedure.

Full source integration, durable rejection auditing,
mart publication recovery and live BigQuery execution
remain pending.
