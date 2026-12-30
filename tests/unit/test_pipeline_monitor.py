import json
import duckdb

from src.monitoring import pipeline_monitor


def create_test_database(path, insert_data=True):
    connection = duckdb.connect(str(path))

    connection.execute("""
        CREATE SCHEMA citypulse_refined;

        CREATE TABLE citypulse_refined.processing_runs (
            run_id VARCHAR,
            pipeline_stage VARCHAR,
            started_at TIMESTAMPTZ,
            completed_at TIMESTAMPTZ,
            status VARCHAR,
            input_count BIGINT,
            output_count BIGINT,
            rejected_count BIGINT,
            duplicate_count BIGINT,
            error_message VARCHAR
        )
    """)

    if insert_data:
        connection.execute("""
            INSERT INTO citypulse_refined.processing_runs VALUES (
                'TEST001', 'TEST_STAGE',
                TIMESTAMPTZ '2026-12-30 10:00:00+00',
                TIMESTAMPTZ '2026-12-30 10:00:05+00',
                'SUCCESS', 100, 98, 2, 1, NULL
            )
        """)

    connection.close()


def test_monitoring_generates_report(tmp_path, monkeypatch):
    db_path = tmp_path / "test.duckdb"
    output_path = tmp_path / "report.json"

    create_test_database(db_path)

    monkeypatch.setattr(pipeline_monitor, "DB_PATH", db_path)
    monkeypatch.setattr(pipeline_monitor, "OUTPUT_PATH", output_path)

    pipeline_monitor.run_monitoring()

    report = json.loads(output_path.read_text(encoding="utf-8"))

    assert report["total_runs"] == 1
    assert report["successful_runs"] == 1
    assert report["failed_runs"] == 0
    assert report["total_rejected_records"] == 2
    assert report["total_duplicate_records"] == 1


def test_monitoring_handles_empty_runs(tmp_path, monkeypatch):
    db_path = tmp_path / "empty.duckdb"
    output_path = tmp_path / "empty_report.json"

    create_test_database(db_path, insert_data=False)

    monkeypatch.setattr(pipeline_monitor, "DB_PATH", db_path)
    monkeypatch.setattr(pipeline_monitor, "OUTPUT_PATH", output_path)

    pipeline_monitor.run_monitoring()

    report = json.loads(output_path.read_text(encoding="utf-8"))

    assert report["total_runs"] == 0
    assert report["latest_execution"] is None


def test_monitoring_detects_failed_run(tmp_path, monkeypatch):
    db_path = tmp_path / "failed.duckdb"
    output_path = tmp_path / "failed_report.json"

    create_test_database(db_path)

    connection = duckdb.connect(str(db_path))
    connection.execute("""
        UPDATE citypulse_refined.processing_runs
        SET status = 'FAILED', error_message = 'Test failure'
    """)
    connection.close()

    monkeypatch.setattr(pipeline_monitor, "DB_PATH", db_path)
    monkeypatch.setattr(pipeline_monitor, "OUTPUT_PATH", output_path)

    pipeline_monitor.run_monitoring()

    report = json.loads(output_path.read_text(encoding="utf-8"))

    assert report["failed_runs"] == 1
    assert report["successful_runs"] == 0
    assert report["latest_execution"]["error_message"] == "Test failure"
