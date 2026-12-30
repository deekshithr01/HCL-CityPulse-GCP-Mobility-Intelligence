
# CityPulse - Streaming and Event Processing

## Assigned Missions
Mission B and selected Mission D responsibilities.

## Objective
Implement reliable streaming-style ingestion, event validation,
deduplication, event-time aggregation and failure recovery.

## Technical Implementation

- Local Pub/Sub simulation with three event topics.
- Python-based streaming consumer.
- JSON event validation and quarantine.
- Persistent SQLite event deduplication.
- Five-minute event-time windows.
- Ten-minute allowed lateness.
- Out-of-order event handling.
- Controlled late-event backfill.
- Acknowledgement, retry and dead-letter handling.
- Dataset normalization and zone enrichment.

## GCP Equivalents

| Local Component | GCP Equivalent |
|---|---|
| Pub/Sub simulator | Google Cloud Pub/Sub |
| Python consumer | Dataflow / Apache Beam |
| SQLite event state | Dataflow state and BigQuery MERGE |
| Local JSON outputs | Cloud Storage / BigQuery |
| Dead-letter records | Pub/Sub dead-letter topic |

Local simulation was selected according to the shared
project configuration. No live GCP resources were deployed
by the streaming module.

## Full Dataset Execution Results

| Metric | Result |
|---|---:|
| Input records | 193889 |
| Accepted events | 193887 |
| Duplicate events | 1 |
| Rejected events | 1 |
| Out-of-order events | 85763 |
| Late events | 0 |
| Dead-letter records | 1 |
| Window aggregate rows | 87359 |
| Execution time | 79.09 seconds |
| Count reconciliation | PASSED |

## Failure Injection Results

| Incident | Description | Result |
|---|---|---|
| INC-01 | Duplicate message replay | PASSED |
| INC-03 | Late GPS and controlled backfill | PASSED |
| INC-04 | Poison message quarantine | PASSED |

## Automated Testing

- Unit tests: 25 passed.
- Failure-injection tests: 3 passed.
- Total: 28 passed.

## Generated Outputs

Location: outputs/streaming/full_dataset/

- processed_events.json
- window_aggregates.json
- late_events.json
- quarantine.json
- dead_letters.json
- processing_summary.json

## Execution Commands

Demo:
python -m scripts.run_streaming_demo

Full dataset:
python -m scripts.run_streaming_pipeline --input "<raw_dataset_directory>"

Testing:
python -m pytest tests/unit/test_streaming.py tests/failure_injection/test_streaming_failures.py -q

## Implementation Decisions

- GPS and payment publish timestamps are simulated
  using a 30-second delay.
- Payment event identifiers are derived from payment IDs.
- Zone information is enriched from trip reference data.
- Historical events are processed in publish-time order.
- Original source datasets remain unchanged.

## Limitations

- Local simulation rather than live GCP deployment.
- Pub/Sub message queues are maintained in memory.
- Full dataset execution contained no late events;
  late-event recovery was demonstrated separately.
- Full JSON contract verification remains pending.
- Streaming count reconciliation does not replace
  financial reconciliation.
- Final warehouse integration requires team verification.

## Conclusion

The streaming module successfully processed 193889
input records with complete count reconciliation.
All 28 automated tests and three assigned failure
scenarios passed in the local environment.
