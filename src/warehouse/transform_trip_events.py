
import duckdb
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATABASE = PROJECT_ROOT / "data" / "citypulse.duckdb"


def transform_trip_events():
    con = duckdb.connect(str(DATABASE))

    try:
        con.execute("SET TimeZone = 'UTC'")
        con.execute("BEGIN TRANSACTION")

        con.execute("""
            CREATE OR REPLACE TEMP VIEW trip_event_stage AS
            SELECT
                event_id,
                json_extract_string(raw_payload, '$.payload.trip_id') AS trip_id,
                json_extract_string(raw_payload, '$.payload.trip_status') AS trip_status,
                TRY_CAST(json_extract_string(raw_payload, '$.event_time') AS TIMESTAMPTZ) AS event_time,
                TRY_CAST(json_extract_string(raw_payload, '$.publish_time') AS TIMESTAMPTZ) AS publish_time,
                CURRENT_TIMESTAMP AS processing_time,
                TRY_CAST(json_extract_string(raw_payload, '$.payload.source_sequence') AS BIGINT) AS source_sequence,
                json_extract_string(raw_payload, '$.payload.driver_id') AS driver_id,
                json_extract_string(raw_payload, '$.payload.vehicle_id') AS vehicle_id,
                batch_id,
                record_hash,
                CURRENT_TIMESTAMP AS updated_at
            FROM citypulse_raw.stream_events
            WHERE event_type = 'TRIP_STATUS'
        """)

        invalid_count = con.execute("""
            SELECT COUNT(*)
            FROM trip_event_stage
            WHERE event_id IS NULL
               OR trip_id IS NULL
               OR trip_status NOT IN (
                   'BOOKED', 'DRIVER_ASSIGNED', 'ARRIVED',
                   'STARTED', 'COMPLETED', 'CANCELLED'
               )
               OR event_time IS NULL
               OR publish_time IS NULL
               OR source_sequence IS NULL
               OR record_hash IS NULL
        """).fetchone()[0]

        if invalid_count:
            raise ValueError(
                f"Found {invalid_count} invalid trip events."
            )

        duplicate_count = con.execute("""
            SELECT COUNT(*)
            FROM (
                SELECT event_id
                FROM trip_event_stage
                GROUP BY event_id
                HAVING COUNT(*) > 1
            )
        """).fetchone()[0]

        if duplicate_count:
            raise ValueError(
                f"Found {duplicate_count} duplicate event IDs."
            )

        before_count = con.execute("""
            SELECT COUNT(*)
            FROM citypulse_refined.trip_events
        """).fetchone()[0]

        con.execute("""
            INSERT INTO citypulse_refined.trip_events (
                event_id, trip_id, trip_status, event_time,
                publish_time, processing_time, source_sequence,
                driver_id, vehicle_id, batch_id, record_hash, updated_at
            )
            SELECT
                s.event_id, s.trip_id, s.trip_status, s.event_time,
                s.publish_time, s.processing_time, s.source_sequence,
                s.driver_id, s.vehicle_id, s.batch_id,
                s.record_hash, s.updated_at
            FROM trip_event_stage s
            WHERE NOT EXISTS (
                SELECT 1
                FROM citypulse_refined.trip_events t
                WHERE t.event_id = s.event_id
            )
        """)

        after_count = con.execute("""
            SELECT COUNT(*)
            FROM citypulse_refined.trip_events
        """).fetchone()[0]

        inserted = after_count - before_count

        con.execute("COMMIT")

        print("=" * 55)
        print("CITYPULSE - TRIP EVENT TRANSFORMATION")
        print("=" * 55)
        print(f"Invalid events: {invalid_count}")
        print(f"Duplicate event IDs: {duplicate_count}")
        print(f"New events inserted: {inserted:,}")
        print(f"Total refined events: {after_count:,}")
        print("Status: SUCCESS")

        return after_count

    except Exception:
        con.execute("ROLLBACK")
        raise

    finally:
        con.close()


if __name__ == "__main__":
    transform_trip_events()
