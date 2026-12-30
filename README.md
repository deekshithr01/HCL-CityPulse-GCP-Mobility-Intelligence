# CityPulse – Real-Time Mobility Intelligence & BigQuery Analytics Platform

**HCL Model Hackathon | Day 9 | 30 December 2026**

## Project Overview

CityPulse is an integrated mobility data engineering platform supporting
batch ingestion, streaming processing, analytical warehousing, trip
lifecycle reconstruction, payment reconciliation and protected analytics.

## Deployment Mode

The verified implementation is a local GCP-equivalent simulation.
Live Google Cloud deployment has not been verified.

| GCP Service | Local Equivalent |
|---|---|
| Cloud Storage | Local data storage |
| Pub/Sub | Simulated event ingestion |
| Dataflow | Python streaming processing |
| BigQuery | DuckDB and SQL |
| Composer / Workflows | Python orchestration |
| Cloud Monitoring | Monitoring and execution reports |
| IAM | Role-based policy simulation |
| Secret Manager | Documented security design |

## Architecture

```mermaid
flowchart TD
    A[Synthetic Data] --> B[Raw Storage]
    B --> C[Batch Validation]
    C --> D[Curated Storage]
    C --> E[Quarantine]
    B --> F[Streaming Processing]
    B --> G[Raw Warehouse]
    F --> H[Refined Warehouse]
    G --> H
    H --> I[Trip Lifecycle]
    I --> J[Source-Target Reconciliation]
    J --> K[Payment Reconciliation]
    K --> L{Revenue Gate}
    L -->|Allowed| M[Trusted Revenue]
    L -->|Blocked| N[Publication Prevented]
    K --> O[Operational Analytics]
    H --> P[Monitoring]
```

## Team Contributions

| Member | Responsibility |
|---|---|
| Deekshith R | Warehouse, lifecycle, incremental processing, optimization and final integration |
| Prajna | Dataset generation, ingestion, validation and orchestration |
| Kushi | Streaming, event-time processing and failure recovery |
| Ankith J | Reconciliation, analytics and monitoring |
| Karunesh Pandey | Governance, IAM and security |

## Technology Stack

Python 3.11, DuckDB, SQL, Pandas, PyArrow, Pytest, JSON, CSV,
Git, GitHub and Google Cloud architecture design.

## Installation

For new users, clone the repository and create a Python environment.

```bash
git clone https://github.com/deekshithr01/HCL-CityPulse-GCP-Mobility-Intelligence.git
cd HCL-CityPulse-GCP-Mobility-Intelligence
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -r requirements-warehouse.txt
```

## Execution

From the repository root, execute a fresh local baseline:

```bash
python -u scripts/run_citypulse_pipeline.py
```

Preserve existing warehouse databases before repeating the baseline.
Complete unified replay has not been independently verified.

## Pipeline Stages

1. Dataset generation
2. Batch ingestion
3. Streaming processing
4. Warehouse processing
5. Streaming warehouse adapter
6. Lifecycle reconstruction
7. Source-to-target reconciliation
8. Payment reconciliation
9. Protected operational analytics

## Verified Results

| Metric | Result |
|---|---:|
| Batch input records | 221,389 |
| Valid ingestion records | 221,386 |
| Quarantined records | 3 |
| Streaming input | 193,889 |
| Accepted streaming events | 193,887 |
| Duplicate streaming events | 1 |
| Rejected streaming events | 1 |
| Refined trips | 25,000 |
| Refined GPS records | 50,001 |
| Refined payments | 25,002 |
| Vehicles | 500 |
| Drivers | 1,000 |
| Service incidents | 1,000 |
| Refined trip events | 118,884 |
| Reconstructed lifecycles | 25,000 |
| Completed trips | 21,942 |
| Cancelled trips | 3,058 |
| Lifecycle final-state mismatches | 0 |
| Unified pipeline stages passed | 9/9 |
| Unified pipeline duration | 42.891 seconds |
| Final regression tests passed | 218/218 |

## Reconciliation and Revenue Protection

Three critical issues were detected:

- Duplicate transaction reference
- Orphan payment
- Payment and fare mismatch

Source-to-target reconciliation passed with explained exceptions.
Nine analytics queries succeeded, zero failed and one protected
revenue query was blocked.

Historical pre-gate revenue output is isolated in outputs/diagnostics
and must not be treated as trusted revenue.

## Testing

```bash
python -m pytest tests -q
```

The final integrated regression passed all 218 tests in 5.96 seconds.

Scenario-specific evidence covers duplicate replay, out-of-order
events, late GPS events, poison messages, partial load recovery
and payment reconciliation mismatch.

## Performance and Cost Optimization

Observed local warehouse execution improved from 244.399 seconds
to 5.958 seconds across separate benchmark runs.

The documented theoretical partition-pruning example estimates
a 96.67% reduction in scanned bytes. This is not a measured
BigQuery billing result.

## Documentation

- [Architecture](docs/architecture.md)
- [Execution Guide](docs/execution_guide.md)
- [Data Contracts](docs/data_contracts.md)
- [Streaming](docs/streaming.md)
- [Warehouse Design](docs/warehouse_design.md)
- [Trip Lifecycle](docs/trip_lifecycle.md)
- [Analytics](docs/analytics.md)
- [Monitoring](docs/monitoring.md)
- [Governance](docs/governance_and_security.md)
- [Cost Optimization](docs/cost_optimization.md)
- [Testing Report](docs/testing_report.md)
- [Final Acceptance Report](docs/final_acceptance_report.md)
- [GCP Deployment Design](docs/gcp_deployment.md)

## Evidence

- [Unified Pipeline Report](outputs/reports/unified_pipeline_execution.json)
- [Warehouse Report](outputs/reports/unified_warehouse_execution.json)
- [Payment Reconciliation](outputs/reports/unified_payment_reconciliation.json)
- [Source-to-Target Reconciliation](outputs/reports/unified_source_target_reconciliation.json)
- [Analytics Outputs](outputs/analytics/unified/)
- [Testing Screenshots](evidence/screenshots/testing/)
- [Warehouse Screenshots](evidence/screenshots/warehouse/)

## Known Limitations

- Live GCP deployment and cloud IAM enforcement are unverified.
- Complete unified pipeline replay remains unverified.
- Monitoring is supplementary warehouse monitoring.
- The standalone raw event transformation is not invoked by the
  primary streaming adapter.
- Full-scale clean-data revenue publication remains unverified.
- Performance measurements are environment-specific.

## Conclusion

CityPulse demonstrates a verified local mobility data engineering
baseline with integrated ingestion, streaming, warehouse processing,
lifecycle reconstruction, reconciliation and safe analytics.

All nine baseline pipeline stages completed successfully, and
the final integrated regression passed 218 automated tests.
