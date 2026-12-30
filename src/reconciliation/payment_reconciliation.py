
"""CityPulse payment reconciliation and revenue publication gate."""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATABASE = ROOT / "data" / "citypulse.duckdb"
DEFAULT_REPORT = ROOT / "outputs" / "reports" / "payment_reconciliation.json"


def fetch_rows(con, query):
    """Execute a query and return rows as dictionaries."""
    cursor = con.execute(query)
    columns = [item[0] for item in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def run_reconciliation(database_path=DEFAULT_DATABASE):
    """Run read-only payment reconciliation checks."""

    database_path = Path(database_path)

    if not database_path.exists():
        raise FileNotFoundError(
            f"Database not found: {database_path}"
        )

    con = duckdb.connect(
        str(database_path),
        read_only=True
    )

    try:
        # 1. Payment status summary
        status_summary = fetch_rows(con, """
            SELECT
                payment_status,
                COUNT(*) AS payment_count,
                ROUND(COALESCE(SUM(amount), 0), 2) AS total_amount
            FROM citypulse_refined.payments
            GROUP BY payment_status
            ORDER BY payment_status
        """)

        # 2. Duplicate transaction references
        duplicate_references = fetch_rows(con, """
            SELECT
                transaction_reference,
                COUNT(*) AS record_count,
                COUNT(DISTINCT payment_id) AS distinct_payment_ids,
                COUNT(DISTINCT trip_id) AS distinct_trips
            FROM citypulse_refined.payments
            WHERE transaction_reference IS NOT NULL
              AND TRIM(transaction_reference) <> ''
            GROUP BY transaction_reference
            HAVING COUNT(*) > 1
            ORDER BY record_count DESC
        """)

        # 3. Orphan payments
        orphan_payments = fetch_rows(con, """
            SELECT
                p.payment_id,
                p.trip_id,
                p.amount,
                p.payment_status,
                p.transaction_reference
            FROM citypulse_refined.payments p
            LEFT JOIN citypulse_refined.trips t
                ON p.trip_id = t.trip_id
            WHERE t.trip_id IS NULL
            ORDER BY p.payment_id
        """)

        # 4. Successful payment versus expected fare
        fare_mismatches = fetch_rows(con, """
            WITH payment_totals AS (
                SELECT
                    trip_id,
                    SUM(amount) AS paid_amount
                FROM citypulse_refined.payments
                WHERE payment_status = 'SUCCESS'
                GROUP BY trip_id
            )
            SELECT
                t.trip_id,
                t.trip_status,
                t.expected_fare,
                p.paid_amount,
                ROUND(
                    p.paid_amount - t.expected_fare, 2
                ) AS difference
            FROM citypulse_refined.trips t
            JOIN payment_totals p
                ON t.trip_id = p.trip_id
            WHERE t.expected_fare IS NOT NULL
              AND p.paid_amount <> t.expected_fare
            ORDER BY ABS(p.paid_amount - t.expected_fare) DESC
        """)

        # 5. Record counts and monetary totals
        payment_totals = fetch_rows(con, """
            SELECT
                COUNT(*) AS total_payment_records,
                COUNT(DISTINCT payment_id) AS unique_payment_ids,
                ROUND(COALESCE(SUM(amount), 0), 2) AS total_payment_amount,
                ROUND(
                    COALESCE(
                        SUM(CASE
                            WHEN payment_status = 'SUCCESS'
                            THEN amount ELSE 0
                        END), 0
                    ), 2
                ) AS successful_payment_amount
            FROM citypulse_refined.payments
        """)[0]

        trip_count = con.execute("""
            SELECT COUNT(*)
            FROM citypulse_refined.trips
        """).fetchone()[0]

        # Critical anomalies
        critical_issues = []

        if duplicate_references:
            critical_issues.append(
                "DUPLICATE_TRANSACTION_REFERENCE"
            )

        if orphan_payments:
            critical_issues.append("ORPHAN_PAYMENT")

        if fare_mismatches:
            critical_issues.append("PAYMENT_FARE_MISMATCH")

        publication_status = (
            "BLOCKED" if critical_issues else "PASS"
        )

        return {
            "project": "CityPulse",
            "report_generated_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "database": str(database_path),
            "reconciliation": {
                "payment_totals": payment_totals,
                "trip_count": trip_count,
                "payment_status_summary": status_summary,
                "duplicate_transaction_references":
                    duplicate_references,
                "orphan_payments": orphan_payments,
                "fare_mismatches": fare_mismatches,
            },
            "publication_gate": {
                "status": publication_status,
                "trusted_revenue_publication_allowed":
                    publication_status == "PASS",
                "critical_issue_count": len(critical_issues),
                "critical_issues": critical_issues,
            },
        }

    finally:
        con.close()


def save_report(report, output_path=DEFAULT_REPORT):
    """Save the reconciliation result as JSON."""

    output_path = Path(output_path)
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with output_path.open(
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            report,
            file,
            indent=4,
            default=str
        )

    return output_path


def main():
    parser = argparse.ArgumentParser(
        description="CityPulse payment reconciliation"
    )

    parser.add_argument(
        "--database",
        default=str(DEFAULT_DATABASE)
    )

    parser.add_argument(
        "--output",
        default=str(DEFAULT_REPORT)
    )

    args = parser.parse_args()

    report = run_reconciliation(args.database)
    output_path = save_report(report, args.output)

    gate = report["publication_gate"]

    print("\nCITYPULSE PAYMENT RECONCILIATION")
    print("-" * 45)

    print(
        "Payment records:",
        report["reconciliation"]["payment_totals"][
            "total_payment_records"
        ]
    )

    print(
        "Duplicate transaction references:",
        len(
            report["reconciliation"][
                "duplicate_transaction_references"
            ]
        )
    )

    print(
        "Orphan payments:",
        len(report["reconciliation"]["orphan_payments"])
    )

    print(
        "Fare mismatches:",
        len(report["reconciliation"]["fare_mismatches"])
    )

    print("\nREVENUE PUBLICATION GATE:", gate["status"])

    for issue in gate["critical_issues"]:
        print("[CRITICAL]", issue)

    print("\nReport saved to:", output_path)


if __name__ == "__main__":
    main()
