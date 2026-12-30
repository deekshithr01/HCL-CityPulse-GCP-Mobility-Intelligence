
import sys
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[2]

sys.path.insert(0, str(ROOT / "src" / "warehouse"))

from partial_load_recovery import (
    TrustedRevenuePublicationBlocked,
    initialize_recovery,
    publish_mart,
)


@pytest.fixture
def con():
    connection = duckdb.connect(":memory:")

    connection.execute("CREATE SCHEMA citypulse_raw")
    connection.execute("CREATE SCHEMA citypulse_refined")
    connection.execute("CREATE SCHEMA citypulse_mart")

    connection.execute("""
        CREATE TABLE citypulse_refined.trips (
            trip_id VARCHAR,
            trip_status VARCHAR,
            expected_fare DECIMAL(18,2)
        )
    """)

    connection.execute("""
        CREATE TABLE citypulse_refined.payments (
            payment_id VARCHAR,
            trip_id VARCHAR,
            payment_time TIMESTAMPTZ,
            amount DECIMAL(18,2),
            payment_status VARCHAR,
            payment_method VARCHAR,
            transaction_reference VARCHAR
        )
    """)

    initialize_recovery(connection)

    yield connection
    connection.close()


def seed_existing_mart(con):
    """Insert an existing trusted revenue record."""

    con.execute("""
        INSERT INTO citypulse_mart.payment_processing_summary
        VALUES (
            DATE '2026-12-29',
            1,
            250.00,
            CURRENT_TIMESTAMP
        )
    """)


def test_clean_payments_allow_publication(con):
    con.execute("""
        INSERT INTO citypulse_refined.trips
        VALUES ('TRIP001', 'COMPLETED', 250.00)
    """)

    con.execute("""
        INSERT INTO citypulse_refined.payments
        VALUES (
            'PAY001',
            'TRIP001',
            '2026-12-30 08:00:00+00',
            250.00,
            'SUCCESS',
            'UPI',
            'TXN001'
        )
    """)

    publish_mart(con)

    result = con.execute("""
        SELECT payment_count, payment_amount
        FROM citypulse_mart.payment_processing_summary
    """).fetchone()

    assert result == (1, 250.00)


def test_duplicate_reference_blocks_publication(con):
    seed_existing_mart(con)

    con.execute("""
        INSERT INTO citypulse_refined.trips
        VALUES ('TRIP001', 'COMPLETED', 250.00)
    """)

    con.execute("""
        INSERT INTO citypulse_refined.payments VALUES
        ('PAY001', 'TRIP001', '2026-12-30 08:00:00+00',
         250.00, 'SUCCESS', 'UPI', 'TXN001'),
        ('PAY002', 'TRIP001', '2026-12-30 08:01:00+00',
         250.00, 'SUCCESS', 'UPI', 'TXN001')
    """)

    with pytest.raises(TrustedRevenuePublicationBlocked):
        publish_mart(con)

    result = con.execute("""
        SELECT payment_count, payment_amount
        FROM citypulse_mart.payment_processing_summary
    """).fetchone()

    assert result == (1, 250.00)


def test_orphan_payment_blocks_publication(con):
    seed_existing_mart(con)

    con.execute("""
        INSERT INTO citypulse_refined.payments
        VALUES (
            'PAY001',
            'MISSING_TRIP',
            '2026-12-30 08:00:00+00',
            250.00,
            'SUCCESS',
            'UPI',
            'TXN001'
        )
    """)

    with pytest.raises(TrustedRevenuePublicationBlocked):
        publish_mart(con)

    result = con.execute("""
        SELECT payment_count, payment_amount
        FROM citypulse_mart.payment_processing_summary
    """).fetchone()

    assert result == (1, 250.00)


def test_fare_mismatch_blocks_publication(con):
    seed_existing_mart(con)

    con.execute("""
        INSERT INTO citypulse_refined.trips
        VALUES ('TRIP001', 'COMPLETED', 250.00)
    """)

    con.execute("""
        INSERT INTO citypulse_refined.payments
        VALUES (
            'PAY001',
            'TRIP001',
            '2026-12-30 08:00:00+00',
            300.00,
            'SUCCESS',
            'UPI',
            'TXN001'
        )
    """)

    with pytest.raises(TrustedRevenuePublicationBlocked):
        publish_mart(con)

    result = con.execute("""
        SELECT payment_count, payment_amount
        FROM citypulse_mart.payment_processing_summary
    """).fetchone()

    assert result == (1, 250.00)


def test_injected_failure_rolls_back_publication(con):
    con.execute("""
        INSERT INTO citypulse_refined.trips
        VALUES ('TRIP001', 'COMPLETED', 250.00)
    """)

    con.execute("""
        INSERT INTO citypulse_refined.payments
        VALUES (
            'PAY001',
            'TRIP001',
            '2026-12-30 08:00:00+00',
            250.00,
            'SUCCESS',
            'UPI',
            'TXN001'
        )
    """)

    seed_existing_mart(con)

    from partial_load_recovery import InjectedPublicationFailure

    with pytest.raises(InjectedPublicationFailure):
        publish_mart(con, inject_failure=True)

    result = con.execute("""
        SELECT payment_count, payment_amount
        FROM citypulse_mart.payment_processing_summary
    """).fetchone()

    assert result == (1, 250.00)
