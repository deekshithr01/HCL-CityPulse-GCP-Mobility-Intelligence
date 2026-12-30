import json
from pathlib import Path

import duckdb


ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "config" / "project_config.json"
SQL_PATH = ROOT / "sql" / "ddl" / "01_create_schemas.sql"

EXPECTED_SCHEMAS = {
    "citypulse_raw",
    "citypulse_refined",
    "citypulse_mart",
}


def initialize_warehouse():
    config = json.loads(CONFIG_PATH.read_text())

    database_path = ROOT / config["warehouse"]["local_database"]
    database_path.parent.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("CITYPULSE - WAREHOUSE INITIALIZATION")
    print("=" * 60)

    print("Deployment mode : LOCAL SIMULATION")
    print("Warehouse engine: DuckDB")
    print(f"Database        : {database_path.name}")

    with duckdb.connect(str(database_path)) as connection:

        connection.execute(SQL_PATH.read_text())

        schemas = connection.execute("""
            SELECT schema_name
            FROM information_schema.schemata
            WHERE schema_name IN (
                'citypulse_raw',
                'citypulse_refined',
                'citypulse_mart'
            )
            ORDER BY schema_name
        """).fetchall()

        actual_schemas = {row[0] for row in schemas}

        for schema in sorted(EXPECTED_SCHEMAS):
            status = "PASS" if schema in actual_schemas else "FAIL"
            print(f"[{status}] {schema}")

        if actual_schemas != EXPECTED_SCHEMAS:
            raise RuntimeError("Warehouse schema verification failed")

    print("-" * 60)
    print(f"Schemas verified: {len(actual_schemas)}/3")
    print("WAREHOUSE INITIALIZATION: PASS")
    print("=" * 60)


if __name__ == "__main__":
    initialize_warehouse()
