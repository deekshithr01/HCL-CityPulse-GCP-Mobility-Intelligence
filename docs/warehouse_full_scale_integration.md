# CityPulse - Full-Scale Warehouse Integration

## Owner

Deekshith R

## Execution Date

30 December 2026

## Source

Team-generated synthetic mobility datasets.

Ingestion implementation:
feature/data-ingestion

Ingestion commit:
dd9dabd

Batch identifier:
citypulse_day09_001

## Deployment

Local DuckDB warehouse.

Live BigQuery execution has not been verified.

## Source Dataset Volumes

Drivers: 1,000
Vehicles: 500
Trips: 25,000
GPS events: 50,003
Payments: 25,002
Service incidents: 1,000
Stream events: 118,884

Total raw records: 221,389

## Schema Compatibility

All seven source schemas matched the warehouse
source field definitions.

Missing fields: 0
Additional fields: 0

Malformed JSON records: 0

## Execution Results

Execution time: 244.399 seconds

Database size: approximately 51 MB

Raw records loaded: 221,389

Refined business records: 102,503

Batch entity input records: 102,505
Valid unique records: 102,503
Duplicate records: 1
Rejected records: 1

Batch reconciliation:

102,505 = 102,503 + 1 + 1

Result: PASS

## Refined Business Table Counts

Drivers: 1,000
Vehicles: 500
Trips: 25,000
GPS events: 50,001
Payments: 25,002
Service incidents: 1,000

## GPS Anomaly Handling

Duplicate GPS records: 1

Rejected GPS records: 1

Rejection reason:
INVALID_LATITUDE

Invalid records were preserved in the
persistent rejection audit table.

## Referential Integrity

Trips to drivers: 0 unmatched
Trips to vehicles: 0 unmatched
GPS events to trips: 0 unmatched
GPS events to vehicles: 0 unmatched
Service incidents to trips: 0 unmatched
Payments to trips: 1 unmatched

The orphan payment is retained for financial
reconciliation and anomaly classification.

## Payment Processing

Refined payment records: 25,002

Total recorded payment amount:
INR 18,306,939.15

This amount is not certified revenue.

Financial reconciliation and trusted revenue
publication remain separate responsibilities.

## Streaming Integration

Raw stream events available: 118,884

Refined trip events: 0
Trip lifecycle records: 0

Status:
AWAITING_STREAMING_INTEGRATION

## Testing

Previously verified warehouse regression:
124 automated tests passed.

Full-scale batch execution: completed.

Full-scale entity count reconciliation: PASS.

Full-scale replay verification: pending.

## Execution Artifacts

outputs/reports/warehouse_execution_report.json

Local generated artifacts:

data/citypulse_integration.duckdb
logs/warehouse_integration_execution.log

Generated database and raw datasets are not
intended for Git version control.

## Evidence

27_team_dataset_generation.png
28_team_dataset_schema_validation.png
29_full_scale_warehouse_execution.png
30_warehouse_execution_artifacts.png
31_full_scale_warehouse_reconciliation.png
32_referential_integrity_validation.png
33_payment_anomaly_investigation.png

## Remaining Limitations

- Streaming event processing integration.
- Financial reconciliation and revenue gate.
- Full-scale replay verification.
- Existing-key versioning policy.
- Unified pipeline automated integration tests.
- Live GCP deployment verification.
- Final team acceptance testing.

