import sys
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[2]

sys.path.insert(
    0, str(ROOT / "src/warehouse")
)

from raw_loader import load_raw

from warehouse_audit import (
    execute_audited_payment_processing,
    payment_quality_metrics,
)


@pytest.fixture
def con():

    connection = duckdb.connect(":memory:")

    try:

        for filename in [
            "01_create_schemas.sql",
            "02_create_raw_tables_duckdb.sql",
            "03_create_refined_tables_duckdb.sql",
        ]:
            connection.execute(
                (ROOT / "sql/ddl" /
                 filename).read_text()
            )

        yield connection

    finally:
        connection.close()


def load_fixture(con):

    return load_raw(
        con,
        "payments",
        ROOT / "tests/fixtures/warehouse/payments.csv",
        "AUDIT_TEST_BATCH",
    )


def test_quality_metrics(con):

    load_fixture(con)

    result = payment_quality_metrics(con)

    assert result["input_count"] == 10
    assert result["output_count"] == 4
    assert result["duplicate_count"] == 2
    assert result["rejected_count"] == 4
    assert result["valid_percentage"] == 40.0
    assert result["reconciled"] is True


def test_persistent_rejections(con):

    load_fixture(con)

    result = execute_audited_payment_processing(con)

    assert result["persistent_rejection_count"] == 4


def test_rejection_reason_codes(con):

    load_fixture(con)
    execute_audited_payment_processing(con)

    reasons = {
        row[0]
        for row in con.execute("""
            SELECT reason_code
            FROM citypulse_refined.rejected_events
        """).fetchall()
    }

    assert reasons == {
        "MISSING_PAYMENT_ID",
        "INVALID_PAYMENT_TIME",
        "INVALID_AMOUNT",
        "NEGATIVE_AMOUNT",
    }


def test_rejection_payload_preserved(con):

    load_fixture(con)
    execute_audited_payment_processing(con)

    missing = con.execute("""
        SELECT COUNT(*)
        FROM citypulse_refined.rejected_events
        WHERE raw_payload IS NULL
           OR record_hash IS NULL
           OR rejection_id IS NULL
    """).fetchone()[0]

    assert missing == 0


def test_rejection_replay_protection(con):

    for _ in range(3):

        load_fixture(con)

        result = execute_audited_payment_processing(con)

        assert result["persistent_rejection_count"] == 4
        assert result["persistent_payment_count"] == 4
        assert result["persistent_payment_total"] == 1200


def test_successful_run_audit(con):

    load_fixture(con)

    result = execute_audited_payment_processing(con)

    audit = con.execute("""
        SELECT
            status,
            input_count,
            output_count,
            rejected_count,
            duplicate_count
        FROM citypulse_refined.processing_runs
        WHERE run_id = ?
    """, [result["run_id"]]).fetchone()

    assert audit == ("SUCCESS", 10, 4, 4, 2)


def test_run_timestamps(con):

    load_fixture(con)

    result = execute_audited_payment_processing(con)

    timestamps = con.execute("""
        SELECT started_at, completed_at
        FROM citypulse_refined.processing_runs
        WHERE run_id = ?
    """, [result["run_id"]]).fetchone()

    assert timestamps[0] is not None
    assert timestamps[1] is not None
    assert timestamps[1] >= timestamps[0]


def test_unique_run_identifiers(con):

    load_fixture(con)

    first = execute_audited_payment_processing(con)
    second = execute_audited_payment_processing(con)

    assert first["run_id"] != second["run_id"]


def test_failed_run_preserved(con):

    load_fixture(con)

    con.execute("""
        DROP TABLE citypulse_refined.rejected_events
    """)

    with pytest.raises(duckdb.Error):
        execute_audited_payment_processing(con)

    result = con.execute("""
        SELECT status, error_message
        FROM citypulse_refined.processing_runs
    """).fetchone()

    assert result[0] == "FAILED"
    assert result[1]


def test_failed_run_rolls_back_payments(con):

    load_fixture(con)

    con.execute("""
        DROP TABLE citypulse_refined.rejected_events
    """)

    with pytest.raises(duckdb.Error):
        execute_audited_payment_processing(con)

    count = con.execute("""
        SELECT COUNT(*)
        FROM citypulse_refined.payments
    """).fetchone()[0]

    assert count == 0


def test_empty_source_processing(con):

    result = execute_audited_payment_processing(con)

    assert result["status"] == "SUCCESS"
    assert result["input_count"] == 0
    assert result["output_count"] == 0
    assert result["reconciled"] is True
