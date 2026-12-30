import sys

from datetime import datetime, timedelta, timezone
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[2]

sys.path.insert(
    0, str(ROOT / "src/warehouse")
)

from raw_loader import load_raw

from incremental_merge import (
    execute_incremental_merge,
    merge_payments,
    merge_trip_lifecycle,
)

BASE = datetime(
    2026, 12, 30, 8, 0,
    tzinfo=timezone.utc,
)


@pytest.fixture
def con(tmp_path):

    connection = duckdb.connect(
        str(tmp_path / "warehouse_test.duckdb")
    )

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


def load_payments(con):

    return load_raw(
        con,
        "payments",
        ROOT / "tests/fixtures/warehouse/payments.csv",
        "TEST_BATCH_001",
    )


def insert_event(con, number, status, minute):

    con.execute("""
        INSERT INTO citypulse_refined.trip_events (
            event_id,
            trip_id,
            trip_status,
            event_time,
            source_sequence,
            driver_id,
            vehicle_id
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, [
        f"EVT{number:03}",
        "TRIP001",
        status,
        BASE + timedelta(minutes=minute),
        number,
        "DRV001",
        "VEH001",
    ])


def complete_trip(con):

    for number, status, minute in [
        (1, "BOOKED", 0),
        (2, "DRIVER_ASSIGNED", 2),
        (3, "ARRIVED", 5),
        (4, "STARTED", 7),
        (5, "COMPLETED", 27),
    ]:
        insert_event(
            con, number, status, minute
        )


def test_payment_initial_merge(con):

    load_payments(con)

    count, total = merge_payments(con)

    assert count == 4
    assert total == 1200


def test_payment_three_replays(con):

    for _ in range(3):

        load_payments(con)

        count, total = merge_payments(con)

        assert count == 4
        assert total == 1200

    raw_count = con.execute("""
        SELECT COUNT(*)
        FROM citypulse_raw.payments
    """).fetchone()[0]

    assert raw_count == 30


def test_payment_newer_update(con):

    load_payments(con)
    merge_payments(con)

    con.execute("""
        INSERT INTO citypulse_raw.payments (
            payment_id,
            trip_id,
            payment_time,
            amount,
            payment_status
        )
        VALUES (
            'PAY001',
            'TRIP001',
            '2026-12-30T09:00:00Z',
            '300.00',
            'SUCCESS'
        )
    """)

    count, total = merge_payments(con)

    assert count == 4
    assert total == 1250


def test_payment_stale_update(con):

    load_payments(con)
    merge_payments(con)

    con.execute("""
        INSERT INTO citypulse_raw.payments (
            payment_id,
            trip_id,
            payment_time,
            amount
        )
        VALUES (
            'PAY001',
            'TRIP001',
            '2026-12-30T07:00:00Z',
            '999.00'
        )
    """)

    count, total = merge_payments(con)

    assert count == 4
    assert total == 1200


def test_lifecycle_initial_merge(con):

    complete_trip(con)

    assert merge_trip_lifecycle(con) == 1

    result = con.execute("""
        SELECT current_status, duration_minutes
        FROM citypulse_refined.trip_lifecycle
    """).fetchone()

    assert result == ("COMPLETED", 20.0)


def test_lifecycle_repeated_merge(con):

    complete_trip(con)

    for _ in range(3):
        assert merge_trip_lifecycle(con) == 1


def test_out_of_order_persistent_state(con):

    for number, status, minute in [
        (5, "COMPLETED", 27),
        (3, "ARRIVED", 5),
        (1, "BOOKED", 0),
        (4, "STARTED", 7),
        (2, "DRIVER_ASSIGNED", 2),
    ]:
        insert_event(
            con, number, status, minute
        )

    merge_trip_lifecycle(con)

    status = con.execute("""
        SELECT current_status
        FROM citypulse_refined.trip_lifecycle
    """).fetchone()[0]

    assert status == "COMPLETED"


def test_lifecycle_stale_event(con):

    complete_trip(con)
    merge_trip_lifecycle(con)

    insert_event(
        con, 6, "DRIVER_ASSIGNED", 30
    )

    merge_trip_lifecycle(con)

    result = con.execute("""
        SELECT current_status, last_event_id
        FROM citypulse_refined.trip_lifecycle
    """).fetchone()

    assert result == ("COMPLETED", "EVT005")


def test_late_event_correction(con):

    for number, status, minute in [
        (1, "BOOKED", 0),
        (2, "DRIVER_ASSIGNED", 2),
        (4, "STARTED", 7),
        (5, "COMPLETED", 27),
    ]:
        insert_event(
            con, number, status, minute
        )

    merge_trip_lifecycle(con)

    before = con.execute("""
        SELECT invalid_sequence
        FROM citypulse_refined.trip_lifecycle
    """).fetchone()[0]

    assert before is True

    insert_event(con, 3, "ARRIVED", 5)

    merge_trip_lifecycle(con)

    after = con.execute("""
        SELECT current_status, invalid_sequence
        FROM citypulse_refined.trip_lifecycle
    """).fetchone()

    assert after == ("COMPLETED", False)


def test_combined_incremental_execution(con):

    load_payments(con)
    complete_trip(con)

    result = execute_incremental_merge(con)

    assert result["status"] == "PASS"
    assert result["payment_count"] == 4
    assert result["payment_total"] == 1200
    assert result["lifecycle_count"] == 1


def test_transaction_rollback(con):

    load_payments(con)

    con.execute("""
        DROP TABLE citypulse_refined.trip_events
    """)

    with pytest.raises(duckdb.Error):
        execute_incremental_merge(con)

    count = con.execute("""
        SELECT COUNT(*)
        FROM citypulse_refined.payments
    """).fetchone()[0]

    assert count == 0
