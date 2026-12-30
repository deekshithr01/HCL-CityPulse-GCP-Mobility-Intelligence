
-- ============================================================
-- CITYPULSE: REAL-TIME MOBILITY ANALYTICS
-- Database: data/citypulse.duckdb
-- Schema: citypulse_refined
-- SQL Engine: DuckDB
-- ============================================================


-- 1. TRIP DEMAND BY ZONE AND FIVE-MINUTE INTERVAL

SELECT
    pickup_zone,
    time_bucket(INTERVAL '5 minutes', booking_time) AS time_window,
    COUNT(*) AS total_bookings,
    COUNT(*) FILTER (
        WHERE trip_status = 'COMPLETED'
    ) AS completed_trips,
    COUNT(*) FILTER (
        WHERE trip_status = 'CANCELLED'
    ) AS cancelled_trips
FROM citypulse_refined.trips
GROUP BY pickup_zone, time_window
ORDER BY time_window, pickup_zone;


-- 2. AVERAGE PICKUP WAIT AND TRIP DURATION BY ZONE

SELECT
    pickup_zone,
    COUNT(*) AS completed_trips,
    ROUND(
        AVG(
            date_diff(
                'second',
                booking_time,
                driver_arrival_time
            ) / 60.0
        ), 2
    ) AS avg_pickup_wait_minutes,
    ROUND(
        AVG(
            date_diff(
                'second',
                trip_start_time,
                trip_end_time
            ) / 60.0
        ), 2
    ) AS avg_trip_duration_minutes
FROM citypulse_refined.trips
WHERE trip_status = 'COMPLETED'
  AND driver_arrival_time >= booking_time
  AND trip_start_time IS NOT NULL
  AND trip_end_time >= trip_start_time
GROUP BY pickup_zone
ORDER BY avg_trip_duration_minutes DESC;


-- 3. VEHICLE UTILIZATION BY TYPE AND SERVICE ZONE
-- Utilization proxy: completed trips per active vehicle.

WITH vehicle_supply AS (
    SELECT
        vehicle_type,
        service_zone,
        COUNT(*) AS active_vehicles
    FROM citypulse_refined.vehicles
    WHERE active_flag = TRUE
    GROUP BY vehicle_type, service_zone
),
trip_demand AS (
    SELECT
        v.vehicle_type,
        v.service_zone,
        COUNT(*) AS completed_trips
    FROM citypulse_refined.trips t
    JOIN citypulse_refined.vehicles v
        ON t.vehicle_id = v.vehicle_id
    WHERE t.trip_status = 'COMPLETED'
    GROUP BY v.vehicle_type, v.service_zone
)
SELECT
    s.vehicle_type,
    s.service_zone,
    s.active_vehicles,
    COALESCE(d.completed_trips, 0) AS completed_trips,
    ROUND(
        COALESCE(d.completed_trips, 0) * 1.0
        / NULLIF(s.active_vehicles, 0), 2
    ) AS trips_per_active_vehicle
FROM vehicle_supply s
LEFT JOIN trip_demand d
    ON s.vehicle_type = d.vehicle_type
   AND s.service_zone = d.service_zone
ORDER BY trips_per_active_vehicle DESC;


-- 4. CANCELLATION RATE BY BOOKING CHANNEL AND ZONE

SELECT
    booking_channel,
    pickup_zone,
    COUNT(*) AS total_bookings,
    COUNT(*) FILTER (
        WHERE trip_status = 'CANCELLED'
    ) AS cancelled_bookings,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE trip_status = 'CANCELLED'
        ) / NULLIF(COUNT(*), 0), 2
    ) AS cancellation_rate_percent
FROM citypulse_refined.trips
GROUP BY booking_channel, pickup_zone
ORDER BY cancellation_rate_percent DESC;


-- 5. DRIVER ACTIVITY BY DAY AND DRIVER

SELECT
    t.driver_id,
    CAST(t.booking_time AS DATE) AS activity_date,
    COUNT(*) AS assigned_trips,
    COUNT(*) FILTER (
        WHERE t.trip_status = 'COMPLETED'
    ) AS completed_trips,
    COUNT(*) FILTER (
        WHERE t.trip_status = 'CANCELLED'
    ) AS cancelled_trips,
    d.driver_type,
    d.home_zone
FROM citypulse_refined.trips t
LEFT JOIN citypulse_refined.drivers d
    ON t.driver_id = d.driver_id
WHERE t.driver_id IS NOT NULL
GROUP BY
    t.driver_id,
    CAST(t.booking_time AS DATE),
    d.driver_type,
    d.home_zone
ORDER BY activity_date DESC, completed_trips DESC;


-- 6. PAYMENT RECONCILIATION AND NET REVENUE BY DAY AND ZONE

