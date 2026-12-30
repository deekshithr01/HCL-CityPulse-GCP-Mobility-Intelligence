
"""CityPulse partial-load recovery with trusted revenue publication."""

from pathlib import Path

from warehouse_audit import (
    execute_audited_payment_processing,
)

from src.reconciliation.payment_reconciliation import (
    reconcile_connection,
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
    """Simulates INC-05 publication failure before commit."""


class TrustedRevenuePublicationBlocked(RuntimeError):
    """Raised when critical payment reconciliation issues exist."""


def initialize_recovery(con):
    """Create recovery checkpoint and mart tables."""
    con.execute(RECOVERY_DDL.read_text(encoding="utf-8"))


def get_checkpoint(con, batch_id):
    """Return the recovery checkpoint for a batch."""

    cursor = con.execute("""
        SELECT *
        FROM citypulse_refined.pipeline_checkpoints
        WHERE batch_id = ?
    """, [batch_id])

    columns = [item[0] for item in cursor.description]
    row = cursor.fetchone()

    return dict(zip(columns, row)) if row else None


def start_attempt(con, batch_id):
    """Create or increment a recovery attempt."""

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
            updated_at = now()
    """, [batch_id])


def update_checkpoint(
    con,
    batch_id,
    refined_status,
    mart_status,
    pipeline_status,
    error=None,
):
    """Update recovery checkpoint status."""

    con.execute("""
        UPDATE citypulse_refined.pipeline_checkpoints
        SET
            refined_status = ?,
            mart_status = ?,
            pipeline_status = ?,
            last_error = ?,
            updated_at = now()
        WHERE batch_id = ?
    """, [
        refined_status,
        mart_status,
        pipeline_status,
        error,
        batch_id,
    ])


def publish_mart(con, inject_failure=False):
    """
    Publish trusted revenue only if payment reconciliation passes.

    Reconciliation is performed before the publication transaction,
    ensuring that existing mart data is not modified when blocked.
    """

    report = reconcile_connection(con)
    gate = report["publication_gate"]

    if not gate["trusted_revenue_publication_allowed"]:
        issues = ", ".join(gate["critical_issues"])

        raise TrustedRevenuePublicationBlocked(
            "Trusted revenue publication BLOCKED. "
            f"Critical issues: {issues}"
        )

    con.execute("BEGIN TRANSACTION")

    try:
        con.execute(
            PUBLICATION_SQL.read_text(encoding="utf-8")
        )

        if inject_failure:
            raise InjectedPublicationFailure(
                "INC-05: failure before mart commit"
            )

        con.execute("COMMIT")

    except Exception:
        con.execute("ROLLBACK")
        raise


def warehouse_totals(con):
    """Compare refined payment totals with published mart totals."""

    refined = con.execute("""
        SELECT
            COUNT(*),
            COALESCE(SUM(amount), 0)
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
    """
    Execute payment refinement and guarded revenue publication.

    A critical payment reconciliation issue prevents mart publication.
    Recovery checkpoints record the failed publication attempt.
    """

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
            "SUCCESS" if refined_status == "SUCCESS" else "FAILED",
            "FAILED" if refined_status == "SUCCESS" else "PENDING",
            "FAILED",
            str(exc),
        )

        raise
