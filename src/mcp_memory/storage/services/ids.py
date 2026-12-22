"""Interning helpers that map a name to its row id, creating the row if needed."""

from __future__ import annotations

import difflib
import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from mcp_memory.storage.connection import Connection


def _intern(connection: Connection, table: str, name: str) -> int:
    row = connection.query_one(f"SELECT id FROM {table} WHERE name = ?", (name,))
    if row is not None:
        return int(row["id"])
    connection.write(f"INSERT OR IGNORE INTO {table} (name) VALUES (?)", (name,))
    row = connection.query_one(f"SELECT id FROM {table} WHERE name = ?", (name,))
    assert row is not None
    return int(row["id"])


def get_or_create_project_id(connection: Connection, project: str) -> int:
    return _intern(connection, "projects", project)


def get_project_id(connection: Connection, project: str) -> int | None:
    """Return the project's row id, or None when the project does not exist."""
    row = connection.query_one("SELECT id FROM projects WHERE name = ?", (project,))
    return int(row["id"]) if row else None


def get_or_create_entity_type_id(connection: Connection, entity_type: str) -> int:
    return _intern(connection, "entity_types", entity_type)


def get_or_create_relation_type_id(connection: Connection, relation_type: str) -> int:
    return _intern(connection, "relation_types", relation_type)


def get_entity_id(connection: Connection, name: str, project_id: int, *, include_deleted: bool = False) -> int | None:
    sql = "SELECT id FROM entities WHERE name = ? AND project_id = ?"
    if not include_deleted:
        sql += " AND deleted_at IS NULL"
    row = connection.query_one(sql, (name, project_id))
    return int(row["id"]) if row else None


def get_entity_type_name(connection: Connection, entity_id: int) -> str:
    """Return the entity type name for an entity id."""
    row = connection.query_one(
        "SELECT et.name FROM entities e JOIN entity_types et ON e.entity_type_id = et.id WHERE e.id = ?",
        (entity_id,),
    )
    assert row is not None
    return str(row["name"])


_MAX_SUGGESTIONS = 3


def entity_not_found(
    connection: Connection,
    name: str,
    project: str,
    project_id: int,
    label: str = "Entity",
    *,
    deleted: bool = False,
) -> ValueError:
    """Build a not-found error naming up to three entities in the project closest to ``name``.

    Names that extend ``name`` as a path prefix (``name/...``) come first, then the closest by spelling.
    ``deleted`` suggests soft-deleted entities instead of live ones. A live lookup also points to search_nodes,
    and a soft-deleted ``name`` points to restore_entity.
    """
    if not deleted and connection.query_one(
        "SELECT 1 FROM entities WHERE project_id = ? AND name = ? AND deleted_at IS NOT NULL", (project_id, name)
    ):
        return ValueError(
            f"{label} '{name}' in project '{project}' is deleted, so it is not found. Restore it with "
            f"restore_entity(project='{project}', name='{name}'), since re-creating it purges its history"
        )
    state = "deleted_at IS NOT NULL" if deleted else "deleted_at IS NULL"
    suggestions = [
        str(row["name"])
        for row in connection.query_all(
            f"SELECT name FROM entities WHERE project_id = ? AND {state} AND name >= ? AND name < ? "
            "ORDER BY name LIMIT ?",
            (project_id, f"{name}/", f"{name}0", _MAX_SUGGESTIONS),
        )
    ]
    if len(suggestions) < _MAX_SUGGESTIONS:
        suggestions += _close_names(connection, name, project_id, state)
    suggestions = list(dict.fromkeys(suggestions))[:_MAX_SUGGESTIONS]
    message = f"{label} '{name}' not found in project '{project}'"
    if not deleted:
        message += exists_elsewhere_hint(connection, name, project_id, for_relation=label == "Target entity")
    search = "" if deleted else "run search_nodes (include_archived=true) with keywords from the name."
    if search and label == "Entity":
        search += " To make a new entity, use create_entities."
    if not deleted and label == "Target entity":
        ranked = _feature_keyword_matches(connection, name, project, project_id)
        if ranked:
            suggestions = [n for n in suggestions if n not in ranked]
            message += ". Features sharing a keyword with it: " + ", ".join(repr(n) for n in ranked)
    if not suggestions:
        return ValueError(f"{message}. {search.capitalize()}" if search else message)
    did_you_mean = f"{message}. Did you mean: {', '.join(repr(n) for n in suggestions)}?"
    return ValueError(f"{did_you_mean} Else {search}" if search else did_you_mean)


