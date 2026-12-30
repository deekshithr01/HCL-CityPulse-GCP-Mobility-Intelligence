import pyarrow as pa
import csv
import hashlib
import json

from datetime import datetime, timezone
from pathlib import Path

from generate_raw_ddl import TABLES


def read_records(path):
    path = Path(path)

    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8", newline="") as file:
            yield from csv.DictReader(file)

    elif path.suffix.lower() in {".json", ".ndjson", ".jsonl"}:
        with path.open(encoding="utf-8") as file:
            for line in file:
                if line.strip():
                    yield json.loads(line)

    else:
        raise ValueError(f"Unsupported file format: {path}")


def serialize_value(value):
    if value is None:
        return None

    if isinstance(value, (dict, list, bool)):
        return json.dumps(value, sort_keys=True)

    return str(value)


def load_raw(con, table, source_path, batch_id):
    if table not in TABLES:
        raise ValueError(f"Unknown raw table: {table}")

    source_path = Path(source_path)

    fields = TABLES[table]

    metadata = [
        "batch_id",
        "source_file",
        "source_row_number",
        "ingestion_timestamp",
        "ingestion_date",
        "record_hash",
        "schema_version",
        "raw_payload",
    ]

    columns = fields + [
        name for name in metadata if name not in fields
    ]

    placeholders = ", ".join(["?"] * len(columns))

    sql = (
        f"INSERT INTO citypulse_raw.{table} "
        f"({', '.join(columns)}) "
        f"VALUES ({placeholders})"
    )

    now = datetime.now(timezone.utc)
    rows = []

    for row_number, record in enumerate(
        read_records(source_path), start=1
    ):
        if not isinstance(record, dict):
            raise ValueError("Expected a JSON object")

        payload = json.dumps(
            record,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        )

        record_hash = hashlib.sha256(
            payload.encode("utf-8")
        ).hexdigest()

        values = {
            field: serialize_value(record.get(field))
            for field in fields
        }

        values.update({
            "batch_id": batch_id,
            "source_file": source_path.name,
            "source_row_number": row_number,
            "ingestion_timestamp": now,
            "ingestion_date": now.date(),
            "record_hash": record_hash,
            "schema_version": record.get(
                "schema_version", "1.0"
            ),
            "raw_payload": payload,
        })

        rows.append([
            values.get(column) for column in columns
        ])

    if rows:
        chunk_size = 10000

        quoted_columns = ", ".join(
            f'"{column}"' for column in columns
        )

        for offset in range(0, len(rows), chunk_size):
            chunk = rows[offset:offset + chunk_size]

            arrow_table = pa.table({
                column: [
                    row[index] for row in chunk
                ]
                for index, column in enumerate(columns)
            })

            # Consume any outstanding query result
            # before registering the Arrow batch.
            con.fetchall()

            con.register(
                "_citypulse_raw_bulk_stage",
                arrow_table
            )

            try:
                con.execute(
                    f"INSERT INTO citypulse_raw.{table} "
                    f"({quoted_columns}) "
                    f"SELECT {quoted_columns} "
                    f"FROM _citypulse_raw_bulk_stage"
                ).fetchall()
            finally:
                con.unregister(
                    "_citypulse_raw_bulk_stage"
                )

    return len(rows)
