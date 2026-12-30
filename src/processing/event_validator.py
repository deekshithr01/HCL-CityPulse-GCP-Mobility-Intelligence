
import json
import math
from datetime import datetime, timedelta


VALID_STATUSES = {
    "BOOKED",
    "DRIVER_ASSIGNED",
    "ARRIVED",
    "STARTED",
    "COMPLETED",
    "CANCELLED"
}

VALID_EVENT_TYPES = {
    "TRIP_STATUS",
    "GPS",
    "PAYMENT"
}


def valid_timestamp(value):
    try:
        timestamp = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
        return timestamp.utcoffset() == timedelta(0)
    except (ValueError, TypeError, AttributeError):
        return False


def valid_number(value, minimum, maximum=None):
    if isinstance(value, bool):
        return False

    if not isinstance(value, (int, float)):
        return False

    return (
        math.isfinite(value)
        and value >= minimum
        and (maximum is None or value <= maximum)
    )


def valid_id(value):
    return isinstance(value, str) and bool(value.strip())


def validate_event(raw_event):

    if isinstance(raw_event, str):
        try:
            event = json.loads(raw_event)
        except json.JSONDecodeError:
            return None, ["MALFORMED_JSON"]
    else:
        event = raw_event

    if not isinstance(event, dict):
        return None, ["INVALID_EVENT_FORMAT"]

    errors = []

    required_fields = [
        "event_id",
        "event_type",
        "event_time",
        "publish_time",
        "schema_version",
        "payload"
    ]

    for field in required_fields:
        if field not in event or event[field] is None:
            errors.append(f"MISSING_{field.upper()}")

    if errors:
        return event, errors

    if not valid_id(event["event_id"]):
        errors.append("INVALID_EVENT_ID")

    if event["schema_version"] != "1.0":
        errors.append("UNSUPPORTED_SCHEMA_VERSION")

    event_type = event["event_type"]

    if (
        not isinstance(event_type, str)
        or event_type not in VALID_EVENT_TYPES
    ):
        errors.append("UNSUPPORTED_EVENT_TYPE")

    for field in ["event_time", "publish_time"]:
        if not valid_timestamp(event[field]):
            errors.append(f"INVALID_{field.upper()}")

    payload = event["payload"]

    if not isinstance(payload, dict):
        errors.append("INVALID_PAYLOAD")
        return event, errors

    if not valid_id(payload.get("trip_id")):
        errors.append("INVALID_TRIP_ID")

    if event_type == "GPS":

        if not valid_id(payload.get("vehicle_id")):
            errors.append("INVALID_VEHICLE_ID")

        if not valid_number(
            payload.get("latitude"), -90, 90
        ):
            errors.append("INVALID_LATITUDE")

        if not valid_number(
            payload.get("longitude"), -180, 180
        ):
            errors.append("INVALID_LONGITUDE")

        if not valid_number(payload.get("speed_kmph"), 0):
            errors.append("INVALID_SPEED")

    elif event_type == "TRIP_STATUS":

        status = payload.get("trip_status")

        if (
            not isinstance(status, str)
            or status not in VALID_STATUSES
        ):
            errors.append("INVALID_TRIP_STATUS")

        sequence = payload.get("source_sequence")

        if (
            type(sequence) is not int
            or sequence < 0
        ):
            errors.append("INVALID_SOURCE_SEQUENCE")

    elif event_type == "PAYMENT":

        if not valid_id(payload.get("payment_id")):
            errors.append("INVALID_PAYMENT_ID")

        if not valid_number(payload.get("amount"), 0):
            errors.append("INVALID_PAYMENT_AMOUNT")

        if not valid_id(payload.get("transaction_reference")):
            errors.append("INVALID_TRANSACTION_REFERENCE")

        if not valid_id(payload.get("payment_status")):
            errors.append("INVALID_PAYMENT_STATUS")

    return event, errors
