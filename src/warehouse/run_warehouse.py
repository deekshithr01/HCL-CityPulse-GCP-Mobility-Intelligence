import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import duckdb

from raw_loader import load_raw
from entity_transformations import (
    execute_entity_processing,
)
from warehouse_audit import (
    execute_audited_payment_processing,
)
from incremental_merge import (
    merge_trip_lifecycle,
)


ROOT = Path(__file__).resolve().parents[2]

SOURCE_FILES = {
    "vehicles": "vehicles.csv",
    "drivers": "drivers.csv",
    "trips": "trips.csv",
    "gps_events": "gps_events.json",
    "payments": "payments.csv",
    "service_incidents": "service_incidents.csv",
    "stream_events": "stream_events.json",
}

DDL_FILES = [
    "01_create_schemas.sql",
    "02_create_raw_tables_duckdb.sql",
    "03_create_refined_tables_duckdb.sql",
]


def initialize_warehouse(con):

    for filename in DDL_FILES:

        path = ROOT / "sql/ddl" / filename

        con.execute(path.read_text())

    print("[PASS] Warehouse schemas and tables")


def validate_sources(source_dir):

    missing = [
        filename
        for filename in SOURCE_FILES.values()
        if not (source_dir / filename).is_file()
    ]

    if missing:

        raise FileNotFoundError(
            "Missing source files: "
            + ", ".join(missing)
        )


def load_sources(con, source_dir, batch_id):

    results = {}

    con.execute("BEGIN TRANSACTION")

    try:

        for table, filename in SOURCE_FILES.items():

            before = con.execute(
                f"""
                SELECT COUNT(*)
                FROM citypulse_raw.{table}
                """
            ).fetchone()[0]

            load_raw(
                con,
                table,
                source_dir / filename,
                batch_id,
            )

            after = con.execute(
                f"""
                SELECT COUNT(*)
                FROM citypulse_raw.{table}
                """
            ).fetchone()[0]

            results[table] = after - before

            print(
                f"[PASS] {table}: "
                f"{after - before} records loaded"
            )

        con.execute("COMMIT")

    except Exception:

        con.execute("ROLLBACK")
        raise

    return results


def warehouse_counts(con):

    results = {}

    for schema in [
        "citypulse_raw",
        "citypulse_refined",
        "citypulse_mart",
    ]:

        tables = con.execute(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = ?
              AND table_type = 'BASE TABLE'
            ORDER BY table_name
            """,
            [schema],
        ).fetchall()

        results[schema] = {}

        for (table,) in tables:

            results[schema][table] = con.execute(
                f'SELECT COUNT(*) FROM "{schema}"."{table}"'
            ).fetchone()[0]

    return results


def run_pipeline(con, source_dir, batch_id):

    started = time.perf_counter()

    validate_sources(source_dir)

    initialize_warehouse(con)

    raw_counts = load_sources(
        con, source_dir, batch_id
    )

    entities = execute_entity_processing(con)

    print("[PASS] Entity transformations")

    payments = execute_audited_payment_processing(
        con
    )

    print("[PASS] Payment processing and audit")

    event_count = con.execute(
        """
        SELECT COUNT(*)
        FROM citypulse_refined.trip_events
        """
    ).fetchone()[0]

    if event_count:

        con.execute("BEGIN TRANSACTION")

        try:

            lifecycle_count = merge_trip_lifecycle(
                con
            )

            con.execute("COMMIT")

        except Exception:

            con.execute("ROLLBACK")
            raise

        lifecycle_status = "PROCESSED"

    else:

        lifecycle_count = 0

        lifecycle_status = (
            "AWAITING_STREAMING_INTEGRATION"
        )

    report = {
        "project": "CityPulse",
        "deployment_mode": "LOCAL_DUCKDB",
        "batch_id": batch_id,
        "execution_timestamp": (
            datetime.now(timezone.utc).isoformat()
        ),
        "raw_records_loaded": raw_counts,
        "entity_processing": entities,
        "payment_processing": payments,
        "refined_trip_event_count": event_count,
        "lifecycle_count": lifecycle_count,
        "lifecycle_status": lifecycle_status,
        "warehouse_counts": warehouse_counts(con),
        "trusted_revenue_publication": (
            "NOT_ATTEMPTED"
        ),
        "status": "BATCH_PROCESSING_COMPLETED",
        "full_pipeline_acceptance": "PENDING",
        "execution_seconds": round(
            time.perf_counter() - started, 3
        ),
    }

    return report


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--source-dir",
        type=Path,
        required=True,
    )

    parser.add_argument(
        "--batch-id",
        required=True,
    )

    parser.add_argument(
        "--database",
        type=Path,
        default=ROOT / "data/citypulse.duckdb",
    )

    parser.add_argument(
        "--report",
        type=Path,
        default=(
            ROOT / "outputs/reports/"
            "warehouse_execution_report.json"
        ),
    )

    args = parser.parse_args()

    args.database.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    con = duckdb.connect(str(args.database))

    try:

        report = run_pipeline(
            con,
            args.source_dir,
            args.batch_id,
        )

        args.report.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        args.report.write_text(
            json.dumps(
                report,
                indent=4,
                default=str,
            )
        )

        print(json.dumps(
            report,
            indent=4,
            default=str,
        ))

        print(
            "WAREHOUSE BATCH PROCESSING: COMPLETED"
        )

    finally:

        con.close()


if __name__ == "__main__":
    main()
