
import json
from pathlib import Path
from datetime import datetime, timezone

import duckdb


DEFAULT_DATABASE = Path("data/citypulse.duckdb")
DEFAULT_OUTPUT = Path("outputs/reports/source_target_reconciliation.json")

TABLES = [
    "trips",
    "payments",
    "gps_events",
    "vehicles",
    "drivers",
    "service_incidents",
]


def run_source_target_reconciliation(
    database_path=DEFAULT_DATABASE,
    output_path=DEFAULT_OUTPUT,
):
    """Compare raw and refined counts and report explained exceptions."""

    database_path = Path(database_path)
    output_path = Path(output_path)

    if not database_path.exists():
        raise FileNotFoundError(f"Database not found: {database_path}")

    con = duckdb.connect(str(database_path), read_only=True)

    results = []
    total_raw = 0
    total_refined = 0
    total_explained = 0
    total_unexplained = 0

    try:
        # Count known rejected GPS records.
        invalid_gps = con.execute("""
            SELECT COUNT(*)
            FROM citypulse_refined.rejected_events
            WHERE source_table = 'gps_events'
              AND reason_code = 'INVALID_LATITUDE'
        """).fetchone()[0]

        # Count extra copies of duplicate raw GPS event IDs.
        duplicate_gps = con.execute("""
            SELECT COUNT(*) - COUNT(DISTINCT event_id)
            FROM citypulse_raw.gps_events
        """).fetchone()[0]

        explained_gps = invalid_gps + duplicate_gps

        for table in TABLES:
            raw_count = con.execute(
                f"SELECT COUNT(*) FROM citypulse_raw.{table}"
            ).fetchone()[0]

            refined_count = con.execute(
                f"SELECT COUNT(*) FROM citypulse_refined.{table}"
            ).fetchone()[0]

            difference = refined_count - raw_count

            explained = 0
            if table == "gps_events":
                explained = min(explained_gps, max(0, raw_count - refined_count))

            unexplained = difference + explained

            if unexplained == 0:
                status = (
                    "MATCH" if difference == 0
                    else "RECONCILED_WITH_EXCEPTIONS"
                )
            else:
                status = "REVIEW"

            results.append({
                "table": table,
                "raw_records": raw_count,
                "refined_records": refined_count,
                "difference": difference,
                "explained_exceptions": explained,
                "unexplained_difference": unexplained,
                "status": status,
            })

            total_raw += raw_count
            total_refined += refined_count
            total_explained += explained
            total_unexplained += unexplained

    finally:
        con.close()

    total_difference = total_refined - total_raw

    if total_unexplained == 0 and total_explained > 0:
        overall_status = "PASS_WITH_EXPLAINED_EXCEPTIONS"
    elif total_unexplained == 0:
        overall_status = "PASS"
    else:
        overall_status = "REVIEW"

    report = {
        "report_name": "CityPulse Source-to-Target Reconciliation",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "database": str(database_path),
        "table_results": results,
        "gps_exception_details": {
            "invalid_gps_records_rejected": invalid_gps,
            "duplicate_raw_gps_copies": duplicate_gps,
            "total_explained_gps_exceptions": explained_gps,
        },
        "summary": {
            "total_raw_records": total_raw,
            "total_refined_records": total_refined,
            "total_difference": total_difference,
            "total_explained_exceptions": total_explained,
            "total_unexplained_difference": total_unexplained,
            "matched_tables": sum(
                item["status"] == "MATCH" for item in results
            ),
            "tables_requiring_review": sum(
                item["status"] == "REVIEW" for item in results
            ),
        },
        "overall_status": overall_status,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\nCITYPULSE SOURCE-TO-TARGET RECONCILIATION")
    print("-" * 75)

    for item in results:
        print(
            f"{item['table']:20} "
            f"RAW={item['raw_records']:8} "
            f"REFINED={item['refined_records']:8} "
            f"DIFF={item['difference']:5} "
            f"EXPLAINED={item['explained_exceptions']:3} "
            f"[{item['status']}]"
        )

    print("-" * 75)
    print(f"Total raw records:          {total_raw}")
    print(f"Total refined records:      {total_refined}")
    print(f"Total count difference:     {total_difference}")
    print(f"Explained exceptions:       {total_explained}")
    print(f"Unexplained difference:     {total_unexplained}")
    print(f"Overall status:             {overall_status}")
    print(f"Report saved to:            {output_path.resolve()}")

    return report


if __name__ == "__main__":
    run_source_target_reconciliation()
