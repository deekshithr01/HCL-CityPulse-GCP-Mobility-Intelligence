# CityPulse – Final Acceptance and Verification Report

Date: 30 December 2026
Event: HCL Model Hackathon – Day 9
Deployment: Local GCP-equivalent simulation

## 1. Executive Summary

CityPulse successfully completed its nine-stage baseline pipeline
in 42.891 seconds. The final integrated source code passed all
218 regression tests in 5.96 seconds.

Three critical payment reconciliation issues were detected,
and trusted revenue publication was correctly blocked.

## 2. Mission-Level Assessment

| Mission | Verified Evidence | Assessment |
|---|---|---|
| A - Ingestion | 221389 input, 221386 valid, 3 quarantined | Core functionality verified |
| B - Streaming | 193889 incoming events fully accounted for | Core functionality verified |
| C - Warehouse | Raw, refined and mart layers | Verified locally |
| D - Lifecycle | 25000 lifecycles, zero final-state mismatches | Verified locally |
| E - Reconciliation | Three critical issues, revenue blocked | Verified |
| F - Analytics | Nine successful queries, one safely blocked | Verified baseline |
| G - Governance | IAM simulation and cost estimation | Partially verified |

## 3. Final Execution Results

| Metric | Result |
|---|---:|
| Pipeline stages passed | 9/9 |
| Pipeline execution duration | 42.891 seconds |
| Refined trips | 25000 |
| Refined GPS records | 50001 |
| Refined payments | 25002 |
| Refined trip events | 118884 |
| Reconstructed lifecycles | 25000 |
| Completed trips | 21942 |
| Cancelled trips | 3058 |
| Final-state mismatches | 0 |
| Successful analytics | 9 |
| Failed analytics | 0 |
| Blocked analytics | 1 |

## 4. Regression Testing History

| Execution | Passed | Duration |
|---|---:|---:|
| Initial combined regression | 198 | 2.60 s |
| Integrated reconciliation and analytics | 215 | 6.08 s |
| Repeated regression | 215 | 6.17 s |
| Monitoring integration | 218 | 5.73 s |
| Final ingestion merge regression | 218 | 5.96 s |

The final regression was executed with merged source files
present, before resolution of a generated JSON report conflict.
The conflict was subsequently resolved by retaining the latest
verified batch execution report.

## 5. Failure Injection Evidence

| Scenario | Verified Outcome | Scope |
|---|---|---|
| INC-01 Duplicate replay | Stable refined counts and payment totals across three warehouse replays | Warehouse and streaming |
| INC-02 Out-of-order events | Terminal status and watermark preserved | Warehouse integration |
| INC-03 Late GPS | Late-event handling and backfill tested | Streaming failure test |
| INC-04 Poison message | Rejection and dead-letter handling tested | Streaming failure test |
| INC-05 Partial load | Refined data preserved and technical mart recovered | Warehouse recovery |
| INC-06 Payment mismatch | Critical issues detected and revenue blocked | Full-scale baseline |

Scenario-specific evidence is available. Complete unified
failure-drill certification is not claimed.

## 6. Data Quality and Reconciliation

Batch ingestion:
221389 input = 221386 valid + 3 quarantined.

Streaming:
193889 input = 193887 accepted + 1 duplicate + 1 rejected.

Lifecycle:
25000 trips = 21942 completed + 3058 cancelled.

Source-to-target reconciliation:
PASS_WITH_EXPLAINED_EXCEPTIONS.

The orphan payment is retained for reconciliation and is
not eligible for trusted revenue publication.

## 7. Revenue Publication Protection

Critical issues detected:

1. Duplicate transaction reference.
2. Orphan payment.
3. Payment and fare mismatch.

Publication gate: BLOCKED.

Analytics execution:
9 successful, 0 failed, 1 blocked.

The protected query_06.csv was confirmed absent from the
unified analytics output directory.

Historical pre-gate revenue output is isolated in diagnostics
and must not be treated as trusted revenue.

## 8. Team Integration Verification

| Reviewed Commit | Contribution | Ancestry |
|---|---|---|
| 59658da | Initial ingestion | PASS |
| d277c17 | Streaming | PASS |
| c16c338 | Governance | PASS |
| c6d01dd | Final ingestion | PASS |
| d474e40 | Monitoring | PASS |
| 8e133ff | Unified orchestration and revenue protection | PASS |

Final ingestion merge commit: 615716a.

The standalone trip transformation is retained separately
from the primary validated streaming adapter.

## 9. Performance and Cost

Observed local warehouse execution:
244.399 seconds before optimization.
5.958 seconds after optimization.

These measurements represent separate local benchmark runs.

The theoretical partition-pruning example estimates a
96.67 percent reduction in scanned bytes under its assumptions.
Actual BigQuery billing and cloud execution are unverified.

## 10. Evidence References

- outputs/reports/unified_pipeline_execution.json
- outputs/reports/unified_warehouse_execution.json
- outputs/reports/unified_payment_reconciliation.json
- outputs/reports/unified_source_target_reconciliation.json
- outputs/reports/warehouse_full_scale_replay.json
- evidence/screenshots/testing/10_complete_unified_pipeline.png
- evidence/screenshots/testing/12_final_pipeline_integrity.png
- evidence/screenshots/testing/13_monitoring_independent_review.png
- evidence/screenshots/testing/14_final_release_regression.png
- evidence/screenshots/testing/15_final_team_integration.png

## 11. Outstanding Verification and Limitations

- Live GCP deployment and cloud IAM enforcement are unverified.
- Complete unified pipeline replay remains unverified.
- Monitoring is supplementary warehouse monitoring.
- Full-scale clean-data revenue publication remains unverified.
- The final nine-stage baseline preceded supplementary monitoring
  and standalone ingestion utility integration.
- Fresh-environment installation has not been independently tested.
- Complete mandatory acceptance certification is not claimed.

## 12. Final Assessment

Verified local baseline: PASS.
Combined regression: 218/218 PASS.
Revenue protection: PASS.
Team contribution integration: 6/6 PASS.

The project is suitable for demonstration of the verified
local implementation, subject to the documented limitations.
