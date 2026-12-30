CREATE OR REPLACE TEMP VIEW ordered_trip_events AS

WITH ranked AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY event_id
            ORDER BY
                event_time DESC,
                source_sequence DESC,
                publish_time DESC NULLS LAST,
                processing_time DESC NULLS LAST,
                record_hash DESC NULLS LAST,
                trip_id DESC,
                trip_status DESC
        ) AS duplicate_rank

    FROM citypulse_refined.trip_events
)

SELECT
    *,
    ROW_NUMBER() OVER (
        PARTITION BY trip_id
        ORDER BY
            event_time,
            source_sequence,
            event_id
    ) AS event_order

FROM ranked
WHERE duplicate_rank = 1;
