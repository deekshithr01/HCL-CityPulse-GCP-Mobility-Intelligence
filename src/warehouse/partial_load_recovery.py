from pathlib import Path

from warehouse_audit import (
    execute_audited_payment_processing,
)

ROOT = Path(__file__).resolve().parents[2]

RECOVERY_DDL = (
    ROOT / "sql/ddl/"
    "04_create_recovery_tables_duckdb.sql"
)

PUBLICATION_SQL = (
    ROOT / "sql/transformations/"
    "06_publish_payment_summary_duckdb.sql"
)


class InjectedPublicationFailure(RuntimeError):
    pass


def initialize_recovery(con):
    con.execute(RECOVERY_DDL.read_text())


def get_checkpoint(con, batch_id):

    cursor = con.execute("""
        SELECT *
        FROM citypulse_refined.pipeline_checkpoints
        WHERE batch_id = ?
    """, [batch_id])

    columns = [
        item[0] for item in cursor.description
    ]

    row = cursor.fetchone()

    return dict(zip(columns, row)) if row else None


def start_attempt(con, batch_id):

    con.execute("""
        INSERT INTO citypulse_refined.pipeline_checkpoints (
            batch_id,
            refined_status,
            mart_status,
            pipeline_status,
            attempt_count,
            updated_at
        )
        VALUES (
            ?, 'PENDING', 'PENDING',
            'RUNNING', 1, CURRENT_TIMESTAMP
        )

        ON CONFLICT (batch_id)
        DO UPDATE SET
            attempt_count = attempt_count + 1,
            refined_status = 'PENDING',
            mart_status = 'PENDING',
            pipeline_status = 'RUNNING',
            last_error = NULL,
            updated_at = CURRENT_TIMESTAMP
    """, [batch_id])


def update_checkpoint(
    con,
    batch_id,
    refined_status,
    mart_status,
    pipeline_status,
    error=None,
):

    con.execute("""
        UPDATE citypulse_refined.pipeline_checkpoints
        SET
            refined_status = ?,
            mart_status = ?,
            pipeline_status = ?,
            last_error = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE batch_id = ?
    """, [
        refined_status,
        mart_status,
        pipeline_status,
        error,
        batch_id,
    ])


def publish_mart(con, inject_failure=False):

    con.execute("BEGIN TRANSACTION")

    try:

        con.execute(PUBLICATION_SQL.read_text())

        if inject_failure:
            raise InjectedPublicationFailure(
                "INC-05: failure before mart commit"
            )

        con.execute("COMMIT")

    except Exception:

        con.execute("ROLLBACK")
        raise


def warehouse_totals(con):

    refined = con.execute("""
        SELECT COUNT(*), COALESCE(SUM(amount), 0)
        FROM citypulse_refined.payments
    """).fetchone()

    mart = con.execute("""
        SELECT
            COALESCE(SUM(payment_count), 0),
            COALESCE(SUM(payment_amount), 0)
        FROM citypulse_mart.payment_processing_summary
    """).fetchone()

    return {
        "refined_count": refined[0],
        "refined_amount": refined[1],
        "mart_count": mart[0],
        "mart_amount": mart[1],
        "reconciled": refined == mart,
    }


def execute_recoverable_pipeline(
    con,
    batch_id,
    inject_failure=False,
):

    initialize_recovery(con)
    start_attempt(con, batch_id)

    refined_status = "PENDING"

    try:

        execute_audited_payment_processing(con)

        refined_status = "SUCCESS"

        update_checkpoint(
            con,
            batch_id,
            "SUCCESS",
            "PENDING",
            "RUNNING",
        )

        publish_mart(
            con,
            inject_failure=inject_failure,
        )

        totals = warehouse_totals(con)

        if not totals["reconciled"]:
            raise RuntimeError(
                "Refined and mart totals do not match"
            )

        update_checkpoint(
            con,
            batch_id,
            "SUCCESS",
            "SUCCESS",
            "SUCCESS",
        )

        return {
            **get_checkpoint(con, batch_id),
            **totals,
        }

    except Exception as exc:

        update_checkpoint(
            con,
            batch_id,
            "SUCCESS"
            if refined_status == "SUCCESS"
            else "FAILED",
            "FAILED"
            if refined_status == "SUCCESS"
            else "PENDING",
            "FAILED",
            str(exc),
        )

        raise
