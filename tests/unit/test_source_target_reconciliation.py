
import duckdb

from src.reconciliation.source_target_reconciliation import (
    run_source_target_reconciliation,
)


TABLES = [
    "trips",
    "payments",
    "gps_events",
    "vehicles",
    "drivers",
    "service_incidents",
]


def create_test_database(database_path):
    """Create an isolated DuckDB database for reconciliation tests."""

    con = duckdb.connect(str(database_path))

    con.execute("CREATE SCHEMA citypulse_raw")
    con.execute("CREATE SCHEMA citypulse_refined")

    for table in TABLES:
        column = "event_id" if table == "gps_events" else "id"

        con.execute(
            f"CREATE TABLE citypulse_raw.{table} ({column} INTEGER)"
        )
        con.execute(
            f"CREATE TABLE citypulse_refined.{table} ({column} INTEGER)"
        )

    con.execute("""
        CREATE TABLE citypulse_refined.rejected_events (
            source_table VARCHAR,
            reason_code VARCHAR
        )
    """)

    con.close()


def test_matching_source_target_counts(tmp_path):
    """Matching source and target counts should pass."""

    database = tmp_path / "test.duckdb"
    output = tmp_path / "report.json"

    create_test_database(database)

    con = duckdb.connect(str(database))

    for table in TABLES:
        column = "event_id" if table == "gps_events" else "id"

        con.execute(
            f"INSERT INTO citypulse_raw.{table} VALUES (1)"
        )
        con.execute(
            f"INSERT INTO citypulse_refined.{table} VALUES (1)"
        )

    con.close()

    report = run_source_target_reconciliation(database, output)

    assert report["overall_status"] == "PASS"
    assert report["summary"]["total_unexplained_difference"] == 0
    assert report["summary"]["matched_tables"] == 6
    assert output.exists()


def test_explained_gps_exceptions(tmp_path):
    """Invalid and duplicate GPS records should be explained."""

    database = tmp_path / "test.duckdb"
    output = tmp_path / "report.json"

    create_test_database(database)

    con = duckdb.connect(str(database))

    # Three raw records: one invalid record and one duplicate copy.
    con.execute("""
        INSERT INTO citypulse_raw.gps_events
        VALUES (1), (2), (2)
    """)

    # One valid unique GPS record remains in refined data.
    con.execute("""
        INSERT INTO citypulse_refined.gps_events
        VALUES (2)
    """)

    con.execute("""
        INSERT INTO citypulse_refined.rejected_events
        VALUES ('gps_events', 'INVALID_LATITUDE')
    """)

    con.close()

    report = run_source_target_reconciliation(database, output)

    assert (
        report["overall_status"]
        == "PASS_WITH_EXPLAINED_EXCEPTIONS"
    )

    assert report["summary"]["total_unexplained_difference"] == 0

    assert (
        report["gps_exception_details"]["invalid_gps_records_rejected"]
        == 1
    )

    assert (
        report["gps_exception_details"]["duplicate_raw_gps_copies"]
        == 1
    )

    assert (
        report["gps_exception_details"]["total_explained_gps_exceptions"]
        == 2
    )


def test_unexplained_difference_triggers_review(tmp_path):
    """Unexplained record-count differences should trigger REVIEW."""

    database = tmp_path / "test.duckdb"
    output = tmp_path / "report.json"

    create_test_database(database)

    con = duckdb.connect(str(database))

    con.execute("""
        INSERT INTO citypulse_raw.trips
        VALUES (1), (2)
    """)

    con.execute("""
        INSERT INTO citypulse_refined.trips
        VALUES (1)
    """)

    con.close()

    report = run_source_target_reconciliation(database, output)

    assert report["overall_status"] == "REVIEW"

    assert (
        report["summary"]["total_unexplained_difference"] == -1
    )

    assert report["summary"]["tables_requiring_review"] == 1


def test_report_contains_all_reconciliation_tables(tmp_path):
    """The generated report should contain all six tables."""

    database = tmp_path / "test.duckdb"
    output = tmp_path / "report.json"

    create_test_database(database)

    report = run_source_target_reconciliation(database, output)

    reported_tables = [
        item["table"] for item in report["table_results"]
    ]

    assert reported_tables == TABLES
    assert output.exists()
