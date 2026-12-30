
# CityPulse - Data Ingestion and Testing Report

## 1. Project Information

- Project: CityPulse - Real-Time Mobility Intelligence
- Role: Data Ingestion and Orchestration Engineer
- Batch ID: citypulse_day09_001
- Execution date: 30 December 2026
- Environment: Local Python and DuckDB

## 2. Dataset Validation Results

| Dataset | Total | Valid | Quarantined |
|---|---:|---:|---:|
| trips.csv | 25,000 | 25,000 | 0 |
| gps_events.json | 50,003 | 50,001 | 2 |
| payments.csv | 25,002 | 25,001 | 1 |
| vehicles.csv | 500 | 500 | 0 |
| drivers.csv | 1,000 | 1,000 | 0 |
| service_incidents.csv | 1,000 | 1,000 | 0 |
| stream_events.json | 118,884 | 118,884 | 0 |
| **Total** | **221,389** | **221,386** | **3** |

## 3. Quarantine Testing

Three records were quarantined.

| Dataset | Reason | Count |
|---|---|---:|
| GPS events | DUPLICATE_EVENT_ID | 1 |
| GPS events | INVALID_LATITUDE | 1 |
| Payments | INVALID_TRIP_REFERENCE | 1 |
| **Total** | | **3** |

The raw source records were preserved without modification.

## 4. Batch Orchestration Testing

Execution command:

```powershell
python src/orchestration/batch_runner.py
```

Verified results:

- Status: SUCCESS
- Attempts completed: 1
- Maximum attempts configured: 3
- Retry delay: 2 seconds
- Execution duration: 3.22 seconds
- Exit code: 0
- Standard error: Empty

The retry mechanism is implemented. No retry was required during this successful execution. A forced-failure retry test has not yet been recorded.

Evidence:
- `outputs/reports/batch_execution.json`
- `logs/batch_execution.log`

## 5. Trip Event Transformation Testing

Execution command:

```powershell
python src/warehouse/transform_trip_events.py
```

Verified results:

- Raw trip-status events: 118,884
- Invalid events: 0
- Duplicate event IDs in source: 0
- Refined trip events: 118,884
- Repeat execution: SUCCESS
- Additional records inserted on repeat execution: 0

The repeat execution confirms that existing event identifiers are not inserted again.

## 6. Entity Transformation Testing

| Entity | Input | Persisted | Rejected |
|---|---:|---:|---:|
| Vehicles | 500 | 500 | 0 |
| Drivers | 1,000 | 1,000 | 0 |
| Trips | 25,000 | 25,000 | 0 |
| GPS events | 50,001 | 50,001 | 0 |
| Service incidents | 1,000 | 1,000 | 0 |
| **Total** | **77,501** | **77,501** | **0** |

All five entity transformations reconciled successfully.

## 7. Payment Refinement Audit

- Input payments: 25,001
- Persisted payments: 25,001
- Duplicate count: 0
- Rejected count: 0
- Reconciliation: SUCCESS
- Payment total: INR 18,306,439.15

## 8. Trip Lifecycle Testing

- Refined trip events: 118,884
- Reconstructed lifecycle records: 25,000
- Completed trips: 21,942
- Cancelled trips: 3,058
- Invalid event sequences: 0

All 25,000 trips received lifecycle records.

## 9. Final Warehouse Verification

| Refined table | Records |
|---|---:|
| Vehicles | 500 |
| Drivers | 1,000 |
| Trips | 25,000 |
| GPS events | 50,001 |
| Service incidents | 1,000 |
| Payments | 25,001 |
| Trip events | 118,884 |
| Trip lifecycle | 25,000 |
| Rejected events | 0 |
| Processing runs | 1 |

Total rows across the eight business/refined tables: 246,386. This is a table-row sum, not a unique-record count.

## 10. Testing Limitations and Pending Evidence

- Successful batch execution was verified.
- The retry mechanism is implemented, but a forced-failure retry test remains pending.
- Idempotent trip-event transformation was verified through repeat execution.
- Full-scale replay testing has not been independently documented in this report.
- Live GCP deployment has not been verified.
- Screenshot evidence should accompany the execution reports during team review.

## 11. Conclusion

The local ingestion pipeline successfully validated seven datasets containing 221,389 records, retained 221,386 valid records, and quarantined three invalid records.

Batch orchestration completed successfully. Entity transformations, payment refinement, trip-event transformation, and trip lifecycle reconstruction were also verified using the local DuckDB warehouse.

---

## Final Integrated Release Verification

Date: 30 December 2026

| Verification | Result |
|---|---|
| Final combined regression | 218/218 PASS |
| Regression execution time | 5.96 seconds |
| Unified pipeline baseline | 9/9 PASS |
| Pipeline execution time | 42.891 seconds |
| Source-to-target reconciliation | PASS_WITH_EXPLAINED_EXCEPTIONS |
| Critical payment issues | 3 |
| Revenue publication | BLOCKED |
| Successful analytics | 9 |
| Failed analytics | 0 |
| Blocked analytics | 1 |
| Team contribution ancestry | 6/6 PASS |

See final_acceptance_report.md for the detailed assessment,
failure recovery evidence and remaining verification limitations.

