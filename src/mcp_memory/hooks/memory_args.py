"""Argument parsing for memory tool calls seen by the hooks."""

from __future__ import annotations

import json


def extract_memory_project(
    tool_name: str,
    parameters: dict[str, object],
) -> str | None:
    """Extract the project parameter from a memory write tool call."""
    args = parse_mcp_arguments(tool_name, parameters)
    return str(args.get("project", "")) or None


def parse_mcp_arguments(
    tool_name: str,
    parameters: dict[str, object],
) -> dict[str, object]:
    """Parse the arguments dict from an MCP tool call or direct call."""
    if tool_name == "use_mcp_tool":
        raw = parameters.get("arguments", "{}")
        if isinstance(raw, str):
            try:
                return dict(json.loads(raw))
            except (ValueError, TypeError):
                return {}
        if isinstance(raw, dict):
            return raw
    return parameters
