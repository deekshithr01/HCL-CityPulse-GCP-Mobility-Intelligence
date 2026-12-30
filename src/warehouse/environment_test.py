import sys
import duckdb
import pandas
import pyarrow
import pytest
import google.auth

from google.cloud import bigquery
from google.cloud import storage


def main():
    print("=" * 60)
    print("CITYPULSE - WAREHOUSE ENVIRONMENT VERIFICATION")
    print("=" * 60)

    print(f"Python Version : {sys.version.split()[0]}")
    print(f"DuckDB Version : {duckdb.__version__}")
    print(f"Pandas Version : {pandas.__version__}")
    print(f"PyArrow Version: {pyarrow.__version__}")
    print(f"Pytest Version : {pytest.__version__}")

    print("[PASS] Google BigQuery SDK imported")
    print("[PASS] Google Cloud Storage SDK imported")
    print("[PASS] Google authentication library imported")

    with duckdb.connect(":memory:") as connection:
        result = connection.execute(
            "SELECT COUNT(*) FROM range(1000)"
        ).fetchone()[0]

    assert result == 1000, "DuckDB verification failed"

    print(f"[PASS] DuckDB test query: {result} records")
    print("-" * 60)
    print("WAREHOUSE ENVIRONMENT: PASS")
    print("=" * 60)


if __name__ == "__main__":
    main()
