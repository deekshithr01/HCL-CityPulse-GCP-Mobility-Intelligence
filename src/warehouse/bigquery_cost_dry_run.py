import argparse
import json

from google.cloud import bigquery


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--project",
        required=True,
    )

    parser.add_argument(
        "--location",
        default="asia-south1",
    )

    args = parser.parse_args()

    client = bigquery.Client(
        project=args.project,
        location=args.location,
    )

    table = (
        f"`{args.project}."
        "citypulse_refined.trips`"
    )

    queries = {
        "broad_scan": f"""
            SELECT COUNT(*), SUM(expected_fare)
            FROM {table}
        """,

        "partition_filtered_scan": f"""
            SELECT COUNT(*), SUM(expected_fare)
            FROM {table}
            WHERE DATE(booking_time)
                = DATE '2026-12-30'
        """,
    }

    results = {}

    for name, query in queries.items():

        config = bigquery.QueryJobConfig(
            dry_run=True,
            use_query_cache=False,
        )

        job = client.query(
            query,
            job_config=config,
        )

        results[name] = job.total_bytes_processed

    broad = results["broad_scan"]
    filtered = results["partition_filtered_scan"]

    results["estimated_reduction_percentage"] = (
        round((broad - filtered) / broad * 100, 2)
        if broad else 0
    )

    results["measurement_type"] = (
        "BIGQUERY_DRY_RUN_ESTIMATE"
    )

    print(json.dumps(results, indent=4))


if __name__ == "__main__":
    main()
