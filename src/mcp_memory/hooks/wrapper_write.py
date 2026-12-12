"""Find the memory write a wrapper tool call (such as a codemode script) runs."""

from __future__ import annotations

from collections.abc import Callable
import re

from mcp_memory.hooks.recall import codemode_tool_names
from mcp_memory.search.tool_names import MUTATING_TOOLS

_WRITE_CALL = re.compile(rf"_({'|'.join(map(re.escape, MUTATING_TOOLS))})\b")


def wrapped_write_tool(parameters: dict[str, object]) -> str | None:
    """Return the first memory write tool a wrapper call names, or None."""
    calls = codemode_tool_names(code) if isinstance(code := parameters.get("code"), str) else str(parameters)
    match = _WRITE_CALL.search(calls)
    return match.group(1) if match else None


def memory_write_call(
    tool_name: str,
    parameters: dict[str, object],
    is_write: Callable[[str, dict[str, object]], bool],
    is_wrapper: Callable[[str], bool],
) -> tuple[str, dict[str, object]] | None:
    """Return the memory write a call makes, directly or through a wrapper tool, or None."""
    if is_write(tool_name, parameters):
        return tool_name, parameters
    if is_wrapper(tool_name) and (written := wrapped_write_tool(parameters)):
        return written, {}
    return None
