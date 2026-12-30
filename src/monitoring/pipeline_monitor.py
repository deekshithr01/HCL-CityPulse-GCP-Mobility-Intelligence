import json
from pathlib import Path
from datetime import datetime, timezone

import duckdb

DB_PATH = Path("data/citypulse.duckdb")
OUTPUT_PATH = Path("outputs/reports/pipeline_monitoring.json")


def run_monitoring():
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found: {DB_PATH}")

    connection = duckdb.connect(str(DB_PATH), read_only=True)

    try:
        runs = connection.execute("""
            SELECT run_id, pipeline_stage, started_at, completed_at,
                   status, input_count, output_count, rejected_count,
                   duplicate_count, error_message
            FROM citypulse_refined.processing_runs
            ORDER BY started_at DESC
        """).fetchdf()

        now = datetime.now(timezone.utc)

        report = {
            "generated_at": now.isoformat(),
            "total_runs": len(runs),
            "successful_runs": int((runs["status"] == "SUCCESS").sum()),
            "failed_runs": int((runs["status"] != "SUCCESS").sum()),
            "total_rejected_records": int(runs["rejected_count"].fillna(0).sum()),
            "total_duplicate_records": int(runs["duplicate_count"].fillna(0).sum()),
            "latest_execution": None
        }

        if not runs.empty:
            latest = runs.iloc[0]
            duration = None
            freshness = None

            if latest["started_at"] is not None and latest["completed_at"] is not None:
                duration = (
                    latest["completed_at"] - latest["started_at"]
                ).total_seconds()

            if latest["completed_at"] is not None:
                freshness = (
                    now - latest["completed_at"].to_pydatetime()
                ).total_seconds() / 60

            report["latest_execution"] = {
                "run_id": str(latest["run_id"]),
                "pipeline_stage": str(latest["pipeline_stage"]),
                "status": str(latest["status"]),
                "input_count": int(latest["input_count"] or 0),
                "output_count": int(latest["output_count"] or 0),
                "rejected_count": int(latest["rejected_count"] or 0),
                "duplicate_count": int(latest["duplicate_count"] or 0),
                "duration_seconds": duration,
                "freshness_minutes": freshness,
                "error_message": latest["error_message"]
            }

        OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT_PATH.write_text(json.dumps(report, indent=4), encoding="utf-8")

        print("\nCITYPULSE PIPELINE MONITORING")
        print("-" * 40)
        print(json.dumps(report, indent=4))
        print(f"\nReport saved: {OUTPUT_PATH}")

    finally:
        connection.close()


if __name__ == "__main__":
    run_monitoring()
