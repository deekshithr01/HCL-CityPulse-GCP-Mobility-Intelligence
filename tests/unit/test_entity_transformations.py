import sys
from pathlib import Path
from datetime import timezone

import pytest

ROOT = Path(__file__).resolve().parents[2]

sys.path.insert(0, str(ROOT / "src/warehouse"))

from entity_transformations import (
    convert_value,
    validate_entity,
    ValidationError,
)


def vehicle():

    return {
        "vehicle_id": "VEH001",
        "vehicle_type": "CAR",
        "capacity": "4",
        "service_zone": "ZONE01",
        "active_flag": "true",
    }


def driver():

    return {
        "driver_id": "DRV001",
        "driver_type": "FULL_TIME",
        "home_zone": "ZONE01",
        "active_flag": "true",
    }


def trip():

    return {
        "trip_id": "TRIP001",
        "booking_id": "BOOK001",
        "rider_id": "RIDER001",
        "driver_id": "DRV001",
        "vehicle_id": "VEH001",
        "pickup_zone": "ZONE01",
        "drop_zone": "ZONE02",
        "booking_time": "2026-12-30T08:00:00Z",
        "driver_arrival_time": "2026-12-30T08:05:00Z",
        "trip_start_time": "2026-12-30T08:10:00Z",
        "trip_end_time": "2026-12-30T08:30:00Z",
        "trip_status": "COMPLETED",
        "expected_fare": "250.00",
        "booking_channel": "MOBILE",
    }


def gps():

    return {
        "event_id": "GPS001",
        "trip_id": "TRIP001",
        "vehicle_id": "VEH001",
        "event_time": "2026-12-30T08:15:00Z",
        "latitude": "12.9716",
        "longitude": "77.5946",
        "speed_kmph": "35",
        "heading": "180",
        "device_id": "DEVICE001",
    }


def incident():

    return {
        "incident_id": "INC001",
        "trip_id": "TRIP001",
        "incident_time": "2026-12-30T08:15:00Z",
        "incident_type": "DELAY",
        "severity": "MEDIUM",
        "resolution_status": "RESOLVED",
        "resolution_time": "2026-12-30T08:25:00Z",
    }


@pytest.mark.parametrize(
    "table,factory",
    [
        ("vehicles", vehicle),
        ("drivers", driver),
        ("trips", trip),
        ("gps_events", gps),
        ("service_incidents", incident),
    ],
)
def test_valid_entities(table, factory):

    result = validate_entity(table, factory())

    assert result


@pytest.mark.parametrize(
    "table,factory,field,value,reason",
    [
        (
            "vehicles", vehicle, "capacity", "0",
            "INVALID_CAPACITY",
        ),
        (
            "vehicles", vehicle, "vehicle_id", "",
            "MISSING_VEHICLE_ID",
        ),
        (
            "drivers", driver, "active_flag", "UNKNOWN",
            "INVALID_ACTIVE_FLAG",
        ),
        (
            "drivers", driver, "driver_id", "",
            "MISSING_DRIVER_ID",
        ),
        (
            "trips", trip, "trip_status", "UNKNOWN",
            "INVALID_TRIP_STATUS",
        ),
        (
            "trips", trip, "expected_fare", "-100",
            "NEGATIVE_EXPECTED_FARE",
        ),
        (
            "trips", trip, "booking_time", "INVALID",
            "INVALID_BOOKING_TIME",
        ),
        (
            "trips", trip, "trip_end_time",
            "2026-12-30T07:00:00Z",
            "INVALID_TRIP_CHRONOLOGY",
        ),
        (
            "trips", trip, "trip_end_time", "",
            "MISSING_COMPLETED_TRIP_TIMESTAMPS",
        ),
        (
            "gps_events", gps, "latitude", "95",
            "INVALID_LATITUDE",
        ),
        (
            "gps_events", gps, "longitude", "200",
            "INVALID_LONGITUDE",
        ),
        (
            "gps_events", gps, "speed_kmph", "-5",
            "INVALID_SPEED",
        ),
        (
            "gps_events", gps, "heading", "360",
            "INVALID_HEADING",
        ),
        (
            "gps_events", gps, "latitude", "NaN",
            "INVALID_LATITUDE",
        ),
        (
            "service_incidents", incident,
            "resolution_time",
            "2026-12-30T07:00:00Z",
            "INVALID_INCIDENT_CHRONOLOGY",
        ),
    ],
)
def test_invalid_entities(
    table, factory, field, value, reason
):

    raw = factory()
    raw[field] = value

    with pytest.raises(
        ValidationError, match=reason
    ):
        validate_entity(table, raw)


def test_integer_conversion():

    assert convert_value("4", "int") == 4


def test_boolean_conversion():

    assert convert_value("false", "bool") is False


def test_timestamp_conversion():

    result = convert_value(
        "2026-12-30T08:00:00Z", "ts"
    )

    assert result.tzinfo == timezone.utc


def test_optional_value():

    assert convert_value("", "ts") is None


def test_cancelled_trip():

    raw = trip()

    raw["trip_status"] = "CANCELLED"
    raw["trip_start_time"] = ""
    raw["trip_end_time"] = ""

    result = validate_entity("trips", raw)

    assert result["trip_status"] == "CANCELLED"


def test_booking_channel_normalization():

    raw = trip()
    raw["booking_channel"] = "mobile"

    result = validate_entity("trips", raw)

    assert result["booking_channel"] == "MOBILE"
