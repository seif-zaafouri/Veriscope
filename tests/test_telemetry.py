from importlib.util import find_spec
from unittest import TestCase, skipUnless
from unittest.mock import patch

from veriscope.agents.telemetry import Runs, observe


class MetricsTests(TestCase):
    def test_window(self):
        runs = Runs()
        for _ in range(260):
            with runs.track() as stats:
                stats["abstained"] += 1
        self.assertEqual(runs.snapshot()["window"], 256)
        self.assertEqual(runs.snapshot()["abstained"], 260)

    @skipUnless(find_spec("langfuse"), "optional tracing SDK")
    def test_nested_spans_do_not_capture_error_text(self):
        from langfuse import Langfuse
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.sampling import ALWAYS_ON
        from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
            InMemorySpanExporter,
        )

        sink = InMemorySpanExporter()
        provider = TracerProvider(sampler=ALWAYS_ON)
        backend = Langfuse(
            public_key="pk-lf-local",
            secret_key="sk-lf-local",
            base_url="http://localhost:3000",
            span_exporter=sink,
            tracing_enabled=True,
            tracer_provider=provider,
        )
        self.addCleanup(backend.shutdown)
        with patch("veriscope.agents.telemetry.client", return_value=backend):
            with (
                self.assertRaisesRegex(ValueError, "private paper text"),
                Runs().track(),
            ):
                with observe("ollama", "generation") as data:
                    data.update(input_tokens=42, output_tokens=6)
                with observe("verify_claim", "tool"):
                    raise ValueError("private paper text")
        backend.flush()
        spans = sink.get_finished_spans()
        self.assertEqual(
            {s.name for s in spans}, {"evidence-review", "ollama", "verify_claim"}
        )
        self.assertEqual(len({s.context.trace_id for s in spans}), 1)
        for span in spans:
            self.assertNotIn("private paper text", span.to_json())
