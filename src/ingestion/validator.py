
import csv
import json
from pathlib import Path
from datetime import datetime
from decimal import Decimal, InvalidOperation

BATCH_ID = "citypulse_day09_001"

RAW = Path("data/raw") / f"batch_id={BATCH_ID}"
CURATED = Path("data/curated") / f"batch_id={BATCH_ID}"
QUARANTINE = Path("data/quarantine") / f"batch_id={BATCH_ID}"
REPORT = Path("outputs/reports/ingestion_validation.json")

TRIP_STATUSES = {
    "BOOKED", "DRIVER_ASSIGNED", "ARRIVED",
    "STARTED", "COMPLETED", "CANCELLED"
}
PAYMENT_STATUSES = {"SUCCESS", "FAILED", "PARTIAL"}
PAYMENT_METHODS = {"CARD", "CASH", "UPI"}
VEHICLE_TYPES = {"BIKE", "SEDAN", "SUV"}

for folder in [CURATED, QUARANTINE, REPORT.parent]:
    folder.mkdir(parents=True, exist_ok=True)


def valid_timestamp(value):
    if not value:
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.tzinfo is not None
    except (ValueError, TypeError):
        return False


def quarantine_record(source, number, record, reasons):
    path = QUARANTINE / f"{source}.quarantine.jsonl"
    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps({
            "source_file": source,
            "record_number": number,
            "reason_codes": reasons,
            "record": record
        }) + "\n")


def save_csv(source, records, fieldnames):
    with (CURATED / source).open(
        "w", encoding="utf-8", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)


def save_jsonl(source, records):
    with (CURATED / source).open("w", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(record) + "\n")


def load_csv_ids(filename, field):
    with (RAW / filename).open(
        encoding="utf-8", newline=""
    ) as file:
        return {
            row[field]
            for row in csv.DictReader(file)
            if row.get(field)
        }


def validate_csv(source, id_field, required_fields, check_record):
    valid = []
    seen = set()
    reasons_count = {}
    total = 0
    fieldnames = []

    with (RAW / source).open(
        encoding="utf-8", newline=""
    ) as file:
        reader = csv.DictReader(file)
        fieldnames = reader.fieldnames or []

        for number, row in enumerate(reader, start=1):
            total += 1
            reasons = []

            if None in row:
                reasons.append("MALFORMED_CSV_ROW")

            for field in required_fields:
                if not row.get(field):
                    reasons.append(f"MISSING_{field.upper()}")

            record_id = row.get(id_field)

            if record_id:
                if record_id in seen:
                    reasons.append(f"DUPLICATE_{id_field.upper()}")
                else:
                    seen.add(record_id)

            check_record(row, reasons)

            if reasons:
                quarantine_record(source, number, row, reasons)
                for reason in reasons:
                    reasons_count[reason] = reasons_count.get(reason, 0) + 1
            else:
                valid.append(row)

    save_csv(source, valid, fieldnames)

    return {
        "source_file": source,
        "total_records": total,
        "valid_records": len(valid),
        "quarantined_records": total - len(valid),
        "reason_counts": reasons_count
    }


def validate_jsonl(source, check_record):
    valid = []
    seen = set()
    reasons_count = {}
    total = 0

    with (RAW / source).open(encoding="utf-8") as file:
        for number, line in enumerate(file, start=1):
            total += 1
            reasons = []

            try:
                row = json.loads(line)
                if not isinstance(row, dict):
                    raise ValueError("JSON record must be an object")
            except (json.JSONDecodeError, ValueError):
                quarantine_record(
                    source, number,
                    {"raw_line": line.rstrip()},
                    ["MALFORMED_JSON"]
                )
                reasons_count["MALFORMED_JSON"] = (
                    reasons_count.get("MALFORMED_JSON", 0) + 1
                )
                continue

            event_id = row.get("event_id")

            if not event_id:
                reasons.append("MISSING_EVENT_ID")
            elif event_id in seen:
                reasons.append("DUPLICATE_EVENT_ID")
            else:
                seen.add(event_id)

            check_record(row, reasons)

            if reasons:
                quarantine_record(source, number, row, reasons)
                for reason in reasons:
                    reasons_count[reason] = reasons_count.get(reason, 0) + 1
            else:
                valid.append(row)

    save_jsonl(source, valid)

    return {
        "source_file": source,
        "total_records": total,
        "valid_records": len(valid),
        "quarantined_records": total - len(valid),
        "reason_counts": reasons_count
    }


