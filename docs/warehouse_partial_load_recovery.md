# CityPulse - INC-05 Partial Load Recovery

## Owner

Deekshith R

## Failure Scenario

Refined warehouse processing completes successfully,
but mart publication fails before commit.

## Recovery Strategy

1. Record the pipeline execution attempt.
2. Execute idempotent refined payment MERGE.
3. Commit refined records and rejection audits.
4. Record refined processing success.
5. Execute transactional mart publication.
6. Inject a controlled failure before mart commit.
7. Roll back incomplete mart publication.
8. Preserve the committed refined records.
9. Record the failed pipeline checkpoint.
10. Rerun the pipeline using existing raw records.
11. Reconcile refined and mart totals.
12. Record successful recovery.

## Implemented Features

- Persistent pipeline checkpoints
- Processing attempt tracking
- Transactional mart publication
- Controlled failure injection
- Idempotent refined processing
- Mart rollback
- Existing mart preservation
- Raw record preservation
- Recovery reconciliation
- Repeated recovery verification

## Expected Controlled Fixture Results

Raw records: 10
Unique valid payments: 4
Unique rejected records: 4

After injected failure:
Refined records: 4
Mart records: 0
Pipeline status: FAILED

After recovery:
Refined records: 4
Mart records: 4
Refined payment amount: INR 1200
Mart payment amount: INR 1200
Pipeline status: SUCCESS

## Testing

python -m pytest tests/failure_injection/test_inc05_partial_load.py -v

python src/warehouse/recovery_demo.py

Expected failure-injection tests: 12
Expected cumulative warehouse tests: 69

## Evidence

- evidence/screenshots/warehouse/16_inc05_failure_injection_tests.png
- evidence/screenshots/warehouse/17_inc05_recovery_demonstration.png
- evidence/screenshots/warehouse/18_recovery_regression_results.png

## Deployment Status

Local DuckDB simulation.

## Limitations

The recovery mart is a technical payment-processing
summary, not a trusted financial revenue mart.

Processing uses the complete available payment snapshot.
The batch identifier tracks execution attempts rather
than restricting transformation to one source batch.

The controlled failure is an application exception,
not an operating-system or infrastructure crash.

Full team mart integration, abrupt process termination
testing and live BigQuery recovery remain pending.
