
import pytest

from src.streaming.pubsub_simulator import create_citypulse_topics
from src.streaming.consumer import StreamingConsumer
from scripts.run_streaming_demo import make_event


@pytest.fixture
def pipeline(tmp_path):
    pubsub = create_citypulse_topics()
    consumer = StreamingConsumer(
        pubsub, str(tmp_path / "state.db")
    )

    yield pubsub, consumer

    consumer.close()


def gps_event(event_id, event_time, latitude=12.97):
    return make_event(
        event_id,
        "GPS",
        event_time,
        {
            "trip_id": "TRIP001",
            "vehicle_id": "VEH001",
            "latitude": latitude,
            "longitude": 77.59,
            "speed_kmph": 35,
            "service_zone": "ZONE_A"
        }
    )


def test_inc01_duplicate_replay(pipeline):
    p, c = pipeline

    trip = make_event(
        "T001", "TRIP_STATUS",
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
        "P001", "PAYMENT",
        "2026-12-30T10:30:00Z",
        {
            "payment_id": "PAY001",
            "trip_id": "TRIP001",
            "amount": 250,
            "payment_status": "PAID",
            "transaction_reference": "TXN001"
        }
    )

    for _ in range(3):
        p.publish("trip-status", trip)
        p.publish("payment-events", payment)

    c.consume("trip-status")
    c.consume("payment-events")

    events = c.get_events()

    assert len(events) == 2
    assert c.stats["duplicates"] == 4

    revenue = sum(
        e["payload"]["amount"]
        for e in events
        if e["event_type"] == "PAYMENT"
    )

    assert revenue == 250

    assert sum(
        row["booking_count"]
        for row in c.get_aggregates()
    ) == 1


def test_inc03_late_gps_backfill(pipeline):
    p, c = pipeline

    p.publish(
        "gps-events",
        gps_event("G001", "2026-12-30T10:30:00Z")
    )

    p.publish(
        "gps-events",
        gps_event("G002", "2026-12-30T10:05:00Z")
    )

    c.consume("gps-events")

    assert len(c.get_events("LATE")) == 1
    assert len(c.get_events()) == 1

    assert c.backfill("G002")
    assert not c.backfill("G002")

    assert len(c.get_events()) == 2
    assert len(c.get_events("LATE")) == 0

    assert sum(
        row["gps_count"]
        for row in c.get_aggregates()
    ) == 2


def test_inc04_poison_message(pipeline):
    p, c = pipeline

    p.publish("gps-events", "invalid json")

    p.publish(
        "gps-events",
        gps_event(
            "G001",
            "2026-12-30T10:30:00Z",
            latitude=150
        )
    )

    p.publish(
        "gps-events",
        gps_event("G002", "2026-12-30T10:30:00Z")
    )

    c.consume("gps-events")

    assert len(c.get_quarantine()) == 2
    assert len(p.get_dead_letters()) == 2
    assert len(c.get_events()) == 1

    reasons = [
        reason
        for record in c.get_quarantine()
        for reason in record["reason_codes"]
    ]

    assert "MALFORMED_JSON" in reasons
    assert "INVALID_LATITUDE" in reasons
    assert c.stats["accepted"] == 1
    assert c.stats["rejected"] == 2
