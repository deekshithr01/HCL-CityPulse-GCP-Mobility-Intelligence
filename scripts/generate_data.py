
import csv
import json
import random
import hashlib
from pathlib import Path
from datetime import datetime, timedelta, timezone

SEED = 42
TRIP_COUNT = 25000
GPS_COUNT = 50000

random.seed(SEED)

ROOT = Path(__file__).resolve().parents[1]
BATCH_ID = "citypulse_day09_001"
BASE_TIME = datetime(2026, 12, 1, tzinfo=timezone.utc)
INGESTION_DATE = "2026-12-30"

RAW_DIR = ROOT / "data" / "raw" / f"batch_id={BATCH_ID}"
RAW_DIR.mkdir(parents=True, exist_ok=True)

ZONES = ["NORTH", "SOUTH", "EAST", "WEST", "CENTRAL"]
CHANNELS = ["WEB", "MOBILE", "CALL_CENTER"]
STATUSES = ["COMPLETED", "CANCELLED"]

def timestamp(offset):
    return (BASE_TIME + timedelta(seconds=offset)).isoformat().replace("+00:00", "Z")

def write_csv(name, rows):
    path = RAW_DIR / name
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    return path

def write_ndjson(name, rows):
    path = RAW_DIR / name
    with path.open("w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row) + "\n")
    return path

trips = []
payments = []
vehicles = []
drivers = []
incidents = []
gps_events = []
stream_events = []

# 1. Vehicles
for i in range(1, 501):
    vehicles.append({
        "vehicle_id": f"VEH{i:05d}",
        "vehicle_type": random.choice(["SEDAN", "SUV", "BIKE"]),
        "capacity": random.choice([2, 4, 6]),
        "service_zone": random.choice(ZONES),
        "active_flag": True
    })

# 2. Drivers
for i in range(1, 1001):
    drivers.append({
        "driver_id": f"DRV{i:05d}",
        "driver_type": random.choice(["FULL_TIME", "PART_TIME"]),
        "home_zone": random.choice(ZONES),
        "active_flag": True
    })

# 3. Trips and payment records
for i in range(1, TRIP_COUNT + 1):
    trip_id = f"TRP{i:07d}"
    booking_time = random.randint(0, 29 * 86400)
    cancelled = random.random() < 0.12
    duration = random.randint(600, 3600)

    start_time = booking_time + random.randint(300, 1200)
    end_time = start_time + duration

    trip = {
        "trip_id": trip_id,
        "booking_id": f"BOOK{i:07d}",
        "rider_id": f"RDR{random.randint(1, 40000):06d}",
        "driver_id": f"DRV{random.randint(1, 1000):05d}",
        "vehicle_id": f"VEH{random.randint(1, 500):05d}",
        "pickup_zone": random.choice(ZONES),
        "drop_zone": random.choice(ZONES),
        "booking_time": timestamp(booking_time),
        "trip_start_time": None if cancelled else timestamp(start_time),
        "trip_end_time": None if cancelled else timestamp(end_time),
        "trip_status": "CANCELLED" if cancelled else "COMPLETED",
        "expected_fare": round(random.uniform(100, 1500), 2),
        "booking_channel": random.choice(CHANNELS),
        "driver_arrival_time": timestamp(start_time - 120)
    }
    trips.append(trip)

    payment_status = random.choices(
        ["SUCCESS", "FAILED", "PARTIAL"],
        weights=[90, 7, 3]
    )[0]

    payments.append({
        "payment_id": f"PAY{i:07d}",
        "trip_id": trip_id,
        "payment_time": timestamp(end_time + 60),
        "amount": round(trip["expected_fare"] * (
            1 if payment_status == "SUCCESS" else
            0 if payment_status == "FAILED" else 0.5
        ), 2),
        "payment_status": payment_status,
        "payment_method": random.choice(["UPI", "CARD", "CASH"]),
        "transaction_reference": f"TXN{i:07d}"
    })

    # Trip lifecycle events
    states = ["BOOKED", "DRIVER_ASSIGNED"]
    if not cancelled:
        states += ["ARRIVED", "STARTED", "COMPLETED"]
    else:
        states += ["CANCELLED"]

    for sequence, state in enumerate(states, start=1):
        event_time = booking_time + sequence * 300
        stream_events.append({
            "event_id": f"EVT{i:07d}_{sequence}",
            "event_type": "TRIP_STATUS",
            "event_time": timestamp(event_time),
            "publish_time": timestamp(event_time + random.randint(0, 120)),
            "schema_version": "1.0",
            "payload": {
                "trip_id": trip_id,
                "trip_status": state,
                "source_sequence": sequence,
                "driver_id": trip["driver_id"],
                "vehicle_id": trip["vehicle_id"]
            }
        })

# 4. GPS events
for i in range(1, GPS_COUNT + 1):
    gps_events.append({
        "event_id": f"GPS{i:07d}",
        "trip_id": f"TRP{random.randint(1, TRIP_COUNT):07d}",
        "vehicle_id": f"VEH{random.randint(1, 500):05d}",
        "event_time": timestamp(random.randint(0, 29 * 86400)),
        "latitude": round(random.uniform(12.80, 13.15), 6),
        "longitude": round(random.uniform(77.40, 77.80), 6),
        "speed_kmph": round(random.uniform(0, 110), 2),
        "heading": random.randint(0, 359),
        "device_id": f"DEV{random.randint(1, 500):05d}"
    })

# 5. Service incidents
for i in range(1, 1001):
    incident_time = random.randint(0, 29 * 86400)
    incidents.append({
        "incident_id": f"INC{i:05d}",
        "trip_id": f"TRP{random.randint(1, TRIP_COUNT):07d}",
        "incident_time": timestamp(incident_time),
        "incident_type": random.choice(
            ["BREAKDOWN", "TRAFFIC", "SAFETY", "ROUTE_DELAY"]
        ),
        "severity": random.choice(["LOW", "MEDIUM", "HIGH"]),
        "resolution_status": random.choice(["OPEN", "RESOLVED"]),
        "resolution_time": timestamp(incident_time + 3600)
    })

# Controlled anomalies: duplicate GPS, invalid coordinates,
# late GPS, orphan payment and duplicate payment.
gps_events.append(gps_events[0].copy())
gps_events[-1]["event_id"] = gps_events[0]["event_id"]

gps_events.append({
    **gps_events[1],
    "event_id": "GPS_INVALID_001",
    "latitude": 150.0
})

gps_events.append({
    **gps_events[2],
    "event_id": "GPS_LATE_001",
    "event_time": timestamp(-86400)
})

payments.append({
    **payments[0],
    "payment_id": "PAY_DUPLICATE_001"
})

payments.append({
    "payment_id": "PAY_ORPHAN_001",
    "trip_id": "TRP9999999",
    "payment_time": timestamp(1000),
    "amount": 500,
    "payment_status": "SUCCESS",
    "payment_method": "UPI",
    "transaction_reference": "TXN_ORPHAN_001"
})

# Save all seven source datasets.
files = [
    write_csv("trips.csv", trips),
    write_ndjson("gps_events.json", gps_events),
    write_csv("payments.csv", payments),
    write_csv("vehicles.csv", vehicles),
    write_csv("drivers.csv", drivers),
    write_csv("service_incidents.csv", incidents),
    write_ndjson("stream_events.json", stream_events)
]

# Generate source-arrival manifest with SHA-256 checksums.
manifest = []
for path in files:
    content = path.read_bytes()
    manifest.append({
        "source_file": path.name,
        "batch_id": BATCH_ID,
        "ingestion_date": INGESTION_DATE,
        "ingestion_timestamp": datetime.now(timezone.utc).isoformat(),
        "record_count": sum(1 for _ in path.open(encoding="utf-8")) - 1
                        if path.suffix == ".csv"
                        else sum(1 for _ in path.open(encoding="utf-8")),
        "sha256": hashlib.sha256(content).hexdigest(),
        "processing_state": "LANDED"
    })

manifest_path = ROOT / "outputs" / "manifests" / f"{BATCH_ID}.json"
manifest_path.parent.mkdir(parents=True, exist_ok=True)
manifest_path.write_text(
    json.dumps(manifest, indent=2),
    encoding="utf-8"
)

print("\nCITYPULSE DATA GENERATION COMPLETED")
print("-----------------------------------")
print(f"Trips: {len(trips)}")
print(f"GPS events: {len(gps_events)}")
print(f"Payments: {len(payments)}")
print(f"Vehicles: {len(vehicles)}")
print(f"Drivers: {len(drivers)}")
print(f"Incidents: {len(incidents)}")
print(f"Stream events: {len(stream_events)}")
print(f"\nRaw directory: {RAW_DIR}")
print(f"Manifest: {manifest_path}")
