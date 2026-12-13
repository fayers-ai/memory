"""Helpers describing MCP tool input schemas and validation errors."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pydantic import ValidationError


_NULL_SCHEMA: dict[str, str] = {"type": "null"}
_HIDDEN_ARGUMENTS = frozenset({"context_window_id", "context_turn"})


def prune_schema(node: Any) -> Any:
    """Drop string titles, null defaults, null union branches and hidden arguments (and their schema's extra ban)."""
    if isinstance(node, list):
        return [prune_schema(item) for item in node]
    if not isinstance(node, dict):
        return node
    pruned = {
        key: prune_schema(value)
        for key, value in node.items()
        if key not in _HIDDEN_ARGUMENTS
        and not (key == "additionalProperties" and _HIDDEN_ARGUMENTS & set(node.get("properties", ())))
        and not (key == "title" and isinstance(value, str))
        and not (key == "default" and value is None)
    }
    branches = pruned.get("anyOf")
    if isinstance(branches, list) and _NULL_SCHEMA in branches:
        remaining = [branch for branch in branches if branch != _NULL_SCHEMA]
        del pruned["anyOf"]
        if len(remaining) == 1:
            pruned.update(remaining[0])
        else:
            pruned["anyOf"] = remaining
    return pruned


def _schema_type(schema: dict[str, Any]) -> str:
    """Render a JSON schema node as a short type, e.g. ``string`` or ``[object]``."""
    if schema.get("type") == "array":
        return f"[{_schema_type(schema.get('items', {}))}]"
    if "anyOf" in schema:
        return " | ".join(_schema_type(branch) for branch in schema["anyOf"])
    return str(schema.get("type", "any"))


def expected_arguments(schema: dict[str, Any]) -> str:
    """List a tool's arguments with their types, marking optional ones with ``?``."""
    required = set(schema.get("required", []))
    return ", ".join(
        f"{name}{'' if name in required else '?'}: {_schema_type(node)}"
        for name, node in prune_schema(schema).get("properties", {}).items()
    )


_ENTITY_NAME_ARGUMENTS = ("name", "entityName")


def entity_name_hints(schema: dict[str, Any], error: ValidationError) -> list[str]:
    """Name the entity-name argument a tool expects where the call used the other spelling."""
    properties = schema.get("properties", {})
    unknown = {str(item["loc"][0]) for item in error.errors() if item["type"] == "extra_forbidden" and item["loc"]}
    hints = [
        f"Unknown field '{wrong}', did you mean '{right}'?"
        for wrong, right in (_ENTITY_NAME_ARGUMENTS, _ENTITY_NAME_ARGUMENTS[::-1])
        if wrong in unknown and wrong not in properties and right in properties
    ]
    for field in sorted(unknown - properties.keys()):
        hints.extend(
            f"Unknown field '{field}': it goes on each item of '{argument}'."
            for argument, node in properties.items()
            if field in _item_properties(schema, node)
        )
    return hints


def _item_properties(schema: dict[str, Any], node: dict[str, Any]) -> dict[str, Any]:
    """Return the properties of an array argument's item schema, following a local reference."""
    item = node.get("items")
    if not isinstance(item, dict):
        return {}
    reference = item.get("$ref")
    if isinstance(reference, str) and reference.startswith("#/$defs/"):
        item = schema.get("$defs", {}).get(reference.removeprefix("#/$defs/"), {})
    properties: dict[str, Any] = item.get("properties", {})
    return properties
