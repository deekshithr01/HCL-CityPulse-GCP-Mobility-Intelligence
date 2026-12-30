# CityPulse - Combined Regression Testing

## Test Environment

- Date: 30 December 2026
- Integration branch: develop
- Tested commit: 08d329b
- Environment: Isolated Git worktree
- Execution mode: Local simulation
- Test framework: pytest

## Combined Test Results

| Module | Passed | Failed |
|---|---:|---:|
| Warehouse foundation and processing | 136 | 0 |
| Streaming and failure injection | 28 | 0 |
| Warehouse-streaming adapter | 20 | 0 |
| Governance and IAM | 14 | 0 |
| Total | 198 | 0 |

## Execution Metrics

- Tests collected: 198
- Collection time: 0.98 seconds
- Tests passed: 198
- Tests failed: 0
- Execution time: 2.60 seconds
- Pass percentage: 100%

## Result

All integrated automated tests passed together
without regression failures.

## Evidence

evidence/screenshots/testing/01_combined_module_regression.png

## Limitations

- Reconciliation and operational analytics were not
  included in this regression execution.
- Ingestion was independently verified through
  functional execution, replay and retry tests.
- Combined automated regression does not replace
  full-scale end-to-end acceptance testing.
- Live GCP deployment remains unverified.

Verified by: Deekshith R
