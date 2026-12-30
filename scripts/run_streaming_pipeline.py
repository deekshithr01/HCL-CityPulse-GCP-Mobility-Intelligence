
import argparse
import json
import time
from pathlib import Path
from datetime import datetime, timezone

from src.streaming.dataset_adapter import load_streaming_events
from src.streaming.pubsub_simulator import PubSubSimulator
from src.streaming.consumer import StreamingConsumer


def arrival_key(event):

    try:
        return datetime.fromisoformat(
            event["publish_time"].replace("Z", "+00:00")
        ).astimezone(timezone.utc)

    except (KeyError, ValueError, TypeError, AttributeError):
        return datetime.max.replace(tzinfo=timezone.utc)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input",
        required=True
    )

    parser.add_argument(
        "--state",
        default="data/streaming/full_dataset.db"
    )

    parser.add_argument(
        "--output",
        default="outputs/streaming/full_dataset"
    )

    args = parser.parse_args()

    config = json.loads(
        Path("config/streaming_config.json").read_text(
            encoding="utf-8"
        )
    )

    start_time = time.perf_counter()

    print("Loading streaming datasets...")

    events = load_streaming_events(args.input)

    print("Total input events:", len(events))

    events.sort(key=arrival_key)

    topics = config["topics"]

    pubsub = PubSubSimulator(
        max_retries=config["max_delivery_attempts"]
    )

    for topic in topics.values():
        pubsub.create_topic(topic)

    consumer = StreamingConsumer(
        pubsub,
        db_path=args.state
    )

    try:

        print("Starting streaming processing...")

        for index, event in enumerate(events, start=1):

            event_type = (
                event.get("event_type")
                if isinstance(event, dict)
                else None
            )

            topic = (
                topics.get(event_type, "invalid-events")
                if isinstance(event_type, str)
                else "invalid-events"
            )

            pubsub.publish(topic, event)
            consumer.consume(topic)

            if index % 10000 == 0:
                print(
                    f"Processed {index:,} / "
                    f"{len(events):,} messages"
                )

        output_dir = Path(args.output)

        output_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        accepted = consumer.get_events()
        late = consumer.get_events("LATE")
        aggregates = consumer.get_aggregates()
        quarantine = consumer.get_quarantine()
        dead_letters = pubsub.get_dead_letters()

        summary = {
            **consumer.stats,
            "input_records": len(events),
            "stored_accepted_events": len(accepted),
            "stored_late_events": len(late),
            "stored_quarantined_records": len(quarantine),
            "dead_letter_count": len(dead_letters),
            "window_count": len(aggregates),
            "execution_seconds": round(
                time.perf_counter() - start_time, 2
            )
        }

        accounted = sum(
            summary[key]
            for key in [
                "accepted",
                "duplicates",
                "rejected",
                "late"
            ]
        )

        summary["accounted_records"] = accounted

        summary["reconciliation_status"] = (
            "PASSED"
            if accounted == len(events)
            else "FAILED"
        )

        outputs = {
            "processed_events.json": accepted,
            "window_aggregates.json": aggregates,
            "late_events.json": late,
            "quarantine.json": quarantine,
            "dead_letters.json": dead_letters,
            "processing_summary.json": summary
        }

        for filename, records in outputs.items():

            (output_dir / filename).write_text(
                json.dumps(records, indent=2),
                encoding="utf-8"
            )

        print("\nFINAL STREAMING SUMMARY")

        print(json.dumps(summary, indent=2))

        print("\nOutputs saved to:", output_dir)

    finally:
        consumer.close()


if __name__ == "__main__":
    main()
