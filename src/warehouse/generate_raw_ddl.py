from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DDL_DIR = ROOT / "sql" / "ddl"

TABLES = {
    "trips": """
        trip_id booking_id rider_id driver_id vehicle_id
        pickup_zone drop_zone booking_time trip_start_time
        trip_end_time trip_status expected_fare
        booking_channel driver_arrival_time
    """.split(),

    "gps_events": """
        event_id trip_id vehicle_id event_time latitude
        longitude speed_kmph heading device_id
    """.split(),

    "payments": """
        payment_id trip_id payment_time amount
        payment_status payment_method transaction_reference
    """.split(),

    "vehicles": """
        vehicle_id vehicle_type capacity service_zone active_flag
    """.split(),

    "drivers": """
        driver_id driver_type home_zone active_flag
    """.split(),

    "service_incidents": """
        incident_id trip_id incident_time incident_type
        severity resolution_status resolution_time
    """.split(),

    "stream_events": """
        event_id event_type event_time publish_time
        schema_version payload
    """.split(),
}

CLUSTERS = {
    "trips": ["trip_id", "pickup_zone"],
    "gps_events": ["trip_id", "vehicle_id"],
    "payments": ["trip_id", "payment_id"],
    "vehicles": ["vehicle_id", "service_zone"],
    "drivers": ["driver_id", "home_zone"],
    "service_incidents": ["trip_id", "severity"],
    "stream_events": ["event_type", "event_id"],
}


def generate_ddl(engine):
    cloud = engine == "bigquery"

    string_type = "STRING" if cloud else "VARCHAR"
    integer_type = "INT64" if cloud else "BIGINT"
    timestamp_type = "TIMESTAMP" if cloud else "TIMESTAMPTZ"

    statements = [
        "-- CityPulse raw warehouse tables",
        f"-- Engine: {engine}",
        "-- Source values preserved as strings",
        "-- No business-key uniqueness constraints",
    ]

    for table, fields in TABLES.items():

        columns = [
            f"    {field} {string_type}"
            for field in fields
        ]

        metadata = {
            "batch_id": string_type,
            "source_file": string_type,
            "source_row_number": integer_type,
            "ingestion_timestamp": timestamp_type,
            "ingestion_date": "DATE",
            "record_hash": string_type,
            "schema_version": string_type,
            "raw_payload": string_type,
        }

        for name, dtype in metadata.items():
            if name not in fields:
                columns.append(f"    {name} {dtype}")

        if cloud:
            table_name = (
                f"`PROJECT_ID.citypulse_raw.{table}`"
            )
        else:
            table_name = f"citypulse_raw.{table}"

        statement = (
            f"CREATE TABLE IF NOT EXISTS {table_name} (\n"
            + ",\n".join(columns)
            + "\n)"
        )

        if cloud:
            statement += (
                "\nPARTITION BY ingestion_date"
                "\nCLUSTER BY "
                + ", ".join(CLUSTERS[table])
            )

        statements.append(statement + ";\n")

    return "\n".join(statements)


def main():
    DDL_DIR.mkdir(parents=True, exist_ok=True)

    files = {
        "02_create_raw_tables_duckdb.sql": "duckdb",
        "02_create_raw_tables_bigquery.sql": "bigquery",
    }

    for filename, engine in files.items():
        path = DDL_DIR / filename
        path.write_text(generate_ddl(engine))
        print(f"[PASS] Generated {filename}")

    print(f"Raw table definitions: {len(TABLES)}/7")
    print("RAW DDL GENERATION: PASS")


if __name__ == "__main__":
    main()
