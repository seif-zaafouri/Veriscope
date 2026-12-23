"""Per-process counters. No request paths, documents or prompts in labels."""
from collections import Counter
from threading import Lock
from time import monotonic


class Metrics:
    def __init__(self):
        self.lock = Lock()
        self.counts = Counter()

    def add(self, **values):
        with self.lock:
            self.counts.update(values)

    def snapshot(self):
        with self.lock:
            return dict(self.counts)


metrics = Metrics()


class Measure:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["path"] == "/metrics":
            return await self.app(scope, receive, send)
        start = monotonic()
        status = 500
        metrics.add(active=1)

        async def observe(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            await send(message)
        try:
            await self.app(scope, receive, observe)
        finally:
            metrics.add(active=-1, requests=1, duration_ms=round(1000*(monotonic()-start)),
                        server_errors=int(status>=500), client_errors=int(400<=status<500))
