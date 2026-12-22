"""The newest entities of a project, one page at a time."""

from __future__ import annotations

import sqlite3
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from mcp_memory.models import EntityStatus
    from mcp_memory.storage.connection import Connection


def recent_rows(
    conn: Connection, project_id: int, status: EntityStatus | None, *, limit: int, offset: int
) -> tuple[list[sqlite3.Row], int]:
    """Return one page of a project's entity rows, newest created first, and how many entities match."""
    where = "WHERE e.project_id = ? AND e.deleted_at IS NULL"
    params: list[str | int] = [project_id]
    if status is not None:
        where += " AND e.status = ?"
        params.append(status)
    count = conn.query_one(f"SELECT COUNT(*) FROM entities e {where}", params)
    assert count is not None
    rows = conn.query_all(
        "SELECT e.id, e.name, et.name AS entity_type, e.status, e.created_at, e.updated_at, e.vote_score "
        "FROM entities e JOIN entity_types et ON e.entity_type_id = et.id "
        f"{where} ORDER BY e.created_at DESC LIMIT ? OFFSET ?",
        [*params, limit, offset],
    )
    return rows, count[0]
