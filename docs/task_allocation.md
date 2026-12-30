# Day 9 - CityPulse GCP Mobility Intelligence

## Project Information

- Date: 30 December 2026
- Acting Team Lead: Deekshith R
- Team Size: 5
- Integration Branch: develop
- Final Submission Branch: main

## Team Responsibilities

| Member | Role | Mission | Feature Branch |
|---|---|---|---|
| Prajna | Data Ingestion and Orchestration | A | feature/data-ingestion |
| Kushi | Streaming and Event Processing | B, D | feature/streaming-processing |
| Deekshith | Team Lead and BigQuery Warehouse | C, D, G, Integration | feature/bigquery-warehouse |
| Ankith | Reconciliation, Analytics and Monitoring | E, F | feature/reconciliation-analytics |
| Karunesh | Governance and Security | G | feature/governance-security |

## Individual Responsibilities

### Prajna
- Generate seven synthetic datasets.
- Implement batch ingestion and storage landing.
- Define GPS and trip event data contracts.
- Implement validation, quarantine and ingestion manifests.
- Implement batch orchestration and retry handling.

### Kushi
- Implement Pub/Sub ingestion or simulation.
- Implement Apache Beam event processing.
- Implement event deduplication.
- Implement five-minute event-time windows.
- Handle late events, poison messages and retries.

### Deekshith
- Coordinate team development and integration.
- Design raw, refined and mart warehouse layers.
- Implement BigQuery SQL transformations.
- Implement incremental MERGE and trip lifecycle.
- Implement warehouse recovery and cost optimisation.
- Coordinate final acceptance testing and submission.

### Ankith
- Implement payment reconciliation.
- Implement critical and warning data-quality rules.
- Block trusted revenue publication on critical failures.
- Produce at least eight analytical outputs.
- Implement monitoring and quality scorecards.

### Karunesh
- Design IAM roles and permission matrix.
- Document least-privilege access.
- Document Secret Manager and credential security.
- Implement lightweight access-control validation.

## Failure Testing Allocation

| Incident | Scenario | Owner |
|---|---|---|
| INC-01 | Duplicate message replay | Kushi |
| INC-02 | Out-of-order trip events | Deekshith |
| INC-03 | Late GPS event | Kushi |
| INC-04 | Poison message | Kushi and Prajna |
| INC-05 | Partial warehouse load | Deekshith |
| INC-06 | Payment mismatch | Ankith |

## Common Instructions

- All feature branches must originate from develop.
- All pull requests must target develop.
- Use synthetic data only.
- Do not commit credentials or secrets.
- Maintain documentation and screenshot evidence.
- Complete individual testing before integration.
- Clearly identify live and simulated GCP components.
- Final merge to main requires successful acceptance testing.

## Deployment Strategy

Proposed hybrid GCP implementation, subject to account
availability, permissions and billing access.

A reproducible local equivalent will be implemented where
live GCP services are unavailable, with documented justification.
