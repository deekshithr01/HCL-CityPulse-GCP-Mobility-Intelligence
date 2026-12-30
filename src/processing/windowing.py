
from datetime import datetime, timedelta, timezone


def parse_timestamp(value):
    return datetime.fromisoformat(
        value.replace("Z", "+00:00")
    ).astimezone(timezone.utc)


def get_window(event_time, window_minutes=5):

    timestamp = parse_timestamp(event_time)

    epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
    interval = timedelta(minutes=window_minutes)

    window_start = (
        epoch + ((timestamp - epoch) // interval) * interval
    )

    window_end = window_start + interval

    return window_start, window_end


class EventWindowAggregator:

    def __init__(self, window_minutes=5):
        self.window_minutes = window_minutes
        self.windows = {}
        self.event_ids = set()

    def add_event(self, event):

        event_id = event["event_id"]

        if event_id in self.event_ids:
            return False

        start, end = get_window(
            event["event_time"],
            self.window_minutes
        )

        event_type = event["event_type"]
        payload = event["payload"]

        zone = (
            payload.get("pickup_zone")
            or payload.get("service_zone")
            or "UNKNOWN"
        )

        key = (
            start.isoformat(),
            end.isoformat(),
            event_type,
            zone
        )

        if key not in self.windows:
            self.windows[key] = {
                "window_start": start.isoformat(),
                "window_end": end.isoformat(),
                "event_type": event_type,
                "service_zone": zone,
                "event_count": 0,
                "booking_count": 0,
                "gps_count": 0,
                "payment_event_count": 0
            }

        record = self.windows[key]
        record["event_count"] += 1

        if (
            event_type == "TRIP_STATUS"
            and payload.get("trip_status") == "BOOKED"
        ):
            record["booking_count"] += 1

        elif event_type == "GPS":
            record["gps_count"] += 1

        elif event_type == "PAYMENT":
            record["payment_event_count"] += 1

        self.event_ids.add(event_id)

        return True

    def get_aggregates(self):
        return [
            self.windows[key].copy()
            for key in sorted(self.windows)
        ]
