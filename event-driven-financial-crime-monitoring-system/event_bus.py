"""A small publish/subscribe event bus: the core of the event-driven design."""

from collections import defaultdict, deque


class EventBus:
    def __init__(self):
        self.handlers = defaultdict(list)
        self.queue = deque()
        self.errors = []

    def subscribe(self, event_type, handler):
        self.handlers[event_type].append(handler)

    def publish(self, event_type, data):
        self.queue.append((event_type, data))

    def run(self):
        """Deliver queued events in order. One failing handler stops no other."""
        while self.queue:
            event_type, data = self.queue.popleft()
            for handler in self.handlers[event_type]:
                try:
                    handler(data)
                except Exception as error:
                    self.errors.append(f"{handler.__name__}: {error}")
