"""Take a created entity's type from its name prefix when none is given."""

from typing import Any

from .models import VALID_ENTITY_TYPES


def with_prefix_types(entities: list[Any]) -> list[Any]:
    """Return the entities with entityType set from the name prefix where it is missing and the prefix is valid."""
    typed = []
    for entity in entities:
        prefix = str(entity.get("name", "")).split("/", 1)[0]
        typed.append(
            {**entity, "entityType": prefix}
            if not entity.get("entityType") and prefix in VALID_ENTITY_TYPES
            else entity
        )
    return typed
