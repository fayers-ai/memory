"""The text appended to a tool call's validation error."""

from typing import Any

_BATCHED_OBSERVATIONS_HINT = (
    "add_observations takes one call per entity: entityName, observations: [string], provenance. "
    "A batched observations list of {entityName, contents} objects is not accepted."
)


def hints(tool: str, arguments: dict[str, Any], expected: str) -> str:
    """Return the expected arguments, plus a line naming the right call shape for a known wrong one."""
    text = f"\nExpected arguments: {expected}"
    if tool == "add_observations" and any(isinstance(item, dict) for item in arguments.get("observations") or []):
        text += f"\n{_BATCHED_OBSERVATIONS_HINT}"
    return text
