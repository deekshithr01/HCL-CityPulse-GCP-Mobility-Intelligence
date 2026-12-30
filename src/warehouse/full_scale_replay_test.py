import json
import shutil
import time
from pathlib import Path

import duckdb

from run_warehouse import run_pipeline


ROOT = Path(__file__).resolve().parents[2]

SOURCE = (
    ROOT.parent
    / "CityPulse-Ingestion-Integration"
    / "data/raw/batch_id=citypulse_day09_001"
)

ORIGINAL = ROOT / "data/citypulse_optimized_v2.duckdb"
REPLAY = ROOT / "data/citypulse_optimized_replay.duckdb"

REPORT = (
    ROOT / "outputs/reports/"
    "warehouse_full_scale_replay.json"
)

TABLES = [
    "vehicles",
    "drivers",
    "trips",
    "gps_events",
    "payments",
    "service_incidents",
    "rejected_events",
]


def snapshot(con):

    counts = {}

    for table in TABLES:

        counts[table] = con.execute(
            f"""
            SELECT COUNT(*)
            FROM citypulse_refined.{table}
            """
        ).fetchone()[0]

    counts["payment_total"] = str(
        con.execute("""
            SELECT SUM(amount)
            FROM citypulse_refined.payments
        """).fetchone()[0]
    )

    return counts


def main():

    if not ORIGINAL.is_file():
        raise FileNotFoundError(ORIGINAL)

    if REPLAY.exists():
        raise FileExistsError(
            "Replay database already exists. "
            "Inspect it before rerunning."
        )

    if Path(str(ORIGINAL) + ".wal").exists():
        raise RuntimeError(
            "Close all database connections "
            "before copying the integration database."
        )

    shutil.copy2(ORIGINAL, REPLAY)

    con = duckdb.connect(str(REPLAY))

    started = time.perf_counter()

    try:

        baseline = snapshot(con)

        print("BASELINE:", baseline, flush=True)

        results = []

        for attempt in range(1, 4):

            print(
                f"\n===== REPLAY {attempt} =====",
                flush=True
            )

            report = run_pipeline(
                con,
                SOURCE,
                "citypulse_day09_001"
            )

            current = snapshot(con)

            passed = current == baseline

            result = {
                "attempt": attempt,
                "batch_id": report["batch_id"],
                "raw_records_loaded": sum(
                    report["raw_records_loaded"].values()
                ),
                "refined_snapshot": current,
                "execution_seconds": (
                    report["execution_seconds"]
                ),
                "status": "PASS" if passed else "FAIL"
            }

            results.append(result)

            print(
                json.dumps(result, indent=2),
                flush=True
            )

            if not passed:
                raise AssertionError(
                    f"Replay {attempt} changed "
                    "refined counts or payment total"
                )

        final_report = {
            "scenario": "Full-scale batch replay",
            "deployment": "LOCAL_DUCKDB",
            "baseline": baseline,
            "replays": results,
            "status": "PASS",
            "total_execution_seconds": round(
                time.perf_counter() - started, 3
            )
        }

        REPORT.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        REPORT.write_text(
            json.dumps(final_report, indent=2)
        )

        print("\nFULL-SCALE REPLAY: 3/3 PASS")

    finally:

        con.close()


if __name__ == "__main__":
    main()
