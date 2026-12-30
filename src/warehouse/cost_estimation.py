import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def estimate_scan(
    daily_records,
    total_days,
    selected_days,
    bytes_per_record,
):

    if daily_records <= 0:
        raise ValueError("Daily records must be positive")

    if total_days <= 0:
        raise ValueError("Total days must be positive")

    if not 1 <= selected_days <= total_days:
        raise ValueError("Invalid selected partition count")

    if bytes_per_record <= 0:
        raise ValueError("Record size must be positive")

    broad_bytes = (
        daily_records
        * total_days
        * bytes_per_record
    )

    filtered_bytes = (
        daily_records
        * selected_days
        * bytes_per_record
    )

    saved_bytes = broad_bytes - filtered_bytes

    reduction = round(
        saved_bytes / broad_bytes * 100,
        2,
    )

    return {
        "daily_records": daily_records,
        "total_partitions": total_days,
        "selected_partitions": selected_days,
        "assumed_bytes_per_record": bytes_per_record,
        "total_records": daily_records * total_days,
        "broad_scan_bytes": broad_bytes,
        "filtered_scan_bytes": filtered_bytes,
        "saved_bytes": saved_bytes,
        "scan_reduction_percentage": reduction,
        "measurement_type": "THEORETICAL_ESTIMATE",
    }


def main():

    result = estimate_scan(
        daily_records=25000,
        total_days=30,
        selected_days=1,
        bytes_per_record=512,
    )

    print("=" * 70)
    print("CITYPULSE - BIGQUERY COST OPTIMISATION")
    print("=" * 70)

    print("Mode: LOCAL THEORETICAL ESTIMATION")
    print("Not actual BigQuery billed bytes")

    for key, value in result.items():
        print(f"{key:<35}: {value}")

    print("-" * 70)

    print(
        "Broad scan (MB):",
        result["broad_scan_bytes"] / 1_000_000,
    )

    print(
        "Filtered scan (MB):",
        result["filtered_scan_bytes"] / 1_000_000,
    )

    assert result["scan_reduction_percentage"] == 96.67

    output = (
        ROOT / "outputs/reports/"
        "warehouse_cost_estimation.json"
    )

    output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    output.write_text(
        json.dumps(result, indent=4)
    )

    print("Report:", output.relative_to(ROOT))
    print("COST ESTIMATION VERIFICATION: PASS")
    print("=" * 70)


if __name__ == "__main__":
    main()
