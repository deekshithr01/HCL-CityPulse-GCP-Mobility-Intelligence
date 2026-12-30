from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from incremental_merge import merge_payments

ROOT = Path(__file__).resolve().parents[2]

SQL_DIR = ROOT / "sql/transformations"


def utc_now():
    return datetime.now(timezone.utc)


def count_rows(con, relation):

    allowed = {
        "citypulse_raw.payments",
        "valid_unique_payments",
        "duplicate_payments",
        "invalid_payments",
        "citypulse_refined.rejected_events",
    }

    if relation not in allowed:
        raise ValueError("Unsupported audit relation")

    return con.execute(
        f"SELECT COUNT(*) FROM {relation}"
    ).fetchone()[0]


def audit_rejected_payments(con):

    con.execute(
        (SQL_DIR /
         "01_validate_payments_duckdb.sql").read_text()
    )

    con.execute(
        (SQL_DIR /
         "05_audit_rejected_payments_duckdb.sql").read_text()
    )

    return count_rows(
        con,
        "citypulse_refined.rejected_events"
    )


def payment_quality_metrics(con):

    con.execute(
        (SQL_DIR /
         "01_validate_payments_duckdb.sql").read_text()
    )

    metrics = {
        "input_count": count_rows(
            con, "citypulse_raw.payments"
        ),
        "output_count": count_rows(
            con, "valid_unique_payments"
        ),
        "duplicate_count": count_rows(
            con, "duplicate_payments"
        ),
        "rejected_count": count_rows(
            con, "invalid_payments"
        ),
    }

    metrics["reconciled"] = (
        metrics["input_count"]
        == metrics["output_count"]
        + metrics["duplicate_count"]
        + metrics["rejected_count"]
    )

    metrics["valid_percentage"] = round(
        metrics["output_count"]
        / metrics["input_count"] * 100,
        2,
    ) if metrics["input_count"] else 0.0

    return metrics


def start_run(con, stage):

    run_id = str(uuid4())

    con.execute("""
        INSERT INTO citypulse_refined.processing_runs (
            run_id,
            pipeline_stage,
            started_at,
            status,
            updated_at
        )
        VALUES (?, ?, ?, 'RUNNING', ?)
    """, [
        run_id,
        stage,
        utc_now(),
        utc_now(),
    ])

    return run_id


def finish_run(
    con,
    run_id,
    status,
    metrics=None,
    error_message=None,
):

    metrics = metrics or {}

    con.execute("""
        UPDATE citypulse_refined.processing_runs
        SET
            completed_at = ?,
            status = ?,
            input_count = ?,
            output_count = ?,
            rejected_count = ?,
            duplicate_count = ?,
            error_message = ?,
            updated_at = ?
        WHERE run_id = ?
    """, [
        utc_now(),
        status,
        metrics.get("input_count"),
        metrics.get("output_count"),
        metrics.get("rejected_count"),
        metrics.get("duplicate_count"),
        error_message,
        utc_now(),
        run_id,
    ])


def execute_audited_payment_processing(con):

    run_id = start_run(
        con, "PAYMENT_REFINEMENT"
    )

    con.execute("BEGIN TRANSACTION")

    try:

        metrics = payment_quality_metrics(con)

        if not metrics["reconciled"]:
            raise RuntimeError(
                "Payment record reconciliation failed"
            )

        payment_count, payment_total = (
            merge_payments(con)
        )

        rejected_total = audit_rejected_payments(con)

        finish_run(
            con,
            run_id,
            "SUCCESS",
            metrics,
        )

        con.execute("COMMIT")

        return {
            "run_id": run_id,
            "status": "SUCCESS",
            **metrics,
            "persistent_payment_count": payment_count,
            "persistent_payment_total": payment_total,
            "persistent_rejection_count": rejected_total,
        }

    except Exception as exc:

        con.execute("ROLLBACK")

        finish_run(
            con,
            run_id,
            "FAILED",
            error_message=str(exc),
        )

        raise
