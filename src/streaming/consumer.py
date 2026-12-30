
import json
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

from src.processing.event_validator import validate_event
from src.processing.windowing import EventWindowAggregator
from src.processing.late_events import LateEventHandler


class StreamingConsumer:

    def __init__(
        self,
        pubsub,
        db_path="data/streaming/state.db"
    ):
        self.pubsub = pubsub

        config = json.loads(
            Path("config/project_config.json").read_text(
                encoding="utf-8"
            )
        )["streaming"]

        self.window_minutes = config["window_minutes"]
        self.lateness_minutes = config[
            "allowed_lateness_minutes"
        ]

        Path(db_path).parent.mkdir(
            parents=True, exist_ok=True
        )

        self.db = sqlite3.connect(db_path)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=NORMAL")
        self.db.execute("PRAGMA busy_timeout=5000")

        self.db.execute("""
            CREATE TABLE IF NOT EXISTS events (
                event_id TEXT PRIMARY KEY,
                event_json TEXT NOT NULL,
                status TEXT NOT NULL
            )
        """)

        self.db.execute("""
            CREATE TABLE IF NOT EXISTS quarantine (
                message_id TEXT PRIMARY KEY,
                record_json TEXT NOT NULL
            )
        """)

        self.db.commit()

        self.stats = {
            "received": 0,
            "accepted": 0,
            "duplicates": 0,
            "rejected": 0,
            "late": 0,
            "out_of_order": 0,
            "retries": 0
        }

    def load_state(self):

        handler = LateEventHandler(
            self.lateness_minutes,
            self.window_minutes
        )

        rows = self.db.execute("""
            SELECT event_json FROM events
            WHERE status = 'ACCEPTED'
        """).fetchall()

        for row in rows:
            event = json.loads(row[0])
            handler.classify(event)

        return handler

    def process_message(self, message):

        self.stats["received"] += 1

        message_id = message["message_id"]
        raw_event = message["data"]

        try:
            event, errors = validate_event(raw_event)

            if errors:
                record = {
                    "message_id": message_id,
                    "reason_codes": errors,
                    "original_event": raw_event
                }

                with self.db:
                    self.db.execute(
                        "INSERT OR IGNORE INTO quarantine "
                        "VALUES (?, ?)",
                        (message_id, json.dumps(record))
                    )

                self.stats["rejected"] += 1

                self.pubsub.reject(
                    message_id, ",".join(errors)
                )
                return

            event_id = event["event_id"]

            existing = self.db.execute(
                "SELECT 1 FROM events WHERE event_id = ?",
                (event_id,)
            ).fetchone()

            if existing:
                self.stats["duplicates"] += 1
                self.pubsub.acknowledge(message_id)
                return

            event = dict(event)

            event["processing_time"] = datetime.now(
                timezone.utc
            ).isoformat()

            classification = self.late_handler.classify(
                event
            )

            event["arrival_classification"] = classification

            status = (
                "LATE"
                if classification == "LATE"
                else "ACCEPTED"
            )

            with self.db:
                self.db.execute(
                    "INSERT INTO events VALUES (?, ?, ?)",
                    (event_id, json.dumps(event), status)
                )

            if classification == "LATE":
                self.stats["late"] += 1

            else:
                self.stats["accepted"] += 1

                if classification == "OUT_OF_ORDER":
                    self.stats["out_of_order"] += 1

            self.pubsub.acknowledge(message_id)

        except Exception as error:

            self.late_handler = self.load_state()

            self.stats["retries"] += 1

            self.pubsub.retry(
                message_id, str(error)
            )

    def consume(self, topic_name):

            if not hasattr(self, "late_handler"):
                self.late_handler = self.load_state()

            while self.pubsub.pending_count(topic_name):

                messages = self.pubsub.pull(topic_name)

                for message in messages:
                    self.process_message(message)

            return self.stats.copy()

    def get_events(self, status="ACCEPTED"):

        rows = self.db.execute(
            "SELECT event_json FROM events "
            "WHERE status = ? ORDER BY event_id",
            (status,)
        ).fetchall()

        return [json.loads(row[0]) for row in rows]

    def get_aggregates(self):

        aggregator = EventWindowAggregator(
            self.window_minutes
        )

        for event in self.get_events():
            aggregator.add_event(event)

        return aggregator.get_aggregates()

    def get_quarantine(self):

        rows = self.db.execute(
            "SELECT record_json FROM quarantine"
        ).fetchall()

        return [json.loads(row[0]) for row in rows]

    def backfill(self, event_id):

        with self.db:
            cursor = self.db.execute(
                "UPDATE events SET status = 'ACCEPTED' "
                "WHERE event_id = ? AND status = 'LATE'",
                (event_id,)
            )

        self.late_handler = self.load_state()

        return cursor.rowcount == 1

    def close(self):
        self.db.close()
