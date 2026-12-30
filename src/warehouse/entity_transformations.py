import pyarrow as pa
import hashlib
import math
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

from generate_refined_ddl import TABLES


ENTITIES = (
    "vehicles",
    "drivers",
    "trips",
    "gps_events",
    "service_incidents",
)

STATUSES = {
    "BOOKED",
    "DRIVER_ASSIGNED",
    "ARRIVED",
    "STARTED",
    "COMPLETED",
    "CANCELLED",
}

REQUIRED = {
    "vehicles": (
        "vehicle_id", "vehicle_type",
        "capacity", "service_zone", "active_flag",
    ),
    "drivers": (
        "driver_id", "driver_type",
        "home_zone", "active_flag",
    ),
    "trips": (
        "trip_id", "booking_id", "rider_id",
        "pickup_zone", "drop_zone",
        "booking_time", "trip_status",
    ),
    "gps_events": (
        "event_id", "trip_id", "vehicle_id",
        "event_time", "latitude", "longitude",
        "speed_kmph", "heading", "device_id",
    ),
    "service_incidents": (
        "incident_id", "trip_id",
        "incident_time", "incident_type",
        "severity", "resolution_status",
    ),
}


class ValidationError(ValueError):
    pass


def convert_value(value, kind):

    if value is None or str(value).strip() == "":
        return None

    text = str(value).strip()

    if kind == "str":
        return text

    if kind == "int":
        number = int(text)

        if not -(2**63) <= number < 2**63:
            raise ValueError("Integer out of range")

        return number

    if kind == "float":
        number = float(text)

        if not math.isfinite(number):
            raise ValueError("Non-finite number")

        return number

    if kind == "money":
        number = Decimal(text)

        if not number.is_finite():
            raise ValueError("Invalid decimal")

        if abs(number) >= Decimal("10000000000000000"):
            raise ValueError("Decimal out of range")

        if number != number.quantize(Decimal("0.01")):
            raise ValueError("Excess decimal precision")

        return number

    if kind == "bool":
        if text.lower() in {"true", "1", "yes"}:
            return True

        if text.lower() in {"false", "0", "no"}:
            return False

        raise ValueError("Invalid boolean")

    if kind == "ts":
        timestamp = datetime.fromisoformat(
            text.replace("Z", "+00:00")
        )

        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(
                tzinfo=timezone.utc
            )

        return timestamp.astimezone(timezone.utc)

    raise ValueError(f"Unsupported type: {kind}")


def validate_entity(table, raw):

    if table not in ENTITIES:
        raise ValueError("Unsupported entity")

    record = {}

    for field, kind in TABLES[table].items():

        try:
            record[field] = convert_value(
                raw.get(field), kind
            )

        except (
            ValueError,
            TypeError,
            InvalidOperation,
            OverflowError,
        ) as exc:

            raise ValidationError(
                f"INVALID_{field.upper()}"
            ) from exc

    for field in REQUIRED[table]:

        if record[field] is None:
            raise ValidationError(
                f"MISSING_{field.upper()}"
            )

    if table == "vehicles":

        if record["capacity"] <= 0:
            raise ValidationError("INVALID_CAPACITY")

    if table == "trips":

        status = record["trip_status"].upper()
        record["trip_status"] = status

        if status not in STATUSES:
            raise ValidationError("INVALID_TRIP_STATUS")

        fare = record["expected_fare"]

        if fare is not None and fare < 0:
            raise ValidationError("NEGATIVE_EXPECTED_FARE")

        booked = record["booking_time"]
        started = record["trip_start_time"]
        ended = record["trip_end_time"]
        arrived = record["driver_arrival_time"]

        if started and started < booked:
            raise ValidationError("INVALID_TRIP_CHRONOLOGY")

        if ended and ended < booked:
            raise ValidationError("INVALID_TRIP_CHRONOLOGY")

        if started and ended and ended < started:
            raise ValidationError("INVALID_TRIP_CHRONOLOGY")

        if arrived and arrived < booked:
            raise ValidationError("INVALID_ARRIVAL_TIME")

        if arrived and started and arrived > started:
            raise ValidationError("INVALID_ARRIVAL_TIME")

        if status == "COMPLETED" and not (
            started and ended
        ):
            raise ValidationError(
                "MISSING_COMPLETED_TRIP_TIMESTAMPS"
            )

        channel = record["booking_channel"]

        if channel is not None:

            channel = channel.upper()

            if channel not in {
                "WEB", "MOBILE", "CALL_CENTER"
            }:
                raise ValidationError(
                    "INVALID_BOOKING_CHANNEL"
                )

            record["booking_channel"] = channel

    if table == "gps_events":

        if not -90 <= record["latitude"] <= 90:
            raise ValidationError("INVALID_LATITUDE")

        if not -180 <= record["longitude"] <= 180:
            raise ValidationError("INVALID_LONGITUDE")

        if record["speed_kmph"] < 0:
            raise ValidationError("INVALID_SPEED")

        if not 0 <= record["heading"] < 360:
            raise ValidationError("INVALID_HEADING")

        if record["processing_time"] is None:
            record["processing_time"] = raw.get(
                "ingestion_timestamp"
            )

    if table == "service_incidents":

        resolved = record["resolution_time"]

        if resolved and resolved < record["incident_time"]:
            raise ValidationError(
                "INVALID_INCIDENT_CHRONOLOGY"
            )

    return record