# Load reference IDs
trip_ids = load_csv_ids("trips.csv", "trip_id")
driver_ids = load_csv_ids("drivers.csv", "driver_id")
vehicle_ids = load_csv_ids("vehicles.csv", "vehicle_id")


# 1. Trips
def check_trip(row, reasons):
    if row.get("driver_id") not in driver_ids:
        reasons.append("INVALID_DRIVER_REFERENCE")

    if row.get("vehicle_id") not in vehicle_ids:
        reasons.append("INVALID_VEHICLE_REFERENCE")

    if row.get("trip_status") not in TRIP_STATUSES:
        reasons.append("INVALID_TRIP_STATUS")

    if not row.get("booking_channel"):
        reasons.append("MISSING_BOOKING_CHANNEL")

    try:
        if Decimal(row["expected_fare"]) < 0:
            reasons.append("NEGATIVE_EXPECTED_FARE")
    except (InvalidOperation, KeyError):
        reasons.append("INVALID_EXPECTED_FARE")

    for field in [
        "booking_time", "driver_arrival_time",
        "trip_start_time", "trip_end_time"
    ]:
        if row.get(field) and not valid_timestamp(row[field]):
            reasons.append("INVALID_TIMESTAMP")


# 2. Payments
def check_payment(row, reasons):
    if row.get("trip_id") not in trip_ids:
        reasons.append("INVALID_TRIP_REFERENCE")

    if row.get("payment_status") not in PAYMENT_STATUSES:
        reasons.append("INVALID_PAYMENT_STATUS")

    if row.get("payment_method") not in PAYMENT_METHODS:
        reasons.append("INVALID_PAYMENT_METHOD")

    try:
        if Decimal(row["amount"]) < 0:
            reasons.append("NEGATIVE_PAYMENT_AMOUNT")
    except (InvalidOperation, KeyError):
        reasons.append("INVALID_PAYMENT_AMOUNT")

    if not valid_timestamp(row.get("payment_time")):
        reasons.append("INVALID_PAYMENT_TIMESTAMP")

    if not row.get("transaction_reference"):
        reasons.append("MISSING_TRANSACTION_REFERENCE")


# 3. Vehicles
def check_vehicle(row, reasons):
    if row.get("vehicle_type") not in VEHICLE_TYPES:
        reasons.append("INVALID_VEHICLE_TYPE")

    try:
        if int(row["capacity"]) <= 0:
            reasons.append("INVALID_VEHICLE_CAPACITY")
    except (ValueError, KeyError):
        reasons.append("INVALID_VEHICLE_CAPACITY")

    if not row.get("service_zone"):
        reasons.append("MISSING_SERVICE_ZONE")

    if row.get("active_flag") not in {"True", "False"}:
        reasons.append("INVALID_ACTIVE_FLAG")


# 4. Drivers
def check_driver(row, reasons):
    if not row.get("driver_type"):
        reasons.append("MISSING_DRIVER_TYPE")

    if not row.get("home_zone"):
        reasons.append("MISSING_HOME_ZONE")

    if row.get("active_flag") not in {"True", "False"}:
        reasons.append("INVALID_ACTIVE_FLAG")


# 5. Service incidents
def check_incident(row, reasons):
    if row.get("trip_id") not in trip_ids:
        reasons.append("INVALID_TRIP_REFERENCE")

    if not valid_timestamp(row.get("incident_time")):
        reasons.append("INVALID_INCIDENT_TIMESTAMP")

    if not row.get("incident_type"):
        reasons.append("MISSING_INCIDENT_TYPE")

    if not row.get("severity"):
        reasons.append("MISSING_SEVERITY")

    if not row.get("resolution_status"):
        reasons.append("MISSING_RESOLUTION_STATUS")

    if row.get("resolution_time") and not valid_timestamp(row["resolution_time"]):
        reasons.append("INVALID_RESOLUTION_TIMESTAMP")


