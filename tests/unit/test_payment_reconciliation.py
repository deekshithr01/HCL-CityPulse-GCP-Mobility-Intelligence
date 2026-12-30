
import duckdb
import pytest

from src.reconciliation.payment_reconciliation import run_reconciliation


@pytest.fixture
def database(tmp_path):
    """Create an isolated test database."""

    db_path = tmp_path / "test_citypulse.duckdb"
    con = duckdb.connect(str(db_path))

    con.execute("CREATE SCHEMA citypulse_refined")

    con.execute("""
        CREATE TABLE citypulse_refined.trips (
            trip_id VARCHAR,
            trip_status VARCHAR,
            expected_fare DECIMAL(18,2)
        )
    """)

    con.execute("""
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

    yield con, db_path

    # Ensure the connection is closed after each test.
    con.close()


def test_clean_data_allows_publication(database):
    con, db_path = database

    con.execute("""
        INSERT INTO citypulse_refined.trips
        VALUES ('TRIP001', 'COMPLETED', 250.00)
    """)

    con.execute("""
        INSERT INTO citypulse_refined.payments
        VALUES (
            'PAY001', 'TRIP001',
            '2026-12-30 08:00:00+00',
            250.00, 'SUCCESS', 'UPI', 'TXN001'
        )
    """)

    con.close()

    report = run_reconciliation(db_path)

    assert report["publication_gate"]["status"] == "PASS"
    assert (
        report["publication_gate"]["trusted_revenue_publication_allowed"]
        is True
    )


def test_duplicate_reference_blocks_publication(database):
    con, db_path = database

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

    con.close()

    report = run_reconciliation(db_path)

    assert report["publication_gate"]["status"] == "BLOCKED"
    assert "DUPLICATE_TRANSACTION_REFERENCE" in (
        report["publication_gate"]["critical_issues"]
    )


def test_orphan_payment_blocks_publication(database):
    con, db_path = database

    con.execute("""
        INSERT INTO citypulse_refined.payments
        VALUES (
            'PAY001', 'MISSING_TRIP',
            '2026-12-30 08:00:00+00',
            250.00, 'SUCCESS', 'UPI', 'TXN001'
        )
    """)

    con.close()

    report = run_reconciliation(db_path)

    assert report["publication_gate"]["status"] == "BLOCKED"
    assert "ORPHAN_PAYMENT" in (
        report["publication_gate"]["critical_issues"]
    )


def test_fare_mismatch_blocks_publication(database):
    con, db_path = database

    con.execute("""
        INSERT INTO citypulse_refined.trips
        VALUES ('TRIP001', 'COMPLETED', 250.00)
    """)

    con.execute("""
        INSERT INTO citypulse_refined.payments
        VALUES (
            'PAY001', 'TRIP001',
            '2026-12-30 08:00:00+00',
            300.00, 'SUCCESS', 'UPI', 'TXN001'
        )
    """)

    con.close()

    report = run_reconciliation(db_path)

    assert report["publication_gate"]["status"] == "BLOCKED"
    assert "PAYMENT_FARE_MISMATCH" in (
        report["publication_gate"]["critical_issues"]
    )
