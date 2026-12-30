import json
from pathlib import Path

import duckdb

from generate_refined_ddl import TABLES, KEYS, TYPES

ROOT = Path(__file__).resolve().parents[2]

CONFIG = json.loads(
    (ROOT / "config/project_config.json").read_text()
)

DATABASE = ROOT / CONFIG["warehouse"]["local_database"]

DDL = ROOT / "sql/ddl/03_create_refined_tables_duckdb.sql"


def main():
    print("=" * 70)
    print("CITYPULSE - REFINED WAREHOUSE VERIFICATION")
    print("=" * 70)

    with duckdb.connect(str(DATABASE)) as con:

        con.execute(
            "CREATE SCHEMA IF NOT EXISTS citypulse_refined"
        )

        con.execute(DDL.read_text())

        passed = 0

        for table, fields in TABLES.items():

            actual = dict(con.execute("""
                SELECT column_name, data_type
                FROM information_schema.columns
                WHERE table_schema = 'citypulse_refined'
                  AND table_name = ?
            """, [table]).fetchall())

            expected = {
                name: TYPES["duckdb"][dtype]
                for name, dtype in fields.items()
            }

            expected.update({
                "batch_id": "VARCHAR",
                "record_hash": "VARCHAR",
                "updated_at": "TIMESTAMPTZ",
            })

            assert set(actual) == set(expected), (
                f"Column mismatch: {table}"
            )

            for column, dtype in expected.items():
                actual_type = actual[column].replace(" ", "")
                expected_type = dtype.replace(" ", "")

                if expected_type == "TIMESTAMPTZ":
                    expected_type = "TIMESTAMPWITHTIMEZONE"

                assert actual_type == expected_type, (
                    f"Type mismatch: {table}.{column}: "
                    f"{actual_type} != {expected_type}"
                )

            keys = con.execute("""
                SELECT constraint_column_names
                FROM duckdb_constraints()
                WHERE schema_name = 'citypulse_refined'
                  AND table_name = ?
                  AND constraint_type = 'PRIMARY KEY'
            """, [table]).fetchall()

            assert keys == [([KEYS[table]],)], (
                f"Primary key mismatch: {table}"
            )

            passed += 1

            print(
                f"[PASS] {table:<20} "
                f"Columns: {len(actual):<3} "
                f"PK: {KEYS[table]}"
            )

        print("-" * 70)
        print(f"Refined tables verified: {passed}/10")
        print("REFINED TABLE INITIALIZATION: PASS")
        print("=" * 70)


if __name__ == "__main__":
    main()
