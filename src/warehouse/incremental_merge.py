from pathlib import Path

from trip_lifecycle import reconstruct_all

ROOT = Path(__file__).resolve().parents[2]

SQL_DIR = ROOT / "sql/transformations"


def merge_payments(con):

    con.execute(
        (SQL_DIR /
         "01_validate_payments_duckdb.sql").read_text()
    )

    con.execute(
        (SQL_DIR /
         "03_merge_payments_duckdb.sql").read_text()
    )

    return con.execute("""
        SELECT
            COUNT(*),
            COALESCE(SUM(amount), 0)
        FROM citypulse_refined.payments
    """).fetchone()


def merge_trip_lifecycle(con):

    records = reconstruct_all(con)

    con.execute("""
        CREATE OR REPLACE TEMP TABLE lifecycle_stage AS
        SELECT *
        FROM citypulse_refined.trip_lifecycle
        WHERE FALSE
    """)

    records = [
        record for record in records
        if record["current_status"] is not None
    ]

    if records:

        columns = list(records[0].keys())

        placeholders = ", ".join(
            ["?"] * len(columns)
        )

        sql = (
            "INSERT INTO lifecycle_stage "
            f"({', '.join(columns)}) "
            f"VALUES ({placeholders})"
        )

        con.executemany(
            sql,
            [
                [record[column] for column in columns]
                for record in records
            ],
        )

        con.execute(
            (SQL_DIR /
             "04_merge_trip_lifecycle_duckdb.sql"
             ).read_text()
        )

    return con.execute("""
        SELECT COUNT(*)
        FROM citypulse_refined.trip_lifecycle
    """).fetchone()[0]


def execute_incremental_merge(con):

    con.execute("BEGIN TRANSACTION")

    try:

        payment_count, payment_total = (
            merge_payments(con)
        )

        lifecycle_count = merge_trip_lifecycle(con)

        con.execute("COMMIT")

        return {
            "status": "PASS",
            "payment_count": payment_count,
            "payment_total": payment_total,
            "lifecycle_count": lifecycle_count,
        }

    except Exception:

        con.execute("ROLLBACK")
        raise