def persist_rejection(con, table, raw, reason):

    key = next(iter(TABLES[table]))

    payload = raw.get("raw_payload") or ""

    record_hash = raw.get("record_hash") or (
        hashlib.sha256(payload.encode()).hexdigest()
    )

    rejection_id = hashlib.sha256(
        f"{table}|{record_hash}|{reason}".encode()
    ).hexdigest()

    con.execute(
        """
        INSERT INTO citypulse_refined.rejected_events (
            rejection_id,
            source_table,
            business_key,
            reason_code,
            reason_detail,
            raw_payload,
            rejected_at,
            batch_id,
            record_hash,
            updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, now(), ?, ?, now())
        ON CONFLICT (rejection_id) DO NOTHING
        """,
        [
            rejection_id,
            table,
            raw.get(key),
            reason,
            reason,
            payload,
            raw.get("batch_id"),
            record_hash,
        ],
    )


def process_entity(con, table):

    if table not in ENTITIES:
        raise ValueError("Unsupported entity")

    fields = list(TABLES[table])
    key = fields[0]

    cursor = con.execute(
        f"""
        SELECT *
        FROM citypulse_raw.{table}
        ORDER BY
            ingestion_timestamp DESC NULLS LAST,
            batch_id DESC NULLS LAST,
            source_file DESC NULLS LAST,
            source_row_number DESC NULLS LAST,
            record_hash DESC NULLS LAST
        """
    )

    columns = [item[0] for item in cursor.description]
    rows = cursor.fetchall()

    metrics = {
        "table": table,
        "input_count": len(rows),
        "output_count": 0,
        "duplicate_count": 0,
        "rejected_count": 0,
    }

    accepted = {}

    for row in rows:

        raw = dict(zip(columns, row))

        try:
            record = validate_entity(table, raw)

        except ValidationError as exc:

            persist_rejection(
                con, table, raw, str(exc)
            )

            metrics["rejected_count"] += 1
            continue

        business_key = record[key]

        if business_key in accepted:

            metrics["duplicate_count"] += 1
            continue

        accepted[business_key] = [
            record[field] for field in fields
        ] + [
            raw.get("batch_id"),
            raw.get("record_hash"),
        ]

    insert_fields = fields + [
        "batch_id", "record_hash", "updated_at"
    ]

    placeholders = ", ".join(
        ["?"] * (len(insert_fields) - 1)
    )

    # Insert new business keys only.
    # Existing-key updates require an agreed version policy.
    statement = f"""
        INSERT INTO citypulse_refined.{table}
        ({", ".join(insert_fields)})
        VALUES ({placeholders}, now())
        ON CONFLICT ({key}) DO NOTHING
    """

    if accepted:

        rows = list(accepted.values())
        chunk_size = 10000

        fields = [
            field for field in insert_fields
            if field != "updated_at"
        ]

        quoted_fields = ", ".join(
            f'"{field}"' for field in fields
        )

        for offset in range(0, len(rows), chunk_size):

            chunk = rows[offset:offset + chunk_size]

            if any(len(row) != len(fields) for row in chunk):
                raise RuntimeError(
                    "Bulk insertion column count mismatch"
                )

            arrow_table = pa.table({
                field: [
                    row[index] for row in chunk
                ]
                for index, field in enumerate(fields)
            })

            con.fetchall()

            con.register(
                "_citypulse_refined_bulk_stage",
                arrow_table
            )

            try:
                con.execute(
                    f"INSERT INTO citypulse_refined.{table} "
                    f"({quoted_fields}, updated_at) "
                    f"SELECT {quoted_fields}, now() "
                    f"FROM _citypulse_refined_bulk_stage "
                    f"ON CONFLICT ({key}) DO NOTHING"
                ).fetchall()

            finally:
                con.unregister(
                    "_citypulse_refined_bulk_stage"
                )

    metrics["output_count"] = len(accepted)

    metrics["persistent_count"] = con.execute(
        f"SELECT COUNT(*) FROM citypulse_refined.{table}"
    ).fetchone()[0]

    metrics["reconciled"] = (
        metrics["input_count"]
        == metrics["output_count"]
        + metrics["duplicate_count"]
        + metrics["rejected_count"]
    )

    if not metrics["reconciled"]:
        raise RuntimeError("Entity reconciliation failed")

    return metrics


def execute_entity_processing(con):

    con.execute("BEGIN TRANSACTION")

    try:

        results = [
            process_entity(con, table)
            for table in ENTITIES
        ]

        con.execute("COMMIT")

        return results

    except Exception:

        con.execute("ROLLBACK")
        raise