def near_duplicate_warning(connection: Connection, project: str, new_names: list[str]) -> dict[str, str]:
    """Return a non-blocking warning naming live entities whose names nearly match a new name."""
    project_id = get_project_id(connection, project)
    found = [
        f"'{name}' is close to {', '.join(repr(n) for n in similar)}"
        for name in new_names
        if project_id is not None and (similar := _near_duplicate_names(connection, name, project_id))
    ]
    return {"duplicateWarning": f"Created, but check for a duplicate: {'; '.join(found)}."} if found else {}


def _near_duplicate_names(connection: Connection, name: str, project_id: int) -> list[str]:
    return _close_names(connection, name, project_id, "deleted_at IS NULL", cutoff=0.9)


def _close_names(connection: Connection, name: str, project_id: int, state: str, cutoff: float = 0.6) -> list[str]:
    """Return up to three entity names in the given state that are close to ``name``, other than ``name`` itself."""
    names = [
        str(row["name"])
        for row in connection.query_all(
            f"SELECT name FROM entities WHERE project_id = ? AND {state} AND name != ?", (project_id, name)
        )
    ]
    return difflib.get_close_matches(name, names, n=_MAX_SUGGESTIONS, cutoff=cutoff)


def _words(text: str, skip: set[str]) -> set[str]:
    return {word for word in re.split(r"[^a-z0-9]+", text.lower()) if word and word not in skip}


def _feature_keyword_matches(connection: Connection, name: str, project: str, project_id: int) -> list[str]:
    """Return up to three of the project's features that share a keyword with a missing ``feature/`` name, best first.

    The words of the project name and the ``feature`` prefix are ignored, as every feature name holds them.
    """
    if not name.startswith("feature/"):
        return []
    skip = {"feature"} | _words(project, set())
    wanted = _words(name, skip)
    if not wanted:
        return []
    scored = []
    for row in connection.query_all(
        "SELECT name FROM entities WHERE project_id = ? AND deleted_at IS NULL AND name LIKE 'feature/%' ORDER BY name",
        (project_id,),
    ):
        feature = str(row["name"])
        shared = len(wanted & _words(feature, skip))
        if shared:
            scored.append((-shared, feature))
    return [feature for _, feature in sorted(scored)[:_MAX_SUGGESTIONS]]


def exists_elsewhere_hint(
    connection: Connection, name: str, project_id: int | None, *, for_relation: bool = False
) -> str:
    """Return a sentence naming the other projects that hold an entity called ``name``, or ''."""
    others = [
        str(row["name"])
        for row in connection.query_all(
            "SELECT p.name FROM entities e JOIN projects p ON p.id = e.project_id "
            "WHERE e.name = ? AND e.deleted_at IS NULL AND e.project_id IS NOT ? ORDER BY p.name LIMIT ?",
            (name, project_id, _MAX_SUGGESTIONS),
        )
    ]
    if not others:
        return ""
    where = ", ".join(repr(n) for n in others)
    return f". It exists in project {where}" + (": for a relation, set target_project to it" if for_relation else "")


def missing_entity_message(connection: Connection, name: str, project: str) -> str | None:
    """Return the not-found message with the closest names, or None when the entity or project exists."""
    project_id = get_project_id(connection, project)
    if project_id is None or get_entity_id(connection, name, project_id) is not None:
        return None
    return str(entity_not_found(connection, name, project, project_id))
