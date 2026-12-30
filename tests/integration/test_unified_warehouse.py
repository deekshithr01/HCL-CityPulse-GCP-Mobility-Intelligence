import csv
import json
import sys
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[2]

sys.path.insert(0, str(ROOT / "src/warehouse"))

from generate_raw_ddl import TABLES
from run_warehouse import (
    SOURCE_FILES,
    validate_sources,
    run_pipeline,
)


@pytest.fixture
def source_dir(tmp_path):
    folder = tmp_path / "source"
    folder.mkdir()

    for table, filename in SOURCE_FILES.items():
        path = folder / filename

        if path.suffix == ".csv":
            with path.open("w", newline="") as file:
                writer = csv.DictWriter(
                    file,
                    fieldnames=TABLES[table],
                )
                writer.writeheader()
        else:
            path.write_text("")

    return folder


def test_source_contract_complete(source_dir):
    validate_sources(source_dir)


@pytest.mark.parametrize(
    "filename",
    list(SOURCE_FILES.values()),
)
def test_missing_source_rejected(source_dir, filename):
    (source_dir / filename).unlink()

    with pytest.raises(FileNotFoundError):
        validate_sources(source_dir)


def test_empty_batch_processing(source_dir):
    con = duckdb.connect(":memory:")

    try:
        report = run_pipeline(
            con, source_dir, "TEST_EMPTY"
        )

        assert report["status"] == (
            "BATCH_PROCESSING_COMPLETED"
        )

        assert sum(
            report["raw_records_loaded"].values()
        ) == 0

    finally:
        con.close()


def test_streaming_pending_explicit(source_dir):
    con = duckdb.connect(":memory:")

    try:
        report = run_pipeline(
            con, source_dir, "TEST_STREAM"
        )

        assert report["lifecycle_status"] == (
            "AWAITING_STREAMING_INTEGRATION"
        )

        assert report["refined_trip_event_count"] == 0

    finally:
        con.close()


def test_trusted_revenue_not_published(source_dir):
    con = duckdb.connect(":memory:")

    try:
        report = run_pipeline(
            con, source_dir, "TEST_REVENUE"
        )

        assert report["trusted_revenue_publication"] == (
            "NOT_ATTEMPTED"
        )

        assert report["full_pipeline_acceptance"] == (
            "PENDING"
        )

    finally:
        con.close()


def test_empty_batch_replay(source_dir):
    con = duckdb.connect(":memory:")

    try:
        first = run_pipeline(
            con, source_dir, "TEST_REPLAY"
        )

        second = run_pipeline(
            con, source_dir, "TEST_REPLAY"
        )

        first_counts = first["warehouse_counts"][
            "citypulse_refined"
        ]

        second_counts = second["warehouse_counts"][
            "citypulse_refined"
        ]

        for table in first_counts:
            if table != "processing_runs":
                assert (
                    first_counts[table] ==
                    second_counts[table]
                )

        assert second_counts["processing_runs"] == (
            first_counts["processing_runs"] + 1
        )

    finally:
        con.close()
