"""Bounded local statistics. Only fixed labels and numbers reach Langfuse."""

from collections import Counter, deque
from contextlib import contextmanager, nullcontext
from functools import lru_cache
from math import ceil
import os
from threading import Lock
from time import monotonic


@lru_cache(maxsize=1)
def client():
    if os.getenv("PAPERTRACE_TRACE") == "langfuse":
        from langfuse import get_client

        return get_client()


@contextmanager
def observe(name, kind="span"):
    backend = client()
    context = (
        backend.start_as_current_observation(name=name, as_type=kind)
        if backend
        else nullcontext()
    )
    with context as span:
        fields = {}
        yield fields
        if span:
            span.update(metadata=fields)


class Runs:
    def __init__(self):
        self.lock = Lock()
        self.totals = Counter()
        self.durations = deque(maxlen=256)

    @contextmanager
    def track(self):
        start = monotonic()
        stats = Counter()
        with observe("evidence-review") as fields:
            try:
                yield stats
            finally:
                elapsed = round(1000 * (monotonic() - start))
                if not (stats["reported"] or stats["abstained"]):
                    stats["failed"] += 1
                with self.lock:
                    self.durations.append(elapsed)
                    self.totals.update(stats)
                fields.update(stats, duration_ms=elapsed)

    def snapshot(self):
        with self.lock:
            values = sorted(self.durations)
            p95 = values[ceil(0.95 * len(values)) - 1] if values else None
            return dict(self.totals, p95_ms=p95, window=len(values))


runs = Runs()
