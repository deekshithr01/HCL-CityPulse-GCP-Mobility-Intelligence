from pathlib import Path

import duckdb

from raw_loader import load_raw
from warehouse_audit import execute_audited_payment_processing

ROOT = Path(__file__).resolve().parents[2]


def main():

    with duckdb.connect(":memory:") as con:

        for filename in [
            "01_create_schemas.sql",
            "02_create_raw_tables_duckdb.sql",
            "03_create_refined_tables_duckdb.sql",
        ]:
            con.execute(
                (ROOT / "sql/ddl" /
                 filename).read_text()
            )

        load_raw(
            con,
            "payments",
            ROOT / "tests/fixtures/warehouse/payments.csv",
            "AUDIT_DEMO_BATCH",
        )

        result = execute_audited_payment_processing(con)

        print("=" * 70)
        print("CITYPULSE - WAREHOUSE AUDIT REPORT")
        print("=" * 70)
        print("Mode: LOCAL TEST FIXTURE")

        for key, value in result.items():
            print(f"{key:<30}: {value}")

        print("-" * 70)
        print("REJECTION REASON SUMMARY")

        rows = con.execute("""
            SELECT reason_code, COUNT(*)
            FROM citypulse_refined.rejected_events
            GROUP BY reason_code
            ORDER BY reason_code
        """).fetchall()

        for reason, count in rows:
            print(f"{reason:<30}: {count}")

        print("-" * 70)

        assert result["reconciled"]
        assert result["persistent_payment_count"] == 4
        assert result["persistent_payment_total"] == 1200
        assert result["persistent_rejection_count"] == 4

        print("WAREHOUSE AUDIT DEMONSTRATION: PASS")
        print("=" * 70)


if __name__ == "__main__":
    main()
