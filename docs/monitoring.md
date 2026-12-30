# CityPulse Pipeline Monitoring

## Objective
Monitor pipeline execution status, processing latency, record counts, rejected records, duplicate records, and execution errors.

## Implementation
Module: `src/monitoring/pipeline_monitor.py`

Data source: `citypulse_refined.processing_runs`

## Monitoring Metrics
- Total pipeline executions
- Successful and failed executions
- Input and output record counts
- Rejected and duplicate record counts
- Execution duration
- Latest execution freshness
- Pipeline error messages

## Report
`outputs/reports/pipeline_monitoring.json`

## Execution
Run: `python -m src.monitoring.pipeline_monitor`

## Testing
Test file: `tests/unit/test_pipeline_monitor.py`

Test scenarios:
1. Successful report generation.
2. Empty execution history.
3. Failed pipeline detection.

Result: 3 tests passed.

## Current Dataset Observation
- Pipeline stage: PAYMENT_REFINEMENT
- Input records: 25,002
- Output records: 25,002
- Rejected records: 0
- Duplicate records: 0
- Execution duration: approximately 0.098 seconds.

This represents the available execution record, not continuous live monitoring.
