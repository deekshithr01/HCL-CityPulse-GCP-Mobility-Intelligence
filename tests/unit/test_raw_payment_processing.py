import sys
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[2]

sys.path.insert(
    0, str(ROOT / "src" / "warehouse")
)

from raw_loader import load_raw


@pytest.fixture
def con():
    connection = duckdb.connect(":memory:")

    try:
        connection.execute(
            "CREATE SCHEMA citypulse_raw"
        )

        connection.execute(
            (ROOT / "sql/ddl/"
             "02_create_raw_tables_duckdb.sql").read_text()
        )

        loaded = load_raw(
            connection,
            "payments",
            ROOT / "tests/fixtures/warehouse/payments.csv",
            "TEST_BATCH_001",
        )

        assert loaded == 10

        connection.execute(
            (ROOT / "sql/transformations/"
             "01_validate_payments_duckdb.sql").read_text()
        )

        yield connection

    finally:
        connection.close()


def count(con, table):
    return con.execute(
        f"SELECT COUNT(*) FROM {table}"
    ).fetchone()[0]


def test_raw_record_preservation(con):
    assert count(con, "citypulse_raw.payments") == 10


def test_valid_unique_records(con):
    assert count(con, "valid_unique_payments") == 4


def test_duplicate_detection(con):
    assert count(con, "duplicate_payments") == 2


def test_invalid_record_detection(con):
    assert count(con, "invalid_payments") == 4


def test_record_reconciliation(con):
    assert count(con, "citypulse_raw.payments") == (
        count(con, "valid_unique_payments")
        + count(con, "duplicate_payments")
        + count(con, "invalid_payments")
    )


def test_unique_payment_identifiers(con):
    total, unique = con.execute("""
        SELECT COUNT(*), COUNT(DISTINCT payment_id)
        FROM valid_unique_payments
    """).fetchone()

    assert total == unique


def test_valid_payment_total(con):
    total = con.execute("""
        SELECT SUM(typed_amount)
        FROM valid_unique_payments
    """).fetchone()[0]

    assert total == 1200


def test_rejection_reason_codes(con):
    reasons = {
        row[0]
        for row in con.execute("""
            SELECT reason_code
            FROM invalid_payments
        """).fetchall()
    }

    assert reasons == {
        "MISSING_PAYMENT_ID",
        "INVALID_PAYMENT_TIME",
        "INVALID_AMOUNT",
        "NEGATIVE_AMOUNT",
    }


def test_ingestion_metadata(con):
    missing = con.execute("""
        SELECT COUNT(*)
        FROM citypulse_raw.payments
        WHERE batch_id IS NULL
           OR source_file IS NULL
           OR source_row_number IS NULL
           OR ingestion_timestamp IS NULL
           OR ingestion_date IS NULL
           OR record_hash IS NULL
           OR raw_payload IS NULL
    """).fetchone()[0]

    assert missing == 0


def test_duplicate_record_hashes(con):
    duplicates = con.execute("""
        SELECT COUNT(*)
        FROM (
            SELECT record_hash
            FROM citypulse_raw.payments
            GROUP BY record_hash
            HAVING COUNT(*) > 1
        )
    """).fetchone()[0]

    assert duplicates == 2


def test_three_batch_replays(con):
    source = ROOT / "tests/fixtures/warehouse/payments.csv"

    for _ in range(2):
        load_raw(
            con,
            "payments",
            source,
            "TEST_BATCH_001",
        )

    assert count(con, "citypulse_raw.payments") == 30
    assert count(con, "valid_unique_payments") == 4

    total = con.execute("""
        SELECT SUM(typed_amount)
        FROM valid_unique_payments
    """).fetchone()[0]

    assert total == 1200
