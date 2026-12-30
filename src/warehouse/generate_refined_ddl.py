from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DDL_DIR = ROOT / "sql" / "ddl"

TABLES = {
    "trips": {
        "trip_id": "str",
        "booking_id": "str",
        "rider_id": "str",
        "driver_id": "str",
        "vehicle_id": "str",
        "pickup_zone": "str",
        "drop_zone": "str",
        "booking_time": "ts",
        "trip_start_time": "ts",
        "trip_end_time": "ts",
        "trip_status": "str",
        "expected_fare": "money",
        "booking_channel": "str",
        "driver_arrival_time": "ts",
    },
    "gps_events": {
        "event_id": "str",
        "trip_id": "str",
        "vehicle_id": "str",
        "event_time": "ts",
        "latitude": "float",
        "longitude": "float",
        "speed_kmph": "float",
        "heading": "float",
        "device_id": "str",
        "publish_time": "ts",
        "processing_time": "ts",
    },
    "payments": {
        "payment_id": "str",
        "trip_id": "str",
        "payment_time": "ts",
        "amount": "money",
        "payment_status": "str",
        "payment_method": "str",
        "transaction_reference": "str",
    },
    "vehicles": {
        "vehicle_id": "str",
        "vehicle_type": "str",
        "capacity": "int",
        "service_zone": "str",
        "active_flag": "bool",
    },
    "drivers": {
        "driver_id": "str",
        "driver_type": "str",
        "home_zone": "str",
        "active_flag": "bool",
    },
    "service_incidents": {
        "incident_id": "str",
        "trip_id": "str",
        "incident_time": "ts",
        "incident_type": "str",
        "severity": "str",
        "resolution_status": "str",
        "resolution_time": "ts",
    },
    "trip_events": {
        "event_id": "str",
        "trip_id": "str",
        "trip_status": "str",
        "event_time": "ts",
        "publish_time": "ts",
        "processing_time": "ts",
        "source_sequence": "int",
        "driver_id": "str",
        "vehicle_id": "str",
    },
    "trip_lifecycle": {
        "trip_id": "str",
        "current_status": "str",
        "last_event_id": "str",
        "last_event_time": "ts",
        "last_source_sequence": "int",
        "booked_at": "ts",
        "assigned_at": "ts",
        "arrived_at": "ts",
        "started_at": "ts",
        "completed_at": "ts",
        "cancelled_at": "ts",
        "cancellation_stage": "str",
        "wait_minutes": "float",
        "duration_minutes": "float",
        "invalid_sequence": "bool",
        "driver_id": "str",
        "vehicle_id": "str",
    },
    "rejected_events": {
        "rejection_id": "str",
        "source_table": "str",
        "business_key": "str",
        "reason_code": "str",
        "reason_detail": "str",
        "raw_payload": "str",
        "rejected_at": "ts",
    },
    "processing_runs": {
        "run_id": "str",
        "pipeline_stage": "str",
        "started_at": "ts",
        "completed_at": "ts",
        "status": "str",
        "input_count": "int",
        "output_count": "int",
        "rejected_count": "int",
        "duplicate_count": "int",
        "error_message": "str",
    },
}

KEYS = {
    "trips": "trip_id",
    "gps_events": "event_id",
    "payments": "payment_id",
    "vehicles": "vehicle_id",
    "drivers": "driver_id",
    "service_incidents": "incident_id",
    "trip_events": "event_id",
    "trip_lifecycle": "trip_id",
    "rejected_events": "rejection_id",
    "processing_runs": "run_id",
}

PARTITIONS = {
    "trips": "booking_time",
    "gps_events": "event_time",
    "payments": "payment_time",
    "service_incidents": "incident_time",
    "trip_events": "event_time",
    "trip_lifecycle": "last_event_time",
    "rejected_events": "rejected_at",
    "processing_runs": "started_at",
}

