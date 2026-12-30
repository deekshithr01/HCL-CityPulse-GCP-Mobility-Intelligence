"""Tests for streaming-to-warehouse integration."""

import json
from copy import deepcopy
from pathlib import Path

import duckdb
import pytest

from src.warehouse.streaming_adapter import (
    parse_timestamp,
    transform_event,
    load_streaming_events,
)


ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def con():
    connection = duckdb.connect(":memory:")

    for filename in [
        "01_create_schemas.sql",
        "03_create_refined_tables_duckdb.sql",
    ]:
        connection.execute(
            (ROOT / "sql" / "ddl" / filename).read_text()
        )

    yield connection
    connection.close()


@pytest.fixture
def event():
    return {
        "event_id": "EVT001",
        "event_type": "TRIP_STATUS",
        "event_time": "2026-12-30T10:00:00Z",
        "publish_time": "2026-12-30T10:00:01Z",
        "processing_time": "2026-12-30T10:00:02Z",
        "schema_version": "1.0",
        "payload": {
            "trip_id": "TRP001",
            "trip_status": "BOOKED",
            "source_sequence": 1,
            "driver_id": "DRV001",
            "vehicle_id": "VEH001",
        },
    }


def write_events(tmp_path, events):
    path = tmp_path / "events.json"
    path.write_text(json.dumps(events))
    return path


def count_events(con):
    return con.execute("""
        SELECT COUNT(*)
        FROM citypulse_refined.trip_events
    """).fetchone()[0]


def test_valid_transformation(event):
    row = transform_event(event, "BATCH001")

    assert row["event_id"] == "EVT001"
    assert row["trip_id"] == "TRP001"
    assert row["trip_status"] == "BOOKED"
    assert row["source_sequence"] == 1
    assert row["batch_id"] == "BATCH001"
    assert len(row["record_hash"]) == 64


def test_timestamp_utc_conversion():
    value = parse_timestamp(
        "2026-12-30T15:30:00+05:30"
    )
    assert value.hour == 10
    assert value.minute == 0


def test_timezone_required():
    with pytest.raises(ValueError):
        parse_timestamp("2026-12-30T10:00:00")


def test_invalid_status(event):
    event["payload"]["trip_status"] = "UNKNOWN"

    with pytest.raises(ValueError):
        transform_event(event, "BATCH001")


@pytest.mark.parametrize("sequence", [-1, True, "1", 1.5])
def test_invalid_sequence(event, sequence):
    event["payload"]["source_sequence"] = sequence

    with pytest.raises(ValueError):
        transform_event(event, "BATCH001")


def test_missing_event_id(event):
    event["event_id"] = ""

    with pytest.raises(ValueError):
        transform_event(event, "BATCH001")


def test_missing_trip_id(event):
    event["payload"]["trip_id"] = ""

    with pytest.raises(ValueError):
        transform_event(event, "BATCH001")


def test_hash_stability(event):
    first = transform_event(event, "BATCH001")
    second = transform_event(event, "BATCH002")

    assert first["record_hash"] == second["record_hash"]


def test_bulk_insert(con, event, tmp_path):
    path = write_events(tmp_path, [event])

    result = load_streaming_events(
        con, path, "BATCH001"
    )

    assert result["newly_inserted_events"] == 1
    assert result["persistent_trip_events"] == 1
    assert result["reconciliation_status"] == "PASS"


def test_non_trip_filtering(con, event, tmp_path):
    gps = {
        "event_id": "GPS001",
        "event_type": "GPS",
        "payload": {},
    }

    path = write_events(tmp_path, [event, gps])

    result = load_streaming_events(
        con, path, "BATCH001"
    )

    assert result["input_records"] == 2
    assert result["non_trip_events"] == 1
    assert count_events(con) == 1


def test_duplicate_in_same_batch(con, event, tmp_path):
    path = write_events(tmp_path, [event, event])

    result = load_streaming_events(
        con, path, "BATCH001"
    )

    assert result["duplicate_events"] == 1
    assert count_events(con) == 1


def test_three_replays(con, event, tmp_path):
    path = write_events(tmp_path, [event])

    load_streaming_events(con, path, "BATCH001")

    for _ in range(3):
        result = load_streaming_events(
            con, path, "BATCH001"
        )

        assert result["newly_inserted_events"] == 0
        assert result["previously_loaded_events"] == 1
        assert count_events(con) == 1


def test_conflicting_duplicate(con, event, tmp_path):
    conflict = deepcopy(event)
    conflict["payload"]["trip_status"] = "STARTED"

    path = write_events(tmp_path, [event, conflict])

    with pytest.raises(ValueError):
        load_streaming_events(con, path, "BATCH001")

    assert count_events(con) == 0


def test_existing_event_conflict(con, event, tmp_path):
    path = write_events(tmp_path, [event])
    load_streaming_events(con, path, "BATCH001")

    conflict = deepcopy(event)
    conflict["payload"]["trip_status"] = "STARTED"

    path = write_events(tmp_path, [conflict])

    with pytest.raises(ValueError):
        load_streaming_events(con, path, "BATCH002")

    assert count_events(con) == 1

    status = con.execute("""
        SELECT trip_status
        FROM citypulse_refined.trip_events
    """).fetchone()[0]

    assert status == "BOOKED"


def test_invalid_batch_no_partial_insert(con, event, tmp_path):
    invalid = deepcopy(event)
    invalid["event_id"] = "EVT002"
    invalid["payload"]["trip_status"] = "INVALID"

    path = write_events(tmp_path, [event, invalid])

    with pytest.raises(ValueError):
        load_streaming_events(con, path, "BATCH001")

    assert count_events(con) == 0


def test_empty_batch(con, tmp_path):
    path = write_events(tmp_path, [])

    result = load_streaming_events(
        con, path, "BATCH001"
    )

    assert result["input_records"] == 0
    assert result["newly_inserted_events"] == 0
    assert result["reconciliation_status"] == "PASS"


def test_invalid_json_structure(con, tmp_path):
    path = write_events(tmp_path, {"invalid": True})

    with pytest.raises(ValueError):
        load_streaming_events(con, path, "BATCH001")

    assert count_events(con) == 0
