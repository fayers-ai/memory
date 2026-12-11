"""Accept add_observations in the legacy batched shape as well as the per-entity shape."""

from collections.abc import Callable
from typing import Any

_Add = Callable[[str, list[str]], dict[str, Any]]


def add_either_shape(
    entity_name: str | None, observations: list[Any] | None, add: _Add, reject: Callable[[list[str]], None]
) -> dict[str, Any]:
    """Write per entity: one call for entityName + strings, or one per {entityName, contents} item."""
    if observations is None:
        raise ValueError("observations is required.")
    if entity_name is not None:
        if any(not isinstance(o, str) for o in observations):
            raise ValueError("observations must be strings when entityName is given.")
        reject(observations)
        return add(entity_name, observations)
    for item in observations:
        if not (isinstance(item, dict) and isinstance(item.get("entityName"), str)):
            raise TypeError("Without entityName, each observation must be {entityName, contents: [...]}.")
        if not isinstance(item.get("contents"), list):
            raise TypeError("Without entityName, each observation must be {entityName, contents: [...]}.")
    for item in observations:
        reject(item["contents"])
    results = [add(item["entityName"], item["contents"]) for item in observations]
    combined: dict[str, Any] = {
        "message": " ".join(str(r["message"]) for r in results),
        "count": sum(int(r["count"]) for r in results),
        "hashes": [h for r in results for h in r["hashes"]],
    }
    likely = [d for r in results for d in r.get("likely_duplicates", [])]
    if likely:
        combined["likely_duplicates"] = likely
    return combined
