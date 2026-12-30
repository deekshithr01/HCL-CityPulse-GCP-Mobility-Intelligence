
from pathlib import Path
import json
import duckdb

from src.reconciliation.payment_reconciliation import run_reconciliation


DATABASE = Path("data/citypulse.duckdb")
SQL_FILE = Path("sql/analytics/citypulse_analytics.sql")
OUTPUT_DIR = Path("outputs/analytics")

REVENUE_QUERY_INDEX = 6


def split_sql_queries(sql_content):
    cleaned_lines = [
        line for line in sql_content.splitlines()
        if not line.strip().startswith("--")
    ]

    return [
        query.strip()
        for query in "\n".join(cleaned_lines).split(";")
        if query.strip()
    ]


def run_analytics(
    database_path=DATABASE,
    sql_file=SQL_FILE,
    output_dir=OUTPUT_DIR,
):
    database_path = Path(database_path)
    sql_file = Path(sql_file)
    output_dir = Path(output_dir)

    output_dir.mkdir(parents=True, exist_ok=True)

    # Remove previous revenue output before evaluating the gate.
    revenue_file = output_dir / "query_06.csv"
    revenue_file.unlink(missing_ok=True)

    if not database_path.exists():
        raise FileNotFoundError(database_path)

    if not sql_file.exists():
        raise FileNotFoundError(sql_file)

    queries = split_sql_queries(
        sql_file.read_text(encoding="utf-8")
    )

    if len(queries) != 10:
        raise ValueError("Expected exactly ten analytics queries")

    # Recompute reconciliation against the current database.
    gate_error = None

    try:
        reconciliation = run_reconciliation(str(database_path))
        gate = reconciliation["publication_gate"]

        allowed = (
            gate.get("trusted_revenue_publication_allowed") is True
            and type(gate.get("critical_issue_count")) is int
            and gate["critical_issue_count"] == 0
            and gate.get("critical_issues") == []
            and gate.get("status") == "PASS"
        )

    except Exception as error:
        allowed = False
        gate_error = str(error)

    results = []

    con = duckdb.connect(str(database_path), read_only=True)

    try:
        for index, query in enumerate(queries, start=1):
            output_file = output_dir / f"query_{index:02d}.csv"

            if index == REVENUE_QUERY_INDEX and not allowed:
                results.append({
                    "query": index,
                    "status": "BLOCKED",
                    "reason": "Trusted revenue gate denied publication"
                })

                print(f"Query {index:02d}: BLOCKED")
                continue

            try:
                output_file.unlink(missing_ok=True)

                result = con.execute(query).fetchdf()
                result.to_csv(output_file, index=False)

                results.append({
                    "query": index,
                    "status": "PASS",
                    "rows": len(result)
                })

                print(f"Query {index:02d}: PASS | {len(result)} rows")

            except Exception as error:
                output_file.unlink(missing_ok=True)

                results.append({
                    "query": index,
                    "status": "FAIL",
                    "error": str(error)
                })

                print(f"Query {index:02d}: FAIL | {error}")

    finally:
        con.close()

    successful = sum(r["status"] == "PASS" for r in results)
    failed = sum(r["status"] == "FAIL" for r in results)
    blocked = sum(r["status"] == "BLOCKED" for r in results)

    report = {
        "status": "FAILED" if failed or gate_error else "SUCCESS",
        "total_queries": len(queries),
        "successful_queries": successful,
        "failed_queries": failed,
        "blocked_queries": blocked,
        "trusted_revenue_publication_allowed": allowed,
        "trusted_revenue_published": (
            allowed and revenue_file.exists()
        ),
        "gate_error": gate_error,
        "query_results": results
    }

    (output_dir / "analytics_execution.json").write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    print("\nSuccessful queries:", successful)
    print("Failed queries:", failed)
    print("Blocked queries:", blocked)
    print("Analytics status:", report["status"])

    return report


if __name__ == "__main__":
    report = run_analytics()
    raise SystemExit(0 if report["status"] == "SUCCESS" else 1)
