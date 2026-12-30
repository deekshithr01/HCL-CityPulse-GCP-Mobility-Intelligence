
from collections import deque
from copy import deepcopy
from uuid import uuid4


class PubSubSimulator:

    def __init__(self, max_retries=3):
        self.topics = {}
        self.in_flight = {}
        self.dead_letters = []
        self.acknowledged = set()
        self.max_retries = max_retries

    def create_topic(self, topic_name):
        self.topics.setdefault(topic_name, deque())

    def publish(self, topic_name, event):
        self.create_topic(topic_name)

        message = {
            "message_id": str(uuid4()),
            "topic": topic_name,
            "data": deepcopy(event),
            "attempts": 0
        }

        self.topics[topic_name].append(message)
        return message["message_id"]

    def pull(self, topic_name, max_messages=100):
        self.create_topic(topic_name)
        messages = []

        while self.topics[topic_name] and len(messages) < max_messages:
            message = self.topics[topic_name].popleft()
            message["attempts"] += 1

            self.in_flight[message["message_id"]] = message
            messages.append(deepcopy(message))

        return messages

    def acknowledge(self, message_id):
        if message_id in self.in_flight:
            self.in_flight.pop(message_id)
            self.acknowledged.add(message_id)
            return True

        return False

    def retry(self, message_id, reason):
        message = self.in_flight.pop(message_id, None)

        if message is None:
            return False

        if message["attempts"] >= self.max_retries:
            message["reason"] = reason
            self.dead_letters.append(message)
        else:
            self.topics[message["topic"]].append(message)

        return True

    def reject(self, message_id, reason):
        message = self.in_flight.pop(message_id, None)

        if message is None:
            return False

        message["reason"] = reason
        self.dead_letters.append(message)
        return True

    def pending_count(self, topic_name):
        return len(self.topics.get(topic_name, []))

    def get_dead_letters(self):
        return deepcopy(self.dead_letters)


def create_citypulse_topics():
    pubsub = PubSubSimulator()

    for topic in ["trip-status", "gps-events", "payment-events"]:
        pubsub.create_topic(topic)

    return pubsub
