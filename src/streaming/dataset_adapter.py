
import csv
import json
from pathlib import Path
from datetime import datetime, timedelta


def read_ndjson(path):
    with open(path, encoding="utf-8") as file:
        for line in file:
            if line.strip():
                try:
                    yield json.loads(line)
                except json.JSONDecodeError:
                    yield line.strip()


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as file:
        yield from csv.DictReader(file)


def simulated_publish_time(event_time):
    try:
        timestamp = datetime.fromisoformat(
            event_time.replace("Z", "+00:00")
        )

        return (
            timestamp + timedelta(seconds=30)
        ).isoformat()

    except (ValueError, AttributeError, TypeError):
        return event_time


def load_streaming_events(raw_directory):

    root = Path(raw_directory)

    trips = {
        row["trip_id"]: row
        for row in read_csv(root / "trips.csv")
    }

    events = []

    # Trip lifecycle events
    for event in read_ndjson(root / "stream_events.json"):

        if isinstance(event, dict):
            payload = event.get("payload")

            if isinstance(payload, dict):
                trip = trips.get(payload.get("trip_id"), {})

                payload.setdefault(
                    "pickup_zone",
                    trip.get("pickup_zone", "UNKNOWN")
                )

        events.append(event)

    # GPS events
    for gps in read_ndjson(root / "gps_events.json"):

        if not isinstance(gps, dict):
            events.append(gps)
            continue

        trip = trips.get(gps.get("trip_id"), {})

        payload = {
            **gps,
            "service_zone": trip.get(
                "pickup_zone", "UNKNOWN"
            )
        }

        events.append({
            "event_id": gps.get("event_id"),
            "event_type": "GPS",
            "event_time": gps.get("event_time"),
            "publish_time": simulated_publish_time(
                gps.get("event_time")
            ),
            "schema_version": "1.0",
            "payload": payload
        })

    # Payment events
    for payment in read_csv(root / "payments.csv"):

        payload = dict(payment)

        try:
            payload["amount"] = float(payment["amount"])
        except (ValueError, TypeError):
            pass

        trip = trips.get(payment.get("trip_id"), {})

        payload["pickup_zone"] = trip.get(
            "pickup_zone", "UNKNOWN"
        )

        payment_id = payment.get("payment_id")

        events.append({
            "event_id": (
                f"PAYMENT_{payment_id}"
                if payment_id else None
            ),
            "event_type": "PAYMENT",
            "event_time": payment.get("payment_time"),
            "publish_time": simulated_publish_time(
                payment.get("payment_time")
            ),
            "schema_version": "1.0",
            "payload": payload
        })

    return events
