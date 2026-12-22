"""Tool-call spans, written to a local file with only the tool name, duration and error type.

The ``mcp`` package makes one span per call. This module keeps three fields of each ``tools/call`` span and drops
every other attribute, so no argument, result or memory text reaches the file.
"""

from collections.abc import Sequence
import json
import logging
from pathlib import Path
import threading

from opentelemetry import trace
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, SpanExporter, SpanExportResult

logger = logging.getLogger(__name__)

SPANS_NAME = "tool-spans.jsonl"
MAX_BYTES = 1_000_000
_TOOL_ATTRIBUTE = "gen_ai.tool.name"
_ERROR_ATTRIBUTE = "error.type"


class JsonlSpanExporter(SpanExporter):
    """Append one JSON line per tool-call span, moving the file to ``<name>.1`` at ``max_bytes``."""

    def __init__(self, path: Path, max_bytes: int = MAX_BYTES) -> None:
        self._path = path
        self._max_bytes = max_bytes
        self._lock = threading.Lock()

    def _append(self, lines: list[str]) -> None:
        with self._lock:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            if self._path.exists() and self._path.stat().st_size >= self._max_bytes:
                self._path.replace(self._path.with_name(self._path.name + ".1"))
            with self._path.open("a", encoding="utf-8") as handle:
                handle.write("\n".join(lines) + "\n")

    def export(self, spans: Sequence[ReadableSpan]) -> SpanExportResult:
        lines = []
        for span in spans:
            attributes = span.attributes or {}
            tool = attributes.get(_TOOL_ATTRIBUTE)
            if not isinstance(tool, str) or span.end_time is None or span.start_time is None:
                continue
            error = attributes.get(_ERROR_ATTRIBUTE)
            row = {
                "tool": tool,
                "duration_ms": round((span.end_time - span.start_time) / 1e6, 3),
                "error": error if isinstance(error, str) else None,
            }
            lines.append(json.dumps(row))
        if not lines:
            return SpanExportResult.SUCCESS
        try:
            self._append(lines)
        except OSError:
            logger.exception("Could not write tool spans")
            return SpanExportResult.FAILURE
        return SpanExportResult.SUCCESS


def build_provider(path: Path, max_bytes: int = MAX_BYTES) -> TracerProvider:
    """Return a tracer provider that writes tool-call spans to ``path``."""
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(JsonlSpanExporter(path, max_bytes)))
    return provider


def install(path: Path) -> None:
    """Send the process's spans to ``path``."""
    trace.set_tracer_provider(build_provider(path))
