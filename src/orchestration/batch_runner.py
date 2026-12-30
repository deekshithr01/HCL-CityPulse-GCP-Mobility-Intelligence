
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

REPORT_DIR = PROJECT_ROOT / "outputs" / "reports"
LOG_DIR = PROJECT_ROOT / "logs"

REPORT_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)

BATCH_ID = "citypulse_day09_001"
VALIDATOR = PROJECT_ROOT / "src" / "ingestion" / "validator.py"

REPORT_FILE = REPORT_DIR / "batch_execution.json"
LOG_FILE = LOG_DIR / "batch_execution.log"

MAX_ATTEMPTS = 3
RETRY_DELAY_SECONDS = 2


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def write_log(message):
    timestamp = utc_now()

    with LOG_FILE.open("a", encoding="utf-8") as file:
        file.write(f"{timestamp} | {message}\n")


def run_validation():
    pipeline_start = time.time()
    started_at = utc_now()

    attempts = []
    final_result = None

    print("CITYPULSE BATCH ORCHESTRATION")
    print("=" * 45)
    print("Batch ID:", BATCH_ID)
    print("Maximum attempts:", MAX_ATTEMPTS)
    print("Started:", started_at)

    for attempt_number in range(1, MAX_ATTEMPTS + 1):

        print(f"\nATTEMPT {attempt_number}/{MAX_ATTEMPTS}")
        print("-" * 45)

        attempt_start = time.time()
        attempt_started_at = utc_now()

        write_log(
            f"Batch: {BATCH_ID} | "
            f"Attempt: {attempt_number} | STARTED"
        )

        try:
            result = subprocess.run(
                [sys.executable, str(VALIDATOR)],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
                timeout=600
            )

            attempt_duration = round(time.time() - attempt_start, 2)

            attempt_status = (
                "SUCCESS" if result.returncode == 0 else "FAILED"
            )

            attempt_data = {
                "attempt": attempt_number,
                "started_at": attempt_started_at,
                "completed_at": utc_now(),
                "status": attempt_status,
                "duration_seconds": attempt_duration,
                "exit_code": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr
            }

            attempts.append(attempt_data)

            print(result.stdout)

            if result.stderr:
                print("ERROR OUTPUT:")
                print(result.stderr)

            write_log(
                f"Batch: {BATCH_ID} | "
                f"Attempt: {attempt_number} | "
                f"Status: {attempt_status} | "
                f"Duration: {attempt_duration}s"
            )

            if result.returncode == 0:
                final_result = result
                break

            if attempt_number < MAX_ATTEMPTS:
                print(f"\nRetrying in {RETRY_DELAY_SECONDS} seconds...")
                time.sleep(RETRY_DELAY_SECONDS)

        except subprocess.TimeoutExpired as error:
            attempt_duration = round(time.time() - attempt_start, 2)

            attempts.append({
                "attempt": attempt_number,
                "started_at": attempt_started_at,
                "completed_at": utc_now(),
                "status": "TIMEOUT",
                "duration_seconds": attempt_duration,
                "exit_code": None,
                "stdout": error.stdout or "",
                "stderr": "Validation process exceeded 600 seconds."
            })

            write_log(
                f"Batch: {BATCH_ID} | "
                f"Attempt: {attempt_number} | TIMEOUT"
            )

            print("Validation timed out.")

            if attempt_number < MAX_ATTEMPTS:
                print(f"Retrying in {RETRY_DELAY_SECONDS} seconds...")
                time.sleep(RETRY_DELAY_SECONDS)

        except Exception as error:
            attempt_duration = round(time.time() - attempt_start, 2)

            attempts.append({
                "attempt": attempt_number,
                "started_at": attempt_started_at,
                "completed_at": utc_now(),
                "status": "ERROR",
                "duration_seconds": attempt_duration,
                "exit_code": None,
                "stdout": "",
                "stderr": str(error)
            })

            write_log(
                f"Batch: {BATCH_ID} | "
                f"Attempt: {attempt_number} | ERROR: {error}"
            )

            print("Execution error:", error)

            if attempt_number < MAX_ATTEMPTS:
                print(f"Retrying in {RETRY_DELAY_SECONDS} seconds...")
                time.sleep(RETRY_DELAY_SECONDS)

    duration = round(time.time() - pipeline_start, 2)
    completed_at = utc_now()

    final_status = (
        "SUCCESS"
        if final_result is not None
        else "FAILED"
    )

    report = {
        "batch_id": BATCH_ID,
        "pipeline": "CityPulse Data Ingestion",
        "status": final_status,
        "started_at": started_at,
        "completed_at": completed_at,
        "duration_seconds": duration,
        "max_attempts": MAX_ATTEMPTS,
        "attempts_completed": len(attempts),
        "retry_delay_seconds": RETRY_DELAY_SECONDS,
        "attempt_history": attempts,
        "validation_report": "outputs/reports/ingestion_validation.json"
    }

    with REPORT_FILE.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=2)

    write_log(
        f"Batch: {BATCH_ID} | "
        f"FINAL STATUS: {final_status} | "
        f"Attempts: {len(attempts)} | "
        f"Duration: {duration}s"
    )

    print("\nFINAL BATCH EXECUTION SUMMARY")
    print("=" * 45)
    print("Status:", final_status)
    print("Attempts completed:", len(attempts))
    print("Duration:", duration, "seconds")
    print("Execution report:", REPORT_FILE.relative_to(PROJECT_ROOT))
    print("Execution log:", LOG_FILE.relative_to(PROJECT_ROOT))

    return 0 if final_status == "SUCCESS" else 1


if __name__ == "__main__":
    sys.exit(run_validation())
