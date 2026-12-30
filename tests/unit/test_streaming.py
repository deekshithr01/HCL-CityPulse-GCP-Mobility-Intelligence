
import pytest

from src.streaming.pubsub_simulator import (
    PubSubSimulator,
    create_citypulse_topics
)
from src.processing.event_validator import validate_event
from src.processing.deduplication import EventDeduplicator
from src.processing.windowing import (
    get_window,
    EventWindowAggregator
)
from src.processing.late_events import LateEventHandler
from src.streaming.consumer import StreamingConsumer
from scripts.run_streaming_demo import make_event


@pytest.fixture
def gps_event():
    return make_event(
        "GPS001",
        "GPS",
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


def test_topic_creation():
    p = create_citypulse_topics()
    assert len(p.topics) == 3


def test_publish():
    p = PubSubSimulator()
    p.publish("gps", {"event_id": "E1"})
    assert p.pending_count("gps") == 1


def test_acknowledgement():
    p = PubSubSimulator()
    mid = p.publish("gps", {})
    p.pull("gps")
    assert p.acknowledge(mid)
    assert mid in p.acknowledged


def test_retry():
    p = PubSubSimulator()
    mid = p.publish("gps", {})
    p.pull("gps")
    p.retry(mid, "TEMPORARY_ERROR")
    assert p.pending_count("gps") == 1


def test_dead_letter():
    p = PubSubSimulator(max_retries=3)
    mid = p.publish("gps", {})

    for _ in range(3):
        p.pull("gps")
        p.retry(mid, "PROCESSING_ERROR")

    assert len(p.get_dead_letters()) == 1
    assert p.pending_count("gps") == 0


def test_malformed_json():
    _, errors = validate_event("invalid json")
    assert "MALFORMED_JSON" in errors


def test_missing_fields():
    _, errors = validate_event({})
    assert "MISSING_EVENT_ID" in errors


def test_valid_gps(gps_event):
    _, errors = validate_event(gps_event)
    assert errors == []


@pytest.mark.parametrize("latitude", [91, -91, 150])
def test_invalid_latitude(gps_event, latitude):
    gps_event["payload"]["latitude"] = latitude
    _, errors = validate_event(gps_event)
    assert "INVALID_LATITUDE" in errors


def test_invalid_longitude(gps_event):
    gps_event["payload"]["longitude"] = 181
    _, errors = validate_event(gps_event)
    assert "INVALID_LONGITUDE" in errors


def test_negative_speed(gps_event):
    gps_event["payload"]["speed_kmph"] = -10
    _, errors = validate_event(gps_event)
    assert "INVALID_SPEED" in errors


def test_invalid_timestamp(gps_event):
    gps_event["event_time"] = "invalid"
    _, errors = validate_event(gps_event)
    assert "INVALID_EVENT_TIME" in errors


def test_schema_version(gps_event):
    gps_event["schema_version"] = "2.0"
    _, errors = validate_event(gps_event)
    assert "UNSUPPORTED_SCHEMA_VERSION" in errors


def test_deduplication():
    d = EventDeduplicator()

    assert not d.is_duplicate("E1")
    assert d.mark_processed("E1")
    assert d.is_duplicate("E1")
    assert d.unique_count() == 1

    d.close()


def test_persistent_deduplication(tmp_path):
    path = str(tmp_path / "dedup.db")

    d = EventDeduplicator(path)
    d.mark_processed("E1")
    d.close()

    d = EventDeduplicator(path)
    assert d.is_duplicate("E1")
    d.close()


def test_window_assignment():
    start, end = get_window(
        "2026-12-30T10:03:25Z"
    )
    assert start.minute == 0
    assert end.minute == 5


def test_window_boundary():
    start, end = get_window(
        "2026-12-30T10:05:00Z"
    )
    assert start.minute == 5
    assert end.minute == 10


def test_window_duplicate(gps_event):
    a = EventWindowAggregator()

    assert a.add_event(gps_event)
    assert not a.add_event(gps_event)
    assert a.get_aggregates()[0]["event_count"] == 1


def test_out_of_order():
    h = LateEventHandler()

    assert h.classify({
        "event_time": "2026-12-30T10:30:00Z"
    }) == "ON_TIME"

    assert h.classify({
        "event_time": "2026-12-30T10:25:00Z"
    }) == "OUT_OF_ORDER"


def test_late_event():
    h = LateEventHandler()

    h.classify({
        "event_time": "2026-12-30T10:30:00Z"
    })

    assert h.classify({
        "event_time": "2026-12-30T10:05:00Z"
    }) == "LATE"


def test_consumer_restart(tmp_path, gps_event):
    path = str(tmp_path / "state.db")
    p = create_citypulse_topics()

    c = StreamingConsumer(p, path)
    p.publish("gps-events", gps_event)
    c.consume("gps-events")
    c.close()

    c = StreamingConsumer(p, path)
    p.publish("gps-events", gps_event)
    c.consume("gps-events")

    assert len(c.get_events()) == 1
    assert c.stats["duplicates"] == 1

    c.close()


def test_timestamp_preservation(tmp_path, gps_event):
    p = create_citypulse_topics()
    c = StreamingConsumer(
        p, str(tmp_path / "state.db")
    )

    p.publish("gps-events", gps_event)
    c.consume("gps-events")

    event = c.get_events()[0]

    assert event["event_time"] == gps_event["event_time"]
    assert event["publish_time"] == gps_event["publish_time"]
    assert "processing_time" in event

    c.close()


def test_consumer_out_of_order(tmp_path, gps_event):
    p = create_citypulse_topics()
    c = StreamingConsumer(
        p, str(tmp_path / "state.db")
    )

    p.publish("gps-events", gps_event)

    older = {
        **gps_event,
        "event_id": "GPS002",
        "event_time": "2026-12-30T10:25:00Z"
    }

    p.publish("gps-events", older)
    c.consume("gps-events")

    assert len(c.get_events()) == 2
    assert c.stats["out_of_order"] == 1

    c.close()
