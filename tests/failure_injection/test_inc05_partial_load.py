
import sys
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[2]

sys.path.insert(
    0, str(ROOT / "src/warehouse")
)

from raw_loader import load_raw

from partial_load_recovery import (
    execute_recoverable_pipeline,
    get_checkpoint,
    warehouse_totals,
    InjectedPublicationFailure,
)

BATCH = "INC05_TEST_BATCH"


@pytest.fixture
def con(tmp_path):

    connection = duckdb.connect(
        str(tmp_path / "inc05.duckdb")
    )

    try:

        # Initialize warehouse schemas and tables.
        for filename in [
            "01_create_schemas.sql",
            "02_create_raw_tables_duckdb.sql",
            "03_create_refined_tables_duckdb.sql",
        ]:
            connection.execute(
                (ROOT / "sql/ddl" / filename).read_text()
            )

        # Seed matching trips for valid payment records.
        connection.execute("""
            INSERT INTO citypulse_refined.trips (
                trip_id,
                trip_status,
                expected_fare
            )
            VALUES
                ('TRIP001', 'COMPLETED', 250.00),
                ('TRIP002', 'COMPLETED', 350.00),
                ('TRIP003', 'COMPLETED', 150.00),
                ('TRIP008', 'COMPLETED', 450.00)
        """)

        # Load raw payment fixture.
        load_raw(
            connection,
            "payments",
            ROOT / "tests/fixtures/warehouse/payments.csv",
            BATCH,
        )

        yield connection

    finally:
        connection.close()


def inject_failure(con):

    with pytest.raises(InjectedPublicationFailure):

        execute_recoverable_pipeline(
            con,
            BATCH,
            inject_failure=True,
        )


def test_failure_is_detected(con):

    inject_failure(con)

    checkpoint = get_checkpoint(con, BATCH)

    assert checkpoint["pipeline_status"] == "FAILED"
    assert checkpoint["last_error"]


def test_refined_data_survives_failure(con):

    inject_failure(con)

    totals = warehouse_totals(con)

    assert totals["refined_count"] == 4
    assert totals["refined_amount"] == 1200


def test_mart_publication_rolled_back(con):

    inject_failure(con)

    totals = warehouse_totals(con)

    assert totals["mart_count"] == 0
    assert totals["mart_amount"] == 0


def test_partial_load_checkpoint(con):

    inject_failure(con)

    checkpoint = get_checkpoint(con, BATCH)

    assert checkpoint["refined_status"] == "SUCCESS"
    assert checkpoint["mart_status"] == "FAILED"
    assert checkpoint["attempt_count"] == 1


def test_recovery_execution(con):

    inject_failure(con)

    result = execute_recoverable_pipeline(
        con,
        BATCH
    )

    assert result["pipeline_status"] == "SUCCESS"
    assert result["attempt_count"] == 2


def test_recovered_totals_match(con):

    inject_failure(con)

    result = execute_recoverable_pipeline(
        con,
        BATCH
    )

    assert result["refined_count"] == 4
    assert result["mart_count"] == 4
    assert result["refined_amount"] == 1200
    assert result["mart_amount"] == 1200
    assert result["reconciled"] is True


def test_repeated_recovery_no_inflation(con):

    inject_failure(con)

    for _ in range(3):

        result = execute_recoverable_pipeline(
            con,
            BATCH
        )

        assert result["refined_count"] == 4
        assert result["mart_count"] == 4
        assert result["mart_amount"] == 1200


def test_raw_data_unchanged(con):

    inject_failure(con)

    execute_recoverable_pipeline(
        con,
        BATCH
    )

    count = con.execute("""
        SELECT COUNT(*)
        FROM citypulse_raw.payments
    """).fetchone()[0]

    assert count == 10


def test_recovery_preserves_existing_mart(con):

    execute_recoverable_pipeline(
        con,
        BATCH
    )

    before = warehouse_totals(con)

    inject_failure(con)

    after = warehouse_totals(con)

    assert before == after


def test_recovery_clears_error(con):

    inject_failure(con)

    execute_recoverable_pipeline(
        con,
        BATCH
    )

    checkpoint = get_checkpoint(con, BATCH)

    assert checkpoint["last_error"] is None


def test_rejection_count_not_inflated(con):

    inject_failure(con)

    for _ in range(3):
        execute_recoverable_pipeline(
            con,
            BATCH
        )

    count = con.execute("""
        SELECT COUNT(*)
        FROM citypulse_refined.rejected_events
    """).fetchone()[0]

    assert count == 4


def test_recovery_after_database_reopen(con):

    inject_failure(con)

    database = con.execute("""
        SELECT path
        FROM duckdb_databases()
        WHERE NOT internal
          AND path IS NOT NULL
    """).fetchone()[0]

    with duckdb.connect(database) as reopened:

        checkpoint = get_checkpoint(
            reopened,
            BATCH
        )

        assert checkpoint["pipeline_status"] == "FAILED"

        result = execute_recoverable_pipeline(
            reopened,
            BATCH
        )

        assert result["pipeline_status"] == "SUCCESS"
        assert result["reconciled"] is True
