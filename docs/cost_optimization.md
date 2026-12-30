# CityPulse - BigQuery Cost Optimisation

## Owner

Deekshith R

## Mission

Mission G - Cost Optimisation

## Implemented Deliverables

- BigQuery partitioned table definitions
- BigQuery clustering definitions
- Broad and partition-filtered SQL queries
- Local theoretical scan estimation
- Automated estimation tests
- Optional BigQuery dry-run verification script

## Partitioning Strategy

Raw tables:
Partition by ingestion_date.

Refined trips:
Partition by booking_time date.

Refined GPS events:
Partition by event_time date.

Refined payments:
Partition by payment_time date.

Refined service incidents:
Partition by incident_time date.

Small reference tables:
Avoid unnecessary partitioning.

## Clustering Strategy

Trips:
trip_id

GPS events:
trip_id, event_id

Payments:
trip_id, payment_id

Clustering can reduce scanned storage blocks when
queries filter applicable clustering columns.

Actual clustering benefits depend on table size,
data distribution and query predicates.

## Cost Estimation Assumptions

Daily records: 25000
Daily partitions: 30
Total hypothetical records: 750000
Assumed logical bytes per record: 512

These are modelling assumptions and do not represent
the actual generated dataset or BigQuery billing.

## Expected Estimation Results

Broad scan: 384000000 bytes
Filtered scan: 12800000 bytes
Estimated bytes avoided: 371200000
Estimated scan-volume reduction: 96.67 percent

## Cost Control Recommendations

1. Filter partition columns in analytical queries.
2. Select only required columns.
3. Avoid unnecessary SELECT * queries.
4. Use clustering keys for common filter patterns.
5. Use dry runs before expensive queries.
6. Configure maximum bytes billed where appropriate.
7. Use incremental MERGE operations with suitable
   partition restrictions.
8. Configure table expiration and retention policies.
9. Monitor query execution and consumption.
10. Publish reusable aggregate marts.

## Verification

python src/warehouse/cost_estimation.py

python -m pytest tests/unit/test_warehouse_cost_estimation.py -v

## Evidence

- evidence/screenshots/warehouse/19_cost_estimation_report.png
- evidence/screenshots/warehouse/20_cost_estimation_tests.png
- evidence/screenshots/warehouse/21_bigquery_cost_queries.png

## Deployment Status

Local theoretical estimation implemented.

BigQuery SQL and dry-run script prepared.

Live BigQuery measurements have not been verified.

## Limitations

Estimated scan reduction is not actual billing savings.

The local model assumes equal partition sizes and
constant logical record size.

Clustering savings have not been quantified.

BigQuery dry-run estimates may not reflect actual
execution bytes for clustered tables.

Live verification requires a configured GCP project,
credentials, permissions and populated BigQuery tables.
