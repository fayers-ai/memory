"""Tool-call spans leave only the tool name, duration and error."""

import json

from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.trace import SpanKind, StatusCode

from mcp_memory.usage.spans import JsonlSpanExporter, build_provider


def _read(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def test_tool_span_keeps_only_name_duration_and_error(tmp_path):
    path = tmp_path / "spans.jsonl"
    provider = build_provider(path)
    tracer = provider.get_tracer("t")
    with tracer.start_as_current_span(
        "tools/call search_nodes",
        kind=SpanKind.SERVER,
        attributes={
            "mcp.method.name": "tools/call",
            "gen_ai.tool.name": "search_nodes",
            "secret": "memory text",
        },
    ):
        pass
    provider.force_flush()
    [row] = _read(path)
    assert set(row) == {"tool", "duration_ms", "error"}
    assert row["tool"] == "search_nodes"
    assert row["error"] is None
    assert row["duration_ms"] >= 0


def test_error_type_is_kept_and_message_is_not(tmp_path):
    path = tmp_path / "spans.jsonl"
    provider = build_provider(path)
    with provider.get_tracer("t").start_as_current_span("tools/call x", attributes={"gen_ai.tool.name": "x"}) as span:
        span.set_attribute("error.type", "ValueError")
        span.set_status(StatusCode.ERROR, "private text")
    provider.force_flush()
    [row] = _read(path)
    assert row["error"] == "ValueError"
    assert "private" not in path.read_text()


def test_non_tool_spans_are_skipped(tmp_path):
    path = tmp_path / "spans.jsonl"
    provider = build_provider(path)
    with provider.get_tracer("t").start_as_current_span("tools/list"):
        pass
    provider.force_flush()
    assert not path.exists() or path.read_text() == ""


def test_file_rotates_at_the_size_cap(tmp_path):
    path = tmp_path / "spans.jsonl"
    exporter = JsonlSpanExporter(path, max_bytes=200)
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    for _ in range(20):
        with provider.get_tracer("t").start_as_current_span("tools/call a", attributes={"gen_ai.tool.name": "a"}):
            pass
    assert path.with_name("spans.jsonl.1").exists()
    assert path.stat().st_size <= 400
