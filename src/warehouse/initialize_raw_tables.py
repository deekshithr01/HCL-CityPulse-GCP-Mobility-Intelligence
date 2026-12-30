import json
from pathlib import Path

import duckdb

from generate_raw_ddl import TABLES


ROOT = Path(__file__).resolve().parents[2]

CONFIG = json.loads(
    (ROOT / "config/project_config.json").read_text()
)

DATABASE = ROOT / CONFIG["warehouse"]["local_database"]

DDL = ROOT / "sql/ddl/02_create_raw_tables_duckdb.sql"

METADATA = {
    "batch_id",
    "source_file",
    "source_row_number",
    "ingestion_timestamp",
    "ingestion_date",
    "record_hash",
    "schema_version",
    "raw_payload",
}


def main():

    print("=" * 70)
    print("CITYPULSE - RAW WAREHOUSE TABLE VERIFICATION")
    print("=" * 70)

    with duckdb.connect(str(DATABASE)) as con:

        con.execute(
            "CREATE SCHEMA IF NOT EXISTS citypulse_raw"
        )

        con.execute(DDL.read_text())

        passed = 0

        for table, fields in TABLES.items():

            columns = con.execute("""
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = 'citypulse_raw'
                  AND table_name = ?
            """, [table]).fetchall()

            actual = {row[0] for row in columns}
            expected = set(fields) | METADATA

            missing = expected - actual

            if missing:
                print(f"[FAIL] {table}: Missing {missing}")
                continue

            passed += 1

            print(
                f"[PASS] {table:<20} "
                f"Columns: {len(actual)}"
            )

        print("-" * 70)
        print(f"Raw tables verified: {passed}/7")

        if passed != len(TABLES):
            raise RuntimeError("Raw table validation failed")

        print("RAW TABLE INITIALIZATION: PASS")
        print("=" * 70)


if __name__ == "__main__":
    main()
