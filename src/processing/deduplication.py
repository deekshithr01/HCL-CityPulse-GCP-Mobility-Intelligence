
import sqlite3
from pathlib import Path


class EventDeduplicator:

    def __init__(self, db_path=":memory:"):

        if db_path != ":memory:":
            Path(db_path).parent.mkdir(
                parents=True, exist_ok=True
            )

        self.connection = sqlite3.connect(db_path)

        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS processed_events (
                event_id TEXT PRIMARY KEY
            )
        """)

        self.connection.commit()
        self.duplicate_count = 0

    def is_duplicate(self, event_id):

        result = self.connection.execute(
            "SELECT 1 FROM processed_events WHERE event_id = ?",
            (event_id,)
        ).fetchone()

        if result is not None:
            self.duplicate_count += 1
            return True

        return False

    def mark_processed(self, event_id):

        cursor = self.connection.execute(
            "INSERT OR IGNORE INTO processed_events VALUES (?)",
            (event_id,)
        )

        self.connection.commit()

        return cursor.rowcount == 1

    def unique_count(self):

        return self.connection.execute(
            "SELECT COUNT(*) FROM processed_events"
        ).fetchone()[0]

    def close(self):
        self.connection.close()
