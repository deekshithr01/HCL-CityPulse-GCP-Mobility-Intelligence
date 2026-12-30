
from pathlib import Path
import duckdb
import pandas as pd


DATABASE = Path("data/citypulse.duckdb")
SQL_FILE = Path("sql/analytics/citypulse_analytics.sql")
OUTPUT_DIR = Path("outputs/analytics")


def split_sql_queries(sql_content):
    """Remove comment-only lines and split SQL statements."""

    cleaned_lines = []

    for line in sql_content.splitlines():
        stripped = line.strip()

        if stripped.startswith("--"):
            continue

        cleaned_lines.append(line)

    cleaned_sql = "\n".join(cleaned_lines)

    return [
        query.strip()
        for query in cleaned_sql.split(";")
        if query.strip()
    ]


def run_analytics():
    if not DATABASE.exists():
        raise FileNotFoundError(f"Database not found: {DATABASE}")

    if not SQL_FILE.exists():
        raise FileNotFoundError(f"SQL file not found: {SQL_FILE}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    sql_content = SQL_FILE.read_text(encoding="utf-8")
    queries = split_sql_queries(sql_content)

    print(f"\nDetected SQL queries: {len(queries)}")

    if not queries:
        raise ValueError("No SQL queries found. Check the SQL file.")

    con = duckdb.connect(str(DATABASE), read_only=True)

    successful = 0
    failed = 0

    try:
        print("\nCITYPULSE ANALYTICS EXECUTION")
        print("=" * 60)

        for index, query in enumerate(queries, start=1):
            output_file = OUTPUT_DIR / f"query_{index:02d}.csv"

            try:
                result = con.execute(query).fetchdf()
                result.to_csv(output_file, index=False)

                print(
                    f"Query {index:02d}: PASSED | "
                    f"{len(result)} rows"
                )

                successful += 1

            except Exception as error:
                print(f"\nQuery {index:02d}: FAILED")
                print(f"Reason: {error}")
                failed += 1

    finally:
        con.close()

    print("\n" + "=" * 60)
    print(f"Successful queries: {successful}")
    print(f"Failed queries:     {failed}")
    print(f"Total queries:      {len(queries)}")

    if failed:
        print("\nANALYTICS VALIDATION: REVIEW REQUIRED")
    else:
        print("\nALL ANALYTICAL QUERIES EXECUTED SUCCESSFULLY.")


if __name__ == "__main__":
    run_analytics()
