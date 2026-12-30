-- CityPulse BigQuery Cost Comparison
-- Replace PROJECT_ID with the actual GCP project ID.

-- Query A: Broad scan

SELECT
    COUNT(*) AS trip_count,
    SUM(expected_fare) AS expected_fare
FROM `PROJECT_ID.citypulse_refined.trips`;


-- Query B: Partition-filtered scan

SELECT
    COUNT(*) AS trip_count,
    SUM(expected_fare) AS expected_fare
FROM `PROJECT_ID.citypulse_refined.trips`
WHERE DATE(booking_time) = DATE '2026-12-30';


-- Query C: Partition and clustering-key filter

SELECT
    COUNT(*) AS trip_count,
    SUM(expected_fare) AS expected_fare
FROM `PROJECT_ID.citypulse_refined.trips`
WHERE DATE(booking_time) = DATE '2026-12-30'
  AND trip_id = 'TRIP000001';


-- Query D: Column projection

SELECT
    trip_id,
    trip_status
FROM `PROJECT_ID.citypulse_refined.trips`
WHERE DATE(booking_time) = DATE '2026-12-30';


-- Query E: GPS partition filtering

SELECT
    vehicle_id,
    COUNT(*) AS gps_event_count
FROM `PROJECT_ID.citypulse_refined.gps_events`
WHERE DATE(event_time) = DATE '2026-12-30'
GROUP BY vehicle_id;
