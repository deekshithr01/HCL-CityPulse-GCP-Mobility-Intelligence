
# CityPulse - Data Ingestion and Execution Guide

## 1. Overview

This guide explains how to generate, validate, and orchestrate the CityPulse synthetic datasets.

Project role: Data Ingestion and Orchestration Engineer
Batch ID: citypulse_day09_001
Schema version: 1.0
Data format: CSV and NDJSON
Timezone standard: UTC
Currency: INR

## 2. Prerequisites

- Python 3.11 or compatible environment
- Project dependencies installed
- Project repository cloned
- Synthetic source datasets generated

Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

## 3. Dataset Generation

Generate the seven synthetic datasets:

```powershell
python scripts/generate_data.py
```

Generated datasets:

| Dataset | Records |
|---|---:|
| trips.csv | 25,000 |
| gps_events.json | 50,003 |
| payments.csv | 25,002 |
| vehicles.csv | 500 |
| drivers.csv | 1,000 |
| service_incidents.csv | 1,000 |
| stream_events.json | 118,884 |
| Total | 221,389 |

Data location:

`data/raw/batch_id=citypulse_day09_001`

## 4. Data Validation

Execute the ingestion validator:

```powershell
python src/ingestion/validator.py
```

The validator checks dataset records, required fields, data types, business references, event identifiers, timestamps, and applicable business rules.

Invalid records are separated into quarantine outputs. Original raw input files remain unchanged.

Validation report:

`outputs/reports/ingestion_validation.json`

## 5. Batch Orchestration

Execute the batch orchestration pipeline:

```powershell
python src/orchestration/batch_runner.py
```

The orchestrator executes validation and provides:

- Maximum three execution attempts.
- Two-second retry delay.
- Execution timeout.
- Attempt history and exit codes.
- JSON execution report.
- Persistent execution logging.

Execution report:

`outputs/reports/batch_execution.json`

Execution log:

`logs/batch_execution.log`

## 6. Trip Event Transformation

Execute the reusable trip event transformation:

```powershell
python src/warehouse/transform_trip_events.py
```

This module:

- Reads raw TRIP_STATUS events.
- Extracts nested trip payload fields.
- Validates event identifiers and required fields.
- Rejects invalid event batches.
- Prevents duplicate event insertion.
- Preserves batch identifiers and record hashes.
- Loads records into `citypulse_refined.trip_events`.

## 7. Local Warehouse

The local DuckDB database is:

`data/citypulse.duckdb`

The local warehouse contains:

- Raw source tables.
- Refined entity tables.
- Refined trip events.
- Reconstructed trip lifecycle records.
- Processing audit records.

The database is excluded from Git tracking.

## 8. Generated Reports and Evidence

| Artifact | Location |
|---|---|
| Ingestion manifest | outputs/manifests/citypulse_day09_001.json |
| Validation report | outputs/reports/ingestion_validation.json |
| Batch execution report | outputs/reports/batch_execution.json |
| Execution log | logs/batch_execution.log |

## 9. Execution Notes

The verified implementation was executed locally using Python and DuckDB.

The local transformation and warehouse results do not imply that live GCP deployment has been completed.

Raw source data must remain unchanged. Repeated transformation execution must not create duplicate refined event identifiers.
