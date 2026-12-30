"""Integrate processed streaming events into the refined warehouse."""

import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pyarrow as pa


VALID_STATES = {
    "BOOKED",
    "DRIVER_ASSIGNED",
    "ARRIVED",
    "STARTED",
    "COMPLETED",
    "CANCELLED",
}


def parse_timestamp(value):
    if not value:
        raise ValueError("Missing timestamp")

    result = datetime.fromisoformat(
        value.replace("Z", "+00:00")
    )

    if result.tzinfo is None:
        raise ValueError("Timestamp must include timezone")

    return result.astimezone(timezone.utc)


def transform_event(event, batch_id):
    payload = event["payload"]

    event_id = event["event_id"]
    trip_id = payload["trip_id"]
    status = payload["trip_status"]
    sequence = payload["source_sequence"]

    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("Missing or invalid event ID")

    if not isinstance(trip_id, str) or not trip_id.strip():
        raise ValueError("Missing or invalid trip ID")

    if status not in VALID_STATES:
        raise ValueError("Invalid trip status")

    if type(sequence) is not int or not 0 <= sequence < 2**63:
        raise ValueError("Invalid source sequence")

    for field in ("driver_id", "vehicle_id"):
        value = payload.get(field)
        if value is not None and not isinstance(value, str):
            raise ValueError(f"Invalid {field}")

    canonical = json.dumps(
        {
            "event_id": event_id,
            "event_type": event["event_type"],
            "event_time": event["event_time"],
            "payload": payload,
        },
        sort_keys=True,
        separators=(",", ":"),
    )

    return {
        "event_id": event_id,
        "trip_id": trip_id,
        "trip_status": status,
        "event_time": parse_timestamp(event["event_time"]),
        "publish_time": parse_timestamp(event["publish_time"]),
        "processing_time": parse_timestamp(event["processing_time"]),
        "source_sequence": sequence,
        "driver_id": payload.get("driver_id"),
        "vehicle_id": payload.get("vehicle_id"),
        "batch_id": batch_id,
        "record_hash": hashlib.sha256(
            canonical.encode("utf-8")
        ).hexdigest(),
        "updated_at": datetime.now(timezone.utc),
    }


def load_streaming_events(con, source_path, batch_id):
    events = json.loads(
        Path(source_path).read_text(encoding="utf-8")
    )

    if not isinstance(events, list):
        raise ValueError("Expected a JSON event array")

    counts = Counter()
    records = {}
    rejections = []

    for event in events:
        counts["input"] += 1

        if event.get("event_type") != "TRIP_STATUS":
            counts["non_trip_events"] += 1
            continue

        counts["trip_events"] += 1

        try:
            row = transform_event(event, batch_id)

            if row["event_id"] in records:
                existing = records[row["event_id"]]

                if existing["record_hash"] != row["record_hash"]:
                    raise ValueError("Conflicting duplicate event ID")

                counts["duplicates"] += 1
                continue

            records[row["event_id"]] = row

        except (KeyError, ValueError, TypeError, AttributeError) as exc:
            counts["rejected"] += 1

            rejections.append({
                "event_id": event.get("event_id"),
                "reason": str(exc),
            })

    if rejections:
        raise ValueError(
            f"Streaming validation failed: {rejections[:5]}"
        )

    assert counts["input"] == (
        counts["non_trip_events"]
        + len(records)
        + counts["duplicates"]
        + counts["rejected"]
    )

    con.execute("BEGIN TRANSACTION").fetchall()

    try:
        before = con.execute("""
            SELECT COUNT(*)
            FROM citypulse_refined.trip_events
        """).fetchall()[0][0]

        if records:
            arrow_table = pa.Table.from_pylist(
                list(records.values())
            )

            con.register("_streaming_stage", arrow_table)

            try:
                conflicts = con.execute("""
                    SELECT COUNT(*)
                    FROM _streaming_stage s
                    JOIN citypulse_refined.trip_events t
                    ON s.event_id = t.event_id
                    WHERE s.record_hash
                          IS DISTINCT FROM t.record_hash
                """).fetchall()[0][0]

                if conflicts:
                    raise ValueError(
                        f"{conflicts} conflicting stored event IDs"
                    )

                con.execute("""
                    INSERT INTO citypulse_refined.trip_events (
                        event_id, trip_id, trip_status,
                        event_time, publish_time, processing_time,
                        source_sequence, driver_id, vehicle_id,
                        batch_id, record_hash, updated_at
                    )
                    SELECT
                        event_id, trip_id, trip_status,
                        event_time, publish_time, processing_time,
                        source_sequence, driver_id, vehicle_id,
                        batch_id, record_hash, updated_at
                    FROM _streaming_stage
                    ON CONFLICT (event_id) DO NOTHING
                """).fetchall()

            finally:
                con.unregister("_streaming_stage")

        after = con.execute("""
            SELECT COUNT(*)
            FROM citypulse_refined.trip_events
        """).fetchall()[0][0]

        con.execute("COMMIT").fetchall()

    except Exception:
        con.execute("ROLLBACK").fetchall()
        raise

    return {
        "input_records": counts["input"],
        "trip_events": counts["trip_events"],
        "non_trip_events": counts["non_trip_events"],
        "valid_unique_events": len(records),
        "duplicate_events": counts["duplicates"],
        "rejected_events": counts["rejected"],
        "previously_loaded_events": len(records) - (after - before),
        "newly_inserted_events": after - before,
        "persistent_trip_events": after,
        "reconciliation_status": "PASS",
    }