CHECKS = {
    "trips": [
        "expected_fare >= 0",
        "trip_status IN ('BOOKED', 'DRIVER_ASSIGNED', "
        "'ARRIVED', 'STARTED', 'COMPLETED', 'CANCELLED')",
        "trip_end_time >= trip_start_time",
    ],
    "gps_events": [
        "latitude BETWEEN -90 AND 90",
        "longitude BETWEEN -180 AND 180",
        "speed_kmph >= 0",
        "heading >= 0 AND heading < 360",
    ],
    "payments": ["amount >= 0"],
    "vehicles": ["capacity > 0"],
    "service_incidents": [
        "resolution_time >= incident_time"
    ],
    "trip_events": [
        "source_sequence >= 0",
        "trip_status IN ('BOOKED', 'DRIVER_ASSIGNED', "
        "'ARRIVED', 'STARTED', 'COMPLETED', 'CANCELLED')",
    ],
    "trip_lifecycle": [
        "wait_minutes >= 0",
        "duration_minutes >= 0",
        "current_status IN ('BOOKED', 'DRIVER_ASSIGNED', "
        "'ARRIVED', 'STARTED', 'COMPLETED', 'CANCELLED')",
    ],
    "processing_runs": [
        "input_count >= 0",
        "output_count >= 0",
        "rejected_count >= 0",
        "duplicate_count >= 0",
    ],
}

TYPES = {
    "duckdb": {
        "str": "VARCHAR",
        "ts": "TIMESTAMPTZ",
        "money": "DECIMAL(18,2)",
        "float": "DOUBLE",
        "int": "BIGINT",
        "bool": "BOOLEAN",
    },
    "bigquery": {
        "str": "STRING",
        "ts": "TIMESTAMP",
        "money": "NUMERIC",
        "float": "FLOAT64",
        "int": "INT64",
        "bool": "BOOL",
    },
}


def generate_ddl(engine):
    cloud = engine == "bigquery"
    types = TYPES[engine]
    statements = [
        f"-- CityPulse refined warehouse: {engine}",
        "-- BigQuery keys are informational, not enforced.",
        "-- BigQuery business checks require SQL validation.",
    ]

    for table, fields in TABLES.items():
        key = KEYS[table]

        columns = [
            f"    {name} {types[dtype]}"
            + (" NOT NULL" if name == key else "")
            for name, dtype in fields.items()
        ]

        columns.extend([
            f"    batch_id {types['str']}",
            f"    record_hash {types['str']}",
            f"    updated_at {types['ts']}",
        ])

        if cloud:
            columns.append(
                f"    PRIMARY KEY ({key}) NOT ENFORCED"
            )
            name = f"`PROJECT_ID.citypulse_refined.{table}`"
        else:
            columns.append(f"    PRIMARY KEY ({key})")

            for check in CHECKS.get(table, []):
                columns.append(f"    CHECK ({check})")

            name = f"citypulse_refined.{table}"

        statement = (
            f"CREATE TABLE IF NOT EXISTS {name} (\n"
            + ",\n".join(columns)
            + "\n)"
        )

        if cloud:
            if table in PARTITIONS:
                statement += (
                    f"\nPARTITION BY DATE({PARTITIONS[table]})"
                )

            cluster = (
                f"trip_id, {key}"
                if "trip_id" in fields and key != "trip_id"
                else key
            )
            statement += f"\nCLUSTER BY {cluster}"

        statements.append(statement + ";\n")

    return "\n".join(statements)


def main():
    DDL_DIR.mkdir(parents=True, exist_ok=True)

    for engine in TYPES:
        path = DDL_DIR / (
            f"03_create_refined_tables_{engine}.sql"
        )
        path.write_text(generate_ddl(engine))
        print(f"[PASS] Generated {path.name}")

    print(f"Refined table definitions: {len(TABLES)}/10")
    print("REFINED DDL GENERATION: PASS")


if __name__ == "__main__":
    main()
