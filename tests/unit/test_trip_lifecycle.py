import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

sys.path.insert(
    0, str(ROOT / "src/warehouse")
)

from trip_lifecycle import reconstruct_trip


BASE = datetime(
    2026, 12, 30, 8, 0,
    tzinfo=timezone.utc,
)


def event(number, status, minute):
    return {
        "event_id": f"EVT{number:03}",
        "trip_id": "TRIP001",
        "trip_status": status,
        "event_time": BASE + timedelta(minutes=minute),
        "source_sequence": number,
        "driver_id": "DRV001",
        "vehicle_id": "VEH001",
    }


@pytest.fixture
def events():
    return [
        event(1, "BOOKED", 0),
        event(2, "DRIVER_ASSIGNED", 2),
        event(3, "ARRIVED", 5),
        event(4, "STARTED", 7),
        event(5, "COMPLETED", 27),
    ]


def test_normal_lifecycle(events):
    result = reconstruct_trip("TRIP001", events)

    assert result["current_status"] == "COMPLETED"
    assert result["invalid_sequence"] is False


def test_out_of_order_events(events):
    shuffled = [
        events[4], events[2], events[0],
        events[3], events[1],
    ]

    assert reconstruct_trip(
        "TRIP001", shuffled
    ) == reconstruct_trip("TRIP001", events)


def test_duplicate_event_replay(events):
    assert reconstruct_trip(
        "TRIP001", events * 3
    ) == reconstruct_trip("TRIP001", events)


def test_waiting_time(events):
    result = reconstruct_trip("TRIP001", events)
    assert result["wait_minutes"] == 5


def test_trip_duration(events):
    result = reconstruct_trip("TRIP001", events)
    assert result["duration_minutes"] == 20


def test_stale_event_after_completion(events):
    stale = event(6, "DRIVER_ASSIGNED", 30)

    result = reconstruct_trip(
        "TRIP001", events + [stale]
    )

    assert result["current_status"] == "COMPLETED"
    assert result["last_event_id"] == "EVT005"
    assert result["invalid_sequence"] is True


def test_cancelled_trip(events):
    cancelled = event(6, "CANCELLED", 3)

    result = reconstruct_trip(
        "TRIP001",
        events[:2] + [cancelled],
    )

    assert result["current_status"] == "CANCELLED"

    assert (
        result["cancellation_stage"]
        == "DRIVER_ASSIGNED"
    )


def test_impossible_transition(events):
    result = reconstruct_trip(
        "TRIP001",
        [events[0], events[4]],
    )

    assert result["invalid_sequence"] is True
    assert result["current_status"] == "BOOKED"


def test_late_event_correction(events):
    incomplete = [
        events[0], events[1],
        events[3], events[4],
    ]

    before = reconstruct_trip(
        "TRIP001", incomplete
    )

    after = reconstruct_trip(
        "TRIP001", incomplete + [events[2]]
    )

    assert before["invalid_sequence"] is True
    assert after["current_status"] == "COMPLETED"
    assert after["invalid_sequence"] is False


def test_terminal_cancelled_state(events):
    cancelled = event(6, "CANCELLED", 3)

    result = reconstruct_trip(
        "TRIP001",
        events[:2] + [cancelled] + events[2:],
    )

    assert result["current_status"] == "CANCELLED"
    assert result["invalid_sequence"] is True


def test_deterministic_timestamp_tie():
    records = [
        event(1, "BOOKED", 0),
        event(2, "DRIVER_ASSIGNED", 0),
        event(3, "ARRIVED", 0),
    ]

    result = reconstruct_trip(
        "TRIP001", list(reversed(records))
    )

    assert result["current_status"] == "ARRIVED"
    assert result["last_event_id"] == "EVT003"


def test_empty_event_history():
    result = reconstruct_trip("TRIP001", [])

    assert result["current_status"] is None
    assert result["duration_minutes"] is None