WITH payment_summary AS (
    SELECT
        trip_id,
        SUM(amount) FILTER (
            WHERE payment_status = 'SUCCESS'
        ) AS successful_payment_amount,
        COUNT(*) AS payment_records,
        COUNT(*) FILTER (
            WHERE payment_status = 'FAILED'
        ) AS failed_payments
    FROM citypulse_refined.payments
    GROUP BY trip_id
)
SELECT
    CAST(t.booking_time AS DATE) AS revenue_date,
    t.pickup_zone,
    COUNT(*) AS total_trips,
    SUM(t.expected_fare) AS expected_revenue,
    SUM(COALESCE(p.successful_payment_amount, 0))
        AS successful_payment_revenue,
    SUM(
        COALESCE(p.successful_payment_amount, 0)
        - t.expected_fare
    ) FILTER (
        WHERE t.trip_status = 'COMPLETED'
    ) AS completed_trip_revenue_difference,
    SUM(COALESCE(p.failed_payments, 0)) AS failed_payment_count
FROM citypulse_refined.trips t
LEFT JOIN payment_summary p
    ON t.trip_id = p.trip_id
GROUP BY revenue_date, t.pickup_zone
ORDER BY revenue_date DESC, t.pickup_zone;


-- 7. GPS FRESHNESS AND EVENT LATENCY DISTRIBUTION

SELECT
    vehicle_id,
    COUNT(*) AS gps_events,
    ROUND(
        AVG(
            date_diff(
                'second',
                event_time,
                publish_time
            )
        ), 2
    ) AS avg_publish_latency_seconds,
    ROUND(
        AVG(
            date_diff(
                'second',
                publish_time,
                processing_time
            )
        ), 2
    ) AS avg_processing_latency_seconds,
    COUNT(*) FILTER (
        WHERE processing_time > event_time + INTERVAL '10 minutes'
    ) AS late_events,
    MAX(event_time) AS latest_event_time
FROM citypulse_refined.gps_events
GROUP BY vehicle_id
ORDER BY late_events DESC, vehicle_id;


-- 8. INCIDENT SEVERITY AND RESOLUTION TIME BY ZONE

SELECT
    t.pickup_zone,
    i.severity,
    i.incident_type,
    COUNT(*) AS incident_count,
    COUNT(*) FILTER (
        WHERE i.resolution_status = 'RESOLVED'
    ) AS resolved_incidents,
    ROUND(
        AVG(
            date_diff(
                'second',
                i.incident_time,
                i.resolution_time
            ) / 60.0
        ) FILTER (
            WHERE i.resolution_time >= i.incident_time
        ), 2
    ) AS avg_resolution_minutes
FROM citypulse_refined.service_incidents i
LEFT JOIN citypulse_refined.trips t
    ON i.trip_id = t.trip_id
GROUP BY t.pickup_zone, i.severity, i.incident_type
ORDER BY incident_count DESC;


-- 9. DEMAND AND SUPPLY IMBALANCE BY ZONE

WITH demand AS (
    SELECT
        pickup_zone AS zone,
        COUNT(*) AS booking_demand
    FROM citypulse_refined.trips
    GROUP BY pickup_zone
),
supply AS (
    SELECT
        service_zone AS zone,
        COUNT(*) FILTER (
            WHERE active_flag = TRUE
        ) AS active_vehicle_supply
    FROM citypulse_refined.vehicles
    GROUP BY service_zone
)
SELECT
    d.zone,
    d.booking_demand,
    COALESCE(s.active_vehicle_supply, 0)
        AS active_vehicle_supply,
    d.booking_demand
        - COALESCE(s.active_vehicle_supply, 0)
        AS demand_supply_difference,
    ROUND(
        d.booking_demand * 1.0
        / NULLIF(s.active_vehicle_supply, 0), 2
    ) AS bookings_per_active_vehicle
FROM demand d
LEFT JOIN supply s
    ON d.zone = s.zone
ORDER BY demand_supply_difference DESC;


-- 10. OPERATIONAL DATA QUALITY AND PIPELINE SCORECARD

WITH run_summary AS (
    SELECT
        SUM(input_count) AS total_input_records,
        SUM(output_count) AS total_output_records,
        SUM(rejected_count) AS total_rejected_records,
        SUM(duplicate_count) AS total_duplicate_records,
        COUNT(*) AS pipeline_runs,
        COUNT(*) FILTER (
            WHERE status = 'SUCCESS'
        ) AS successful_runs,
        COUNT(*) FILTER (
            WHERE status <> 'SUCCESS'
        ) AS unsuccessful_runs,
        MAX(completed_at) AS last_pipeline_completion
    FROM citypulse_refined.processing_runs
),
rejection_summary AS (
    SELECT
        COUNT(*) AS rejection_log_records
    FROM citypulse_refined.rejected_events
)
SELECT
    r.total_input_records,
    r.total_output_records,
    r.total_rejected_records,
    r.total_duplicate_records,
    j.rejection_log_records,
    r.pipeline_runs,
    r.successful_runs,
    r.unsuccessful_runs,
    r.last_pipeline_completion,
    ROUND(
        100.0 * r.total_output_records
        / NULLIF(r.total_input_records, 0), 2
    ) AS output_acceptance_percent
FROM run_summary r
CROSS JOIN rejection_summary j;
