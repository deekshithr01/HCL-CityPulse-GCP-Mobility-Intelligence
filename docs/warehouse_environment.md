# CityPulse - Warehouse Development Environment

## Owner

Deekshith R - BigQuery Warehouse Engineer

## Development Branch

feature/bigquery-warehouse

## Technology Stack

- Python 3.11
- DuckDB
- Pandas
- PyArrow
- Google Cloud BigQuery SDK
- Google Cloud Storage SDK
- Pytest

## Installation

python -m pip install -r requirements-warehouse.txt

## Environment Verification

python src/warehouse/environment_test.py

The verification script checks dependency imports
and executes a 1,000-record DuckDB query.

## Deployment Strategy

DuckDB provides a reproducible local warehouse equivalent.

Google Cloud SDKs support future live GCP integration,
subject to account permissions and billing availability.

Successful SDK imports do not establish live GCP connectivity.
Live authentication and connectivity require separate testing.

## Evidence

evidence/screenshots/warehouse/01_warehouse_environment_setup.png
