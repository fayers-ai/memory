"""Reads of the links an entity has."""

from __future__ import annotations

from typing import TYPE_CHECKING

from mcp_memory.models import LinkRef

if TYPE_CHECKING:
    from mcp_memory.storage.connection import Connection


def entity_links(connection: Connection, entity_id: int) -> list[LinkRef]:
    """Return an entity's links as `{"kind", "ref"}` dicts in the order they were added."""
    rows = connection.query_all("SELECT kind, ref FROM entity_links WHERE entity_id = ? ORDER BY rowid", (entity_id,))
    return [LinkRef(kind=row["kind"], ref=row["ref"]) for row in rows]


def link_count(connection: Connection, entity_id: int) -> int:
    """Return how many links an entity links to."""
    row = connection.query_one("SELECT COUNT(*) AS n FROM entity_links WHERE entity_id = ?", (entity_id,))
    assert row is not None
    return int(row["n"])
