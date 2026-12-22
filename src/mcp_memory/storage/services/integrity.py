"""Relation-graph integrity policy: orphan checks shared by entities and relations."""

from __future__ import annotations

from typing import TYPE_CHECKING

from mcp_memory.models import STRUCTURAL_ENTITY_TYPES
from mcp_memory.storage.pure.sql import placeholders

from .ids import get_entity_type_name

if TYPE_CHECKING:
    from collections.abc import Sequence

    from mcp_memory.storage.connection import Connection


def _is_structural_entity(connection: Connection, entity_id: int) -> bool:
    """Return whether an entity is exempt from orphan checks."""
    return get_entity_type_name(connection, entity_id) in STRUCTURAL_ENTITY_TYPES


def would_be_orphaned_by_relation_delete(
    connection: Connection, entity_id: int, source_id: int, target_id: int, relation_type_id: int
) -> bool:
    """Return whether deleting one specific relation would leave the entity orphaned."""
    if _is_structural_entity(connection, entity_id):
        return False
    row = connection.query_one(
        "SELECT COUNT(*) AS n FROM relations r "
        "JOIN entities src ON r.source_id = src.id "
        "JOIN entities tgt ON r.target_id = tgt.id "
        "WHERE r.deleted_at IS NULL AND src.deleted_at IS NULL AND tgt.deleted_at IS NULL "
        "AND (r.source_id = ? OR r.target_id = ?) "
        "AND NOT (r.source_id = ? AND r.target_id = ? AND r.relation_type_id = ?)",
        (entity_id, entity_id, source_id, target_id, relation_type_id),
    )
    assert row is not None
    return int(row["n"]) == 0


def _orphaned_neighbors_if_entities_deleted(connection: Connection, entity_ids: Sequence[int]) -> list[str]:
    """Return neighbors outside the set that would be orphaned if every entity in it were deleted."""
    ids = placeholders(len(entity_ids))
    rows = connection.query_all(
        "SELECT DISTINCT other.id AS id, other.name AS name "
        "FROM relations r "
        "JOIN entities src ON r.source_id = src.id "
        "JOIN entities tgt ON r.target_id = tgt.id "
        "JOIN entities other "
        f"ON other.id = CASE WHEN r.source_id IN ({ids}) THEN r.target_id ELSE r.source_id END "
        "WHERE r.deleted_at IS NULL AND src.deleted_at IS NULL AND tgt.deleted_at IS NULL "
        f"AND (r.source_id IN ({ids}) OR r.target_id IN ({ids})) AND other.id NOT IN ({ids})",
        (*entity_ids, *entity_ids, *entity_ids, *entity_ids),
    )
    orphaned: list[str] = []
    for row in rows:
        other_id = int(row["id"])
        if _is_structural_entity(connection, other_id):
            continue
        remaining = connection.query_one(
            "SELECT COUNT(*) AS n FROM relations r "
            "JOIN entities src ON r.source_id = src.id "
            "JOIN entities tgt ON r.target_id = tgt.id "
            "WHERE r.deleted_at IS NULL AND src.deleted_at IS NULL AND tgt.deleted_at IS NULL "
            "AND (r.source_id = ? OR r.target_id = ?) "
            f"AND r.source_id NOT IN ({ids}) AND r.target_id NOT IN ({ids})",
            (other_id, other_id, *entity_ids, *entity_ids),
        )
        assert remaining is not None
        if int(remaining["n"]) == 0:
            orphaned.append(str(row["name"]))
    return orphaned


def refuse_unsafe_delete(connection: Connection, name: str, entity_ids: Sequence[int]) -> None:
    """Raise when deleting the entities together would leave live incoming relations or orphan a neighbor."""
    ids = placeholders(len(entity_ids))
    incoming = connection.query_all(
        "SELECT e.name FROM relations r "
        "JOIN entities e ON r.source_id = e.id "
        f"WHERE r.target_id IN ({ids}) AND r.source_id NOT IN ({ids}) "
        "AND r.deleted_at IS NULL AND e.deleted_at IS NULL",
        (*entity_ids, *entity_ids),
    )
    if incoming:
        sources = list(dict.fromkeys(row["name"] for row in incoming))
        raise ValueError(
            f"Cannot delete '{name}': {len(incoming)} incoming relation(s) from: {', '.join(sources)}. "
            "Delete those entities with delete_entity first, or their relations with delete_relation, then retry."
        )
    orphaned = _orphaned_neighbors_if_entities_deleted(connection, entity_ids)
    if orphaned:
        raise ValueError(
            f"Cannot delete '{name}': it would orphan non-structural "
            f"entit{'y' if len(orphaned) == 1 else 'ies'}: {', '.join(orphaned)}. "
            "Relate them elsewhere with create_relations, delete them with delete_entity first, "
            "or pass them in also to delete them in the same step, then retry."
        )
