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
