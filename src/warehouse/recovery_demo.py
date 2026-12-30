from pathlib import Path

import duckdb

from raw_loader import load_raw

from partial_load_recovery import (
    execute_recoverable_pipeline,
    get_checkpoint,
    warehouse_totals,
    InjectedPublicationFailure,
)

ROOT = Path(__file__).resolve().parents[2]

BATCH = "INC05_DEMO_BATCH"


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
            BATCH,
        )

        print("=" * 70)
        print("CITYPULSE - INC-05 PARTIAL LOAD RECOVERY")
        print("Mode: LOCAL SIMULATION")
        print("=" * 70)

        print("\nPHASE 1: INJECTED FAILURE")

        try:

            execute_recoverable_pipeline(
                con,
                BATCH,
                inject_failure=True,
            )

        except InjectedPublicationFailure as exc:
            print(f"[EXPECTED FAILURE] {exc}")

        checkpoint = get_checkpoint(con, BATCH)
        totals = warehouse_totals(con)

        print("Refined status:", checkpoint["refined_status"])
        print("Mart status:", checkpoint["mart_status"])
        print("Pipeline status:", checkpoint["pipeline_status"])
        print("Refined records:", totals["refined_count"])
        print("Refined amount:", totals["refined_amount"])
        print("Mart records:", totals["mart_count"])

        assert checkpoint["pipeline_status"] == "FAILED"
        assert totals["refined_count"] == 4
        assert totals["mart_count"] == 0

        print("\nPHASE 2: RECOVERY EXECUTION")

        result = execute_recoverable_pipeline(
            con, BATCH
        )

        print("Pipeline status:", result["pipeline_status"])
        print("Attempt count:", result["attempt_count"])
        print("Refined records:", result["refined_count"])
        print("Mart records:", result["mart_count"])
        print("Refined amount:", result["refined_amount"])
        print("Mart amount:", result["mart_amount"])
        print("Reconciled:", result["reconciled"])

        assert result["pipeline_status"] == "SUCCESS"
        assert result["refined_count"] == 4
        assert result["mart_count"] == 4
        assert result["mart_amount"] == 1200
        assert result["reconciled"]

        print("\nPHASE 3: REPLAY VERIFICATION")

        for attempt in range(1, 4):

            result = execute_recoverable_pipeline(
                con, BATCH
            )

            assert result["mart_count"] == 4
            assert result["mart_amount"] == 1200

            print(
                f"[PASS] Replay {attempt}: "
                f"{result['mart_count']} records, "
                f"INR {result['mart_amount']}"
            )

        print("=" * 70)
        print("INC-05 CONTROLLED RECOVERY: PASS")
        print("=" * 70)


if __name__ == "__main__":
    main()