# 6. GPS events
def check_gps(row, reasons):
    if row.get("trip_id") not in trip_ids:
        reasons.append("INVALID_TRIP_REFERENCE")

    if row.get("vehicle_id") not in vehicle_ids:
        reasons.append("INVALID_VEHICLE_REFERENCE")

    if not valid_timestamp(row.get("event_time")):
        reasons.append("INVALID_EVENT_TIMESTAMP")

    if not row.get("device_id"):
        reasons.append("MISSING_DEVICE_ID")

    try:
        latitude = float(row["latitude"])
        longitude = float(row["longitude"])
        speed = float(row["speed_kmph"])
        heading = int(row["heading"])

        if not -90 <= latitude <= 90:
            reasons.append("INVALID_LATITUDE")
        if not -180 <= longitude <= 180:
            reasons.append("INVALID_LONGITUDE")
        if speed < 0:
            reasons.append("INVALID_SPEED")
        if not 0 <= heading <= 359:
            reasons.append("INVALID_HEADING")
    except (ValueError, TypeError, KeyError):
        reasons.append("INVALID_GPS_NUMERIC_FIELD")


# 7. Stream events
def check_stream_event(row, reasons):
    if row.get("event_type") != "TRIP_STATUS":
        reasons.append("INVALID_EVENT_TYPE")

    if row.get("schema_version") != "1.0":
        reasons.append("INVALID_SCHEMA_VERSION")

    if not valid_timestamp(row.get("event_time")):
        reasons.append("INVALID_EVENT_TIMESTAMP")

    if not valid_timestamp(row.get("publish_time")):
        reasons.append("INVALID_PUBLISH_TIMESTAMP")

    payload = row.get("payload")

    if not isinstance(payload, dict):
        reasons.append("INVALID_PAYLOAD")
        return

    if payload.get("trip_id") not in trip_ids:
        reasons.append("INVALID_TRIP_REFERENCE")

    if payload.get("driver_id") not in driver_ids:
        reasons.append("INVALID_DRIVER_REFERENCE")

    if payload.get("vehicle_id") not in vehicle_ids:
        reasons.append("INVALID_VEHICLE_REFERENCE")

    if payload.get("trip_status") not in TRIP_STATUSES:
        reasons.append("INVALID_TRIP_STATUS")

    sequence = payload.get("source_sequence")
    if (
        not isinstance(sequence, int)
        or isinstance(sequence, bool)
        or sequence <= 0
    ):
        reasons.append("INVALID_SOURCE_SEQUENCE")


# MAIN EXECUTION
if __name__ == "__main__":

    # Clear previous quarantine files before rerunning.
    for old_file in QUARANTINE.glob("*.quarantine.jsonl"):
        old_file.unlink()

    results = []

    results.append(validate_csv(
        "trips.csv", "trip_id",
        ["trip_id", "booking_id", "rider_id", "driver_id",
         "vehicle_id", "booking_time", "trip_status"],
        check_trip
    ))

    results.append(validate_jsonl("gps_events.json", check_gps))

    results.append(validate_csv(
        "payments.csv", "payment_id",
        ["payment_id", "trip_id", "payment_time", "amount",
         "payment_status", "payment_method"],
        check_payment
    ))

    results.append(validate_csv(
        "vehicles.csv", "vehicle_id",
        ["vehicle_id", "vehicle_type", "capacity",
         "service_zone", "active_flag"],
        check_vehicle
    ))

    results.append(validate_csv(
        "drivers.csv", "driver_id",
        ["driver_id", "driver_type", "home_zone", "active_flag"],
        check_driver
    ))

    results.append(validate_csv(
        "service_incidents.csv", "incident_id",
        ["incident_id", "trip_id", "incident_time",
         "incident_type", "severity", "resolution_status"],
        check_incident
    ))

    results.append(validate_jsonl(
        "stream_events.json", check_stream_event
    ))

    with REPORT.open("w", encoding="utf-8") as file:
        json.dump(results, file, indent=2)

    print("\nCITYPULSE COMPLETE INGESTION VALIDATION")
    print("=" * 45)

    total_records = 0
    total_valid = 0
    total_quarantined = 0

    for result in results:
        print(f"\nDataset: {result['source_file']}")
        print("Total:", result["total_records"])
        print("Valid:", result["valid_records"])
        print("Quarantined:", result["quarantined_records"])
        print("Reasons:", result["reason_counts"])

        total_records += result["total_records"]
        total_valid += result["valid_records"]
        total_quarantined += result["quarantined_records"]

    print("\nOVERALL SUMMARY")
    print("=" * 45)
    print("Total records:", total_records)
    print("Valid records:", total_valid)
    print("Quarantined records:", total_quarantined)
    print("Validation report:", REPORT)
