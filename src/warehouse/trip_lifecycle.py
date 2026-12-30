from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

ORDERING_SQL = (
    ROOT / "sql/transformations/"
    "02_order_trip_events_duckdb.sql"
)

TRANSITIONS = {
    None: {"BOOKED"},
    "BOOKED": {"DRIVER_ASSIGNED", "CANCELLED"},
    "DRIVER_ASSIGNED": {"ARRIVED", "CANCELLED"},
    "ARRIVED": {"STARTED", "CANCELLED"},
    "STARTED": {"COMPLETED", "CANCELLED"},
    "COMPLETED": set(),
    "CANCELLED": set(),
}

TIMESTAMP_FIELDS = {
    "BOOKED": "booked_at",
    "DRIVER_ASSIGNED": "assigned_at",
    "ARRIVED": "arrived_at",
    "STARTED": "started_at",
    "COMPLETED": "completed_at",
    "CANCELLED": "cancelled_at",
}


def minutes_between(start, end):
    if start is None or end is None:
        return None

    return (end - start).total_seconds() / 60


def reconstruct_trip(trip_id, events):

    result = {
        "trip_id": trip_id,
        "current_status": None,
        "last_event_id": None,
        "last_event_time": None,
        "last_source_sequence": None,
        "booked_at": None,
        "assigned_at": None,
        "arrived_at": None,
        "started_at": None,
        "completed_at": None,
        "cancelled_at": None,
        "cancellation_stage": None,
        "wait_minutes": None,
        "duration_minutes": None,
        "invalid_sequence": False,
        "driver_id": None,
        "vehicle_id": None,
    }

    seen = set()

    events = sorted(
        events,
        key=lambda e: (
            e["event_time"],
            e["source_sequence"],
            e["event_id"],
        ),
    )

    for event in events:

        event_id = event["event_id"]

        if event_id in seen:
            continue

        seen.add(event_id)

        status = event["trip_status"]
        previous = result["current_status"]

        if status == previous:
            continue

        if status not in TRANSITIONS.get(previous, set()):
            result["invalid_sequence"] = True
            continue

        if status == "CANCELLED":
            result["cancellation_stage"] = previous

        result["current_status"] = status
        result["last_event_id"] = event_id
        result["last_event_time"] = event["event_time"]

        result["last_source_sequence"] = (
            event["source_sequence"]
        )

        result[TIMESTAMP_FIELDS[status]] = (
            event["event_time"]
        )

        if event.get("driver_id"):
            result["driver_id"] = event["driver_id"]

        if event.get("vehicle_id"):
            result["vehicle_id"] = event["vehicle_id"]

    result["wait_minutes"] = minutes_between(
        result["booked_at"],
        result["arrived_at"],
    )

    result["duration_minutes"] = minutes_between(
        result["started_at"],
        result["completed_at"],
    )

    return result


def reconstruct_all(con):

    con.execute(ORDERING_SQL.read_text())

    cursor = con.execute("""
        SELECT
            event_id,
            trip_id,
            trip_status,
            event_time,
            source_sequence,
            driver_id,
            vehicle_id
        FROM ordered_trip_events
        WHERE trip_id IS NOT NULL
          AND event_time IS NOT NULL
          AND source_sequence IS NOT NULL
        ORDER BY trip_id, event_order
    """)

    columns = [
        item[0] for item in cursor.description
    ]

    groups = {}

    for row in cursor.fetchall():

        event = dict(zip(columns, row))

        groups.setdefault(
            event["trip_id"], []
        ).append(event)

    return [
        reconstruct_trip(trip_id, events)
        for trip_id, events in sorted(groups.items())
    ]
