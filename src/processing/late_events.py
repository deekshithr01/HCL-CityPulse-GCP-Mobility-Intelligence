
from datetime import timedelta

from src.processing.windowing import (
    parse_timestamp,
    get_window
)


class LateEventHandler:

    def __init__(
        self,
        allowed_lateness_minutes=10,
        window_minutes=5
    ):
        self.allowed_lateness = timedelta(
            minutes=allowed_lateness_minutes
        )
        self.window_minutes = window_minutes
        self.max_event_time = None
        self.late_events = []
        self.out_of_order_count = 0

    def get_watermark(self):

        if self.max_event_time is None:
            return None

        return self.max_event_time - self.allowed_lateness

    def classify(self, event):

        event_time = parse_timestamp(
            event["event_time"]
        )

        window_start, window_end = get_window(
            event["event_time"],
            self.window_minutes
        )

        watermark = self.get_watermark()

        if watermark is not None and window_end <= watermark:

            return "LATE"

        if (
            self.max_event_time is not None
            and event_time < self.max_event_time
        ):
            self.out_of_order_count += 1
            return "OUT_OF_ORDER"

        self.max_event_time = event_time

        return "ON_TIME"

    def quarantine(self, event):

        record = {
            "event_id": event["event_id"],
            "reason_code": "LATE_EVENT",
            "event_time": event["event_time"],
            "watermark": self.get_watermark().isoformat(),
            "backfill_status": "PENDING",
            "original_event": event
        }

        self.late_events.append(record)

        return record

    def get_late_events(self):
        return self.late_events.copy()

    def get_statistics(self):

        watermark = self.get_watermark()

        return {
            "late_event_count": len(self.late_events),
            "out_of_order_count": self.out_of_order_count,
            "watermark": (
                watermark.isoformat()
                if watermark else None
            )
        }
