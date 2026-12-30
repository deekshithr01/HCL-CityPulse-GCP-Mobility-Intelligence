
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from src.streaming.pubsub_simulator import (
    create_citypulse_topics
)
from src.streaming.consumer import StreamingConsumer


def make_event(event_id, event_type, event_time, payload):
    return {
        "event_id": event_id,
        "event_type": event_type,
        "event_time": event_time,
        "publish_time": "2026-12-30T10:31:00Z",
        "schema_version": "1.0",
        "payload": payload
    }


def main():

    pubsub = create_citypulse_topics()

    with TemporaryDirectory() as temp_dir:

        consumer = StreamingConsumer(
            pubsub,
            db_path=str(Path(temp_dir) / "state.db")
        )

        trip = make_event(
            "EVT001", "TRIP_STATUS",
            "2026-12-30T10:30:00Z",
            {
                "trip_id": "TRIP001",
                "trip_status": "BOOKED",
                "source_sequence": 1,
                "driver_id": "DRV001",
                "vehicle_id": "VEH001",
                "pickup_zone": "ZONE_A"
            }
        )

        payment = make_event(
            "EVT002", "PAYMENT",
            "2026-12-30T10:30:00Z",
            {
                "payment_id": "PAY001",
                "trip_id": "TRIP001",
                "amount": 250,
                "payment_status": "PAID",
                "transaction_reference": "TXN001"
            }
        )

        gps = make_event(
            "EVT003", "GPS",
            "2026-12-30T10:30:00Z",
            {
                "trip_id": "TRIP001",
                "vehicle_id": "VEH001",
                "latitude": 12.97,
                "longitude": 77.59,
                "speed_kmph": 35,
                "service_zone": "ZONE_A"
            }
        )

        # INC-01: Replay the same batch three times
        for _ in range(3):
            pubsub.publish("trip-status", trip)
            pubsub.publish("payment-events", payment)
            pubsub.publish("gps-events", gps)

        for topic in pubsub.topics:
            consumer.consume(topic)

        events = consumer.get_events()

        revenue = sum(
            e["payload"]["amount"]
            for e in events
            if e["event_type"] == "PAYMENT"
        )

        assert len(events) == 3
        assert consumer.stats["duplicates"] == 6
        assert revenue == 250

        print("INC-01: PASSED")
        print("Unique events:", len(events))
        print("Duplicates prevented:", consumer.stats["duplicates"])
        print("Payment total:", revenue)

        # INC-03: Late GPS event
        late_gps = make_event(
            "EVT004", "GPS",
            "2026-12-30T10:05:00Z",
            gps["payload"].copy()
        )

        pubsub.publish("gps-events", late_gps)
        consumer.consume("gps-events")

        assert len(consumer.get_events("LATE")) == 1

        print("\nINC-03: Late event detected")

        late_records = consumer.get_events("LATE")

        assert consumer.backfill("EVT004")
        assert not consumer.backfill("EVT004")
        assert len(consumer.get_events()) == 4

        print("Controlled backfill: PASSED")

        # INC-04: Poison messages
        invalid_gps = make_event(
            "EVT005", "GPS",
            "2026-12-30T10:30:00Z",
            {**gps["payload"], "latitude": 150}
        )

        valid_gps = make_event(
            "EVT006", "GPS",
            "2026-12-30T10:31:00Z",
            gps["payload"].copy()
        )

        pubsub.publish("gps-events", "invalid json")
        pubsub.publish("gps-events", invalid_gps)
        pubsub.publish("gps-events", valid_gps)

        consumer.consume("gps-events")

        assert len(consumer.get_quarantine()) == 2
        assert len(pubsub.get_dead_letters()) == 2
        assert len(consumer.get_events()) == 5

        print("\nINC-04: PASSED")
        print("Quarantined records:", len(consumer.get_quarantine()))
        print("Dead-letter records:", len(pubsub.get_dead_letters()))
        print("Valid processing continued successfully")

        # Generate evidence outputs
        output_dir = Path("outputs/streaming")
        output_dir.mkdir(parents=True, exist_ok=True)

        outputs = {
            "processed_events.json": consumer.get_events(),
            "window_aggregates.json": consumer.get_aggregates(),
            "late_events.json": late_records,
            "quarantine.json": consumer.get_quarantine(),
            "dead_letters.json": pubsub.get_dead_letters(),
            "processing_summary.json": consumer.stats
        }

        for filename, records in outputs.items():
            (output_dir / filename).write_text(
                json.dumps(records, indent=2),
                encoding="utf-8"
            )

        print("\nFINAL PROCESSING SUMMARY")
        print(json.dumps(consumer.stats, indent=2))
        print("\nOutputs saved to:", output_dir)
        print("ALL THREE FAILURE SCENARIOS PASSED")

        consumer.close()


if __name__ == "__main__":
    main()
