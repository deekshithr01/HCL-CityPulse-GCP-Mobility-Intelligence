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
