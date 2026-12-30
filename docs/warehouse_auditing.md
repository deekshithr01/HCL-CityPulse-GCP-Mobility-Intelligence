# CityPulse - Warehouse Auditing

## Owner

Deekshith R

## Mission

Mission C - Warehouse Engineering

## Objective

Provide durable processing-run records and rejected-record
traceability for warehouse operations.

## Implemented Features

- Persistent rejected-payment records
- Deterministic rejection identifiers
- Rejection replay protection
- Original source payload preservation
- Validation reason codes
- Unique processing-run identifiers
- Execution start and completion timestamps
- Successful and failed execution statuses
- Input, output, duplicate and rejection counts
- Record-count reconciliation
- Transactional rollback
- Failed execution audit preservation

## Record Reconciliation

Input records = valid unique records
              + duplicate records
              + invalid records

## Controlled Fixture Results

Expected input records: 10
Expected valid unique records: 4
Expected duplicate records: 2
Expected invalid records: 4
Expected valid payment amount: INR 1200

## Audit Semantics

Processing-run counts describe the complete raw payment
snapshot examined during each execution.

Rejected-event records represent unique rejected content
and validation reasons, rather than every rejected arrival.

Processing-run records are retained separately for
each execution.

## Failure Handling

The execution audit is created before the transformation
transaction begins.

A transformation failure rolls back business changes
and records the execution as FAILED.

## Verification

python -m pytest tests/integration/test_warehouse_audit.py -v

python src/warehouse/audit_demo.py

Expected audit integration tests: 11
Expected cumulative warehouse tests: 57

## Evidence

- evidence/screenshots/warehouse/13_warehouse_audit_tests.png
- evidence/screenshots/warehouse/14_warehouse_audit_report.png
- evidence/screenshots/warehouse/15_warehouse_audit_regression.png

## Deployment Status

Local DuckDB implementation.

## Limitations

Durable auditing currently covers payment refinement.

The payment quality metrics are not a financial
reconciliation or trusted revenue approval.

Lifecycle rejection auditing, batch-specific metrics,
interrupted-run recovery, mart publication recovery
and live BigQuery execution remain pending.
