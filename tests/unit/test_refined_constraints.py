from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def con():
    connection = duckdb.connect(":memory:")

    connection.execute(
        "CREATE SCHEMA citypulse_refined"
    )

    connection.execute(
        (ROOT / "sql/ddl/"
         "03_create_refined_tables_duckdb.sql").read_text()
    )

    yield connection
    connection.close()


def test_valid_payment(con):
    con.execute("""
        INSERT INTO citypulse_refined.payments
        (payment_id, amount)
        VALUES ('PAY001', 500.00)
    """)

    assert con.execute("""
        SELECT COUNT(*) FROM citypulse_refined.payments
    """).fetchone()[0] == 1


def test_duplicate_primary_key(con):
    con.execute("""
        INSERT INTO citypulse_refined.payments
        (payment_id, amount)
        VALUES ('PAY001', 500.00)
    """)

    with pytest.raises(duckdb.ConstraintException):
        con.execute("""
            INSERT INTO citypulse_refined.payments
            (payment_id, amount)
            VALUES ('PAY001', 500.00)
        """)


@pytest.mark.parametrize("sql", [
    """
    INSERT INTO citypulse_refined.payments
    (payment_id, amount) VALUES ('P1', -100)
    """,
    """
    INSERT INTO citypulse_refined.gps_events
    (event_id, latitude) VALUES ('E1', 100)
    """,
    """
    INSERT INTO citypulse_refined.gps_events
    (event_id, longitude) VALUES ('E2', 200)
    """,
    """
    INSERT INTO citypulse_refined.gps_events
    (event_id, speed_kmph) VALUES ('E3', -20)
    """,
    """
    INSERT INTO citypulse_refined.vehicles
    (vehicle_id, capacity) VALUES ('V1', 0)
    """,
    """
    INSERT INTO citypulse_refined.trip_events
    (event_id, trip_status) VALUES ('E4', 'UNKNOWN')
    """,
    """
    INSERT INTO citypulse_refined.trips
    (trip_id, expected_fare) VALUES ('T1', -500)
    """,
    """
    INSERT INTO citypulse_refined.payments
    (payment_id, amount) VALUES (NULL, 500)
    """,
    """
    INSERT INTO citypulse_refined.trip_lifecycle
    (trip_id, duration_minutes) VALUES ('T2', -10)
    """,
    """
    INSERT INTO citypulse_refined.processing_runs
    (run_id, input_count) VALUES ('R1', -1)
    """,
])
def test_invalid_records_rejected(con, sql):
    with pytest.raises(duckdb.ConstraintException):
        con.execute(sql)
