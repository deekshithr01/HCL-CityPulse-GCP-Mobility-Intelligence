# CityPulse - Warehouse Design

## Owner

Deekshith R - BigQuery Warehouse Engineer

## Architecture

The warehouse follows a three-layer architecture.

| Layer | Schema | Purpose |
|---|---|---|
| Raw | citypulse_raw | Preserve source arrivals |
| Refined | citypulse_refined | Validated and transformed records |
| Mart | citypulse_mart | Trusted operational analytics |

## Local Implementation

DuckDB schemas provide the local equivalent of
BigQuery datasets.

Database: data/citypulse.duckdb

## GCP Equivalent

The deployed architecture will use three BigQuery
datasets with appropriate partitioning, clustering,
access controls and audit metadata.

Live BigQuery deployment is not yet verified.

## Initialization

python src/warehouse/initialize_warehouse.py

Schema initialization uses CREATE SCHEMA IF NOT EXISTS
to support safe repeat execution.

## Planned Transformations

- Event deduplication
- Deterministic trip lifecycle reconstruction
- Incremental MERGE
- Late-event correction
- Processing-run auditing
- Controlled warehouse recovery

## Publication Control

Trusted revenue marts must only be published after
critical reconciliation checks pass.

## Evidence

evidence/screenshots/warehouse/02_warehouse_schema_initialization.png

## Current Scope

Schema initialization only. Source tables, transformations,
partitioning, clustering and analytical marts will be
implemented and verified in subsequent milestones.

## Raw Warehouse Implementation

Seven raw warehouse tables are defined:

| Table | Expected Columns |
|---|---:|
| trips | 22 |
| gps_events | 17 |
| payments | 15 |
| vehicles | 13 |
| drivers | 12 |
| service_incidents | 15 |
| stream_events | 14 |
| Total | 108 |

Source fields are preserved as strings to support
auditing and malformed-data investigation.

Raw business identifiers are intentionally not unique.
Duplicate arrivals must remain available for downstream
deduplication and replay testing.

### Ingestion Metadata

- batch_id
- source_file
- source_row_number
- ingestion_timestamp
- ingestion_date
- record_hash
- schema_version
- raw_payload

### SQL Implementations

Local DuckDB:
sql/ddl/02_create_raw_tables_duckdb.sql

BigQuery equivalent:
sql/ddl/02_create_raw_tables_bigquery.sql

### BigQuery Optimisation Design

All raw tables are designed with ingestion-date
partitioning and workload-specific clustering.

BigQuery DDL contains a PROJECT_ID placeholder
that must be replaced before live deployment.

DuckDB does not implement native BigQuery partitioning
or clustering. These cloud optimisations are currently
design-level definitions, not deployed features.

### Verification Commands

python src/warehouse/generate_raw_ddl.py
python src/warehouse/initialize_raw_tables.py

### Evidence

- evidence/screenshots/warehouse/03_raw_tables_verification.png
- evidence/screenshots/warehouse/04_bigquery_partition_clustering_ddl.png

## Refined Warehouse Implementation

The refined warehouse contains ten tables covering
validated source records, trip events, lifecycle state,
rejected records and processing-run audits.

### Data Types

- Identifiers: VARCHAR / STRING
- Timestamps: TIMESTAMPTZ / TIMESTAMP
- Monetary values: DECIMAL(18,2) / NUMERIC
- Coordinates and measurements: DOUBLE / FLOAT64
- Counts: BIGINT / INT64
- Flags: BOOLEAN / BOOL

### Business Keys

Each refined table has a defined primary key.

DuckDB enforces primary-key uniqueness and CHECK
constraints.

BigQuery primary keys are informational and NOT ENFORCED.
Equivalent business validation and deduplication must
be implemented through transformation SQL.

### Validation Rules

- Non-negative payment amounts and expected fares
- Valid GPS coordinate ranges
- Non-negative speed and valid heading
- Positive vehicle capacity
- Supported trip lifecycle states
- Non-negative lifecycle durations
- Valid timestamp chronology
- Non-negative processing counts

Mandatory-field completeness and cross-table integrity
will be checked during raw-to-refined transformations.

### Verification Commands

python src/warehouse/generate_refined_ddl.py
python src/warehouse/initialize_refined_tables.py
python -m pytest tests/unit/test_refined_constraints.py -v

### Evidence

- evidence/screenshots/warehouse/05_refined_tables_verification.png
- evidence/screenshots/warehouse/06_refined_constraint_testing.png
- evidence/screenshots/warehouse/07_bigquery_refined_ddl.png

### Deployment Status

DuckDB: local implementation.

BigQuery: equivalent DDL prepared, live deployment pending.

## Raw Loading and Payment Deduplication

A reusable raw loader supports CSV and NDJSON
source files for all seven raw warehouse tables.

### Implemented Features

- Source record preservation
- Batch identification
- Source row traceability
- SHA-256 record hashing
- Original record payload preservation
- UTC ingestion timestamps
- Safe SQL type conversion
- Deterministic ROW_NUMBER deduplication
- Invalid-record classification

### Controlled Payment Test Fixture

Expected results:

| Metric | Expected Value |
|---|---:|
| Raw records | 10 |
| Valid unique records | 4 |
| Duplicate records | 2 |
| Invalid records | 4 |
| Valid payment total | INR 1200 |

### Replay Testing

The same fixture is loaded three times.

Expected raw arrivals: 30
Expected unique payment records: 4
Expected unique payment total: INR 1200

Raw arrivals are intentionally preserved.
Deduplicated query results must not inflate.

### Test Command

python -m pytest tests/unit/test_raw_payment_processing.py -v

### Evidence

evidence/screenshots/warehouse/08_raw_loading_deduplication_tests.png

### Current Scope

Payment validation and deduplication are implemented
as temporary SQL views.

Persistent refined MERGE, transaction-reference
reconciliation, conflicting payment updates,
cross-table integrity and durable rejection auditing
remain subsequent implementation milestones.

This is a local DuckDB implementation.
