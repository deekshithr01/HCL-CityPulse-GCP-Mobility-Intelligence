import sys
import json
import time
import subprocess
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src/warehouse"))

import duckdb
from src.warehouse.streaming_adapter import load_streaming_events
from incremental_merge import merge_trip_lifecycle

BATCH = "citypulse_day09_001"
RAW = ROOT / "data/raw" / f"batch_id={BATCH}"
OUTPUT = ROOT / "outputs/streaming/unified"
DB = ROOT / "data/citypulse_unified.duckdb"
REPORTS = ROOT / "outputs/reports"
REPORT = REPORTS / "unified_pipeline_execution.json"

REPORTS.mkdir(parents=True, exist_ok=True)

results = []
pipeline_start = time.perf_counter()


def stage(name, action):
    start = time.perf_counter()
    print(f"\nSTART: {name}", flush=True)

    try:
        details = action()

        results.append({
            "stage": name,
            "status": "PASS",
            "seconds": round(time.perf_counter() - start, 3),
            "details": details
        })

        print(f"PASS: {name}", flush=True)

    except Exception as exc:
        results.append({
            "stage": name,
            "status": "FAIL",
            "error": str(exc),
            "seconds": round(time.perf_counter() - start, 3)
        })
        raise


def command(*args):
    subprocess.run(
        [sys.executable, *map(str, args)],
        cwd=ROOT,
        check=True
    )


def generate():
    if RAW.exists() and any(RAW.iterdir()):
        print("Preserving existing raw batch.")
    else:
        command("scripts/generate_data.py")

    required = [
        "trips.csv",
        "gps_events.json",
        "payments.csv",
        "vehicles.csv",
        "drivers.csv",
        "service_incidents.csv",
        "stream_events.json"
    ]

    missing = [f for f in required if not (RAW / f).is_file()]

    if missing:
        raise RuntimeError(f"Missing source files: {missing}")

    return {"source_files": len(required)}


def ingestion():
    command("src/orchestration/batch_runner.py")

    report = json.loads(
        (REPORTS / "batch_execution.json").read_text()
    )

    if report.get("status") != "SUCCESS":
        raise RuntimeError(
            f"Batch status not SUCCESS: {report}"
        )

    return report


def streaming():
    command(
        "-m", "scripts.run_streaming_pipeline",
        "--input", RAW,
        "--output", OUTPUT
    )

    report = json.loads(
        (OUTPUT / "processing_summary.json").read_text()
    )

    if report.get("reconciliation_status") != "PASSED":
        raise RuntimeError("Streaming reconciliation failed")

    return report


def warehouse():
    path = REPORTS / "unified_warehouse_execution.json"

    command(
        "src/warehouse/run_warehouse.py",
        "--source-dir", RAW,
        "--batch-id", BATCH,
        "--database", DB,
        "--report", path
    )

    report = json.loads(path.read_text())

    if report.get("status") != "BATCH_PROCESSING_COMPLETED":
        raise RuntimeError("Warehouse processing incomplete")

    return {"status": report["status"]}


def streaming_adapter():
    con = duckdb.connect(str(DB))

    try:
        return load_streaming_events(
            con,
            OUTPUT / "processed_events.json",
            BATCH
        )
    finally:
        con.close()


def lifecycle():
    con = duckdb.connect(str(DB))

    try:
        con.execute("BEGIN TRANSACTION").fetchall()

        count = merge_trip_lifecycle(con)

        mismatches = con.execute("""
            SELECT COUNT(*)
            FROM citypulse_refined.trips t
            LEFT JOIN citypulse_refined.trip_lifecycle l
            ON t.trip_id = l.trip_id
            WHERE t.trip_status
                  IS DISTINCT FROM l.current_status
        """).fetchall()[0][0]

        if count != 25000 or mismatches != 0:
            raise RuntimeError(
                f"Lifecycle integrity failed: {count}, {mismatches}"
            )

        con.execute("COMMIT").fetchall()

        return {
            "reconstructed_trips": count,
            "final_state_mismatches": mismatches
        }

    except Exception:
        con.execute("ROLLBACK").fetchall()
        raise

    finally:
        con.close()


status = "CORE_PIPELINE_COMPLETED"

try:
    stage("Dataset generation", generate)
    stage("Batch ingestion", ingestion)
    stage("Streaming processing", streaming)
    stage("Warehouse processing", warehouse)
    stage("Streaming warehouse adapter", streaming_adapter)
    stage("Lifecycle reconstruction", lifecycle)

except Exception as exc:
    status = "FAILED"
    print(f"\nPIPELINE FAILED: {exc}", flush=True)

finally:
    report = {
        "project": "CityPulse",
        "batch_id": BATCH,
        "deployment_mode": "LOCAL_SIMULATION",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "stages_passed": sum(
            r["status"] == "PASS" for r in results
        ),
        "stages": results,
        "execution_seconds": round(
            time.perf_counter() - pipeline_start, 3
        ),
        "payment_reconciliation": "PENDING_INTEGRATION",
        "operational_analytics": "PENDING_INTEGRATION",
        "trusted_revenue_publication": "NOT_ATTEMPTED",
        "full_acceptance_completed": False
    }

    REPORT.write_text(json.dumps(report, indent=2, default=str))

    print("\nFINAL PIPELINE SUMMARY")

    for result in results:
        print(result["stage"], ":", result["status"])

    print("Overall status:", status)
    print("Execution seconds:", report["execution_seconds"])
    print("Report:", REPORT)

sys.exit(1 if status == "FAILED" else 0)
