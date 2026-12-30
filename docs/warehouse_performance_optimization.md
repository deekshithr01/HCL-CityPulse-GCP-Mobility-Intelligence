# CityPulse Warehouse Performance Optimization

## 1. Project Information

- Project: CityPulse - Real-Time Mobility Intelligence
  and BigQuery Analytics Platform
- Contributor: Deekshith R
- Date: 30 December 2026
- Branch: feature/bigquery-warehouse
- Execution environment: Local DuckDB
- Technologies: Python, DuckDB, PyArrow, SQL, Pytest

## 2. Objective

Improve warehouse batch processing performance while
preserving data validation, record counts, payment totals,
transaction boundaries and refined-layer replay safety.

## 3. Performance Bottleneck

The original implementation used executemany for raw
and refined record insertion.

Full-scale execution initially required 244.399 seconds.
Subsequent diagnostic executions identified repeated
refined entity insertion as a performance bottleneck.

An interrupted replay and benchmark were investigated.
The exact cause of the earlier process terminations
was not established. A later diagnostic execution was
explicitly interrupted during refined insertion.

## 4. Optimization Implemented

- Replaced raw row-level insertion with PyArrow batches.
- Replaced refined entity insertion with Arrow batches.
- Selected a maximum chunk size of 10,000 records.
- Preserved source metadata and record hashes.
- Preserved typed refined columns and primary keys.
- Retained ON CONFLICT DO NOTHING for refined entities.
- Consumed outstanding DuckDB query results before
  registering Arrow staging tables.
- Preserved existing transaction boundaries.
- Unregistered temporary Arrow staging tables after use.

## 5. Full-Scale Dataset

| Dataset | Raw Records | Refined Records |
|---|---:|---:|
| Vehicles | 500 | 500 |
| Drivers | 1000 | 1000 |
| Trips | 25000 | 25000 |
| GPS events | 50003 | 50001 |
| Payments | 25002 | 25002 |
| Service incidents | 1000 | 1000 |
| Stream events | 118884 | Pending integration |
| Total | 221389 | 102503 |

One duplicate GPS record and one invalid GPS record
were excluded from the refined business tables.

## 6. Performance Benchmark

| Metric | Result |
|---|---:|
| Original execution | 244.399 seconds |
| Optimized execution | 5.958 seconds |
| Time saved | 238.441 seconds |
| Speedup | 41.02x |
| Execution time reduction | 97.56% |

The benchmark compares two successful local executions
using the same synthetic source dataset.

## 7. Full-Scale Replay Verification

| Attempt | Execution Time | Result |
|---|---:|---|
| Replay 1 | 6.890 seconds | PASS |
| Replay 2 | 7.082 seconds | PASS |
| Replay 3 | 8.307 seconds | PASS |

Total replay execution time: 22.288 seconds.

After three replays:

- Raw arrivals: 885556
- Refined business records: 102503
- Refined trips: 25000
- Refined GPS events: 50001
- Refined payments: 25002
- Unique rejection records: 1
- Payment amount total: INR 18306939.15

All verified refined counts and payment totals remained
unchanged.

Raw arrivals accumulate intentionally for traceability.
Refined business records are protected from replay
inflation through deduplication and conflict handling.

## 8. Testing Results

| Verification | Result |
|---|---|
| Existing regression tests | 124/124 PASS |
| Unified warehouse tests | 12/12 PASS |
| Complete automated suite | 136/136 PASS |
| Full-scale replay | 3/3 PASS |
| Independent verification | 7/7 PASS |
| Final automated execution time | 4.86 seconds |

## 9. Evidence and Reports

- outputs/reports/warehouse_execution_report.json
- outputs/reports/warehouse_optimized_v2_execution.json
- outputs/reports/warehouse_full_scale_replay.json
- outputs/reports/warehouse_final_verification.json

Screenshot evidence:

- 38_bulk_loading_connection_fix.png
- 42_refined_bulk_optimization_tests.png
- 43_optimized_v2_full_scale_execution.png
- 44_verified_performance_comparison.png
- 45_full_scale_three_replays_pass.png
- 46_final_warehouse_verification.png
- 47_unified_pipeline_automated_tests.png

All listed screenshots are located under
evidence/screenshots/warehouse/.

## 10. Limitations and Integration Boundaries

- Performance results are local DuckDB measurements,
  not live BigQuery measurements.
- Benchmark results are based on individual executions,
  not repeated statistical benchmarking.
- Arrow insertion is chunked, but Python rows are still
  prepared in memory.
- Replay verification establishes count and payment-total
  stability, not complete row-level equality.
- Existing entity keys use insert-only conflict handling.
- Streaming-to-refined integration remains pending.
- Trusted revenue publication has not been attempted.
- Payment validation does not replace business-level
  payment reconciliation.
- Live GCP deployment has not been verified.
- Overall team acceptance requires integrated testing.

## 11. Conclusion

The optimized warehouse successfully processed the
full-scale synthetic dataset in 5.958 seconds compared
with the original 244.399 seconds.

The implementation achieved a measured 41.02x speedup,
passed all 136 automated tests, completed three full-scale
replays and passed all seven independent verification
checks while preserving verified business counts and
payment totals.
