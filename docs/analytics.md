
# CityPulse – Mobility Analytics Documentation

## 1. Overview

The CityPulse Analytics module provides operational and business intelligence using DuckDB and SQL.

It analyses trip demand, vehicle utilization, driver activity, payment performance, GPS freshness, service incidents and pipeline data quality.

**Database:** `data/citypulse.duckdb`  
**Schema:** `citypulse_refined`  
**SQL Engine:** DuckDB  
**Analytics queries:** 10  
**Execution result:** 10 passed, 0 failed

## 2. Analytical Queries

| No. | Query | Business Purpose |
|---|---|---|
| 1 | Trip demand by zone and 5-minute interval | Understand booking demand patterns |
| 2 | Pickup wait and trip duration | Measure customer waiting time and trip duration |
| 3 | Vehicle utilization | Measure completed trips per active vehicle |
| 4 | Cancellation analysis | Identify cancellation patterns by channel and zone |
| 5 | Driver activity | Analyse driver-level daily activity |
| 6 | Payment and revenue | Compare expected fares with successful payments |
| 7 | GPS freshness | Monitor event publishing and processing latency |
| 8 | Incident analysis | Analyse incident severity and resolution time |
| 9 | Demand vs supply | Identify potential vehicle supply shortages |
| 10 | Data quality scorecard | Monitor pipeline processing and record quality |

## 3. Execution Architecture

1. Refined data is stored in DuckDB.
2. SQL analytics queries read the refined tables.
3. The Python execution module runs each query.
4. Results are exported into individual CSV files.
5. Generated reports are stored in `outputs/analytics/`.

## 4. Output Files

| File | Description |
|---|---|
| query_01.csv | Trip demand |
| query_02.csv | Pickup wait and trip duration |
| query_03.csv | Vehicle utilization |
| query_04.csv | Cancellation analysis |
| query_05.csv | Driver activity |
| query_06.csv | Payment and revenue |
| query_07.csv | GPS freshness |
| query_08.csv | Incident analysis |
| query_09.csv | Demand and supply |
| query_10.csv | Data quality scorecard |

## 5. Validation Results

All 10 analytical queries executed successfully.

- Query 01: 18,749 rows
- Query 02: 5 rows
- Query 03: 15 rows
- Query 04: 15 rows
- Query 05: 16,787 rows
- Query 06: 150 rows
- Query 07: 500 rows
- Query 08: 60 rows
- Query 09: 5 rows
- Query 10: 1 row

**Total queries:** 10  
**Successful queries:** 10  
**Failed queries:** 0

## 6. Data Limitations

The current local database contains zero records in `trip_events` and `trip_lifecycle`.

Therefore:

- Pickup wait and trip duration use available timestamps in the trips table.
- Cancellation analysis uses booking channel and pickup zone.
- Cancellation lifecycle-stage analysis is pending updated lifecycle data.
- Vehicle utilization is measured using completed trips per active vehicle, not actual vehicle operating hours.

These limitations are documented to avoid presenting unavailable lifecycle metrics as verified results.

## 7. Conclusion

The CityPulse analytics module successfully executes 10 analytical SQL queries against the refined warehouse.

The generated CSV outputs provide structured information for mobility operations, revenue analysis, fleet utilization, service monitoring and data quality assessment.
