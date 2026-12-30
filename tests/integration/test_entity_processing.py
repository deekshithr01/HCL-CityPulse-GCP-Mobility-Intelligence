import csv
import sys
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[2]

sys.path.insert(0, str(ROOT / "src/warehouse"))
sys.path.insert(0, str(ROOT / "tests/unit"))

from raw_loader import load_raw
from entity_transformations import (
    ENTITIES,
    execute_entity_processing,
    process_entity,
)
from test_entity_transformations import (
    vehicle,
    driver,
    trip,
    gps,
    incident,
)


FACTORIES = {
    "vehicles": vehicle,
    "drivers": driver,
    "trips": trip,
    "gps_events": gps,
    "service_incidents": incident,
}

INVALID_FIELDS = {
    "vehicles": ("capacity", "0"),
    "drivers": ("active_flag", "UNKNOWN"),
    "trips": ("expected_fare", "-100"),
    "gps_events": ("latitude", "95"),
    "service_incidents": (
        "resolution_time",
        "2026-12-30T07:00:00Z",
    ),
}


@pytest.fixture
def warehouse(tmp_path):

    con = duckdb.connect(
        str(tmp_path / "warehouse.duckdb")
    )

    for filename in [
        "01_create_schemas.sql",
        "02_create_raw_tables_duckdb.sql",
        "03_create_refined_tables_duckdb.sql",
    ]:

        con.execute(
            (ROOT / "sql/ddl" / filename).read_text()
        )

    paths = {}

    for table, factory in FACTORIES.items():

        valid = factory()

        duplicate = valid.copy()

        invalid = valid.copy()

        field, value = INVALID_FIELDS[table]

        invalid[field] = value

        path = tmp_path / f"{table}.csv"

        with path.open("w", newline="") as file:

            writer = csv.DictWriter(
                file,
                fieldnames=list(valid),
            )

            writer.writeheader()

            writer.writerows([
                valid,
                duplicate,
                invalid,
            ])

        load_raw(con, table, path, "BATCH001")

        paths[table] = path

    yield con, paths

    con.close()


def count(con, schema, table):

    return con.execute(
        f"SELECT COUNT(*) FROM {schema}.{table}"
    ).fetchone()[0]


@pytest.mark.parametrize("table", ENTITIES)
def test_entity_processing(warehouse, table):

    con, _ = warehouse

    result = process_entity(con, table)

    assert result["input_count"] == 3
    assert result["output_count"] == 1
    assert result["duplicate_count"] == 1
    assert result["rejected_count"] == 1
    assert result["persistent_count"] == 1
    assert result["reconciled"] is True


def test_full_entity_processing(warehouse):

    con, _ = warehouse

    results = execute_entity_processing(con)

    assert len(results) == 5

    assert sum(
        r["input_count"] for r in results
    ) == 15

    assert sum(
        r["output_count"] for r in results
    ) == 5

    assert sum(
        r["duplicate_count"] for r in results
    ) == 5

    assert sum(
        r["rejected_count"] for r in results
    ) == 5


def test_persistent_refined_records(warehouse):

    con, _ = warehouse

    execute_entity_processing(con)

    for table in ENTITIES:

        assert count(
            con, "citypulse_refined", table
        ) == 1


def test_persistent_rejections(warehouse):

    con, _ = warehouse

    execute_entity_processing(con)

    assert count(
        con,
        "citypulse_refined",
        "rejected_events",
    ) == 5


def test_rejection_reason_codes(warehouse):

    con, _ = warehouse

    execute_entity_processing(con)

    reasons = {
        row[0]
        for row in con.execute(
            """
            SELECT reason_code
            FROM citypulse_refined.rejected_events
            """
        ).fetchall()
    }

    assert reasons == {
        "INVALID_CAPACITY",
        "INVALID_ACTIVE_FLAG",
        "NEGATIVE_EXPECTED_FARE",
        "INVALID_LATITUDE",
        "INVALID_INCIDENT_CHRONOLOGY",
    }


def test_raw_records_preserved(warehouse):

    con, _ = warehouse

    execute_entity_processing(con)

    for table in ENTITIES:

        assert count(
            con, "citypulse_raw", table
        ) == 3


def test_three_replays(warehouse):

    con, paths = warehouse

    execute_entity_processing(con)

    for attempt in range(2, 5):

        for table, path in paths.items():

            load_raw(
                con,
                table,
                path,
                f"BATCH00{attempt}",
            )

        execute_entity_processing(con)

    for table in ENTITIES:

        assert count(
            con, "citypulse_raw", table
        ) == 12

        assert count(
            con, "citypulse_refined", table
        ) == 1

    assert count(
        con,
        "citypulse_refined",
        "rejected_events",
    ) == 5


def test_typed_vehicle_capacity(warehouse):

    con, _ = warehouse

    execute_entity_processing(con)

    result = con.execute(
        """
        SELECT capacity, active_flag
        FROM citypulse_refined.vehicles
        """
    ).fetchone()

    assert result == (4, True)


def test_typed_gps_coordinates(warehouse):

    con, _ = warehouse

    execute_entity_processing(con)

    result = con.execute(
        """
        SELECT latitude, longitude
        FROM citypulse_refined.gps_events
        """
    ).fetchone()

    assert result[0] == pytest.approx(12.9716)
    assert result[1] == pytest.approx(77.5946)


def test_metadata_preserved(warehouse):

    con, _ = warehouse

    execute_entity_processing(con)

    result = con.execute(
        """
        SELECT batch_id, record_hash, updated_at
        FROM citypulse_refined.trips
        """
    ).fetchone()

    assert result[0] == "BATCH001"
    assert len(result[1]) == 64
    assert result[2] is not None


def test_transaction_rollback(warehouse):

    con, _ = warehouse

    con.execute(
        "DROP TABLE citypulse_raw.service_incidents"
    )

    with pytest.raises(duckdb.Error):

        execute_entity_processing(con)

    for table in ENTITIES:

        assert count(
            con, "citypulse_refined", table
        ) == 0

    assert count(
        con,
        "citypulse_refined",
        "rejected_events",
    ) == 0


def test_repeated_execution(warehouse):

    con, _ = warehouse

    execute_entity_processing(con)
    execute_entity_processing(con)

    for table in ENTITIES:

        assert count(
            con, "citypulse_refined", table
        ) == 1


def test_empty_entity_processing(warehouse):

    con, _ = warehouse

    con.execute(
        "DELETE FROM citypulse_raw.vehicles"
    )

    result = process_entity(con, "vehicles")

    assert result["input_count"] == 0
    assert result["output_count"] == 0
    assert result["reconciled"] is True
