"""Audit checks on project names: junk names, near-duplicate names and repo tasks filed in global."""

from __future__ import annotations

from difflib import SequenceMatcher
from itertools import combinations
import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from mcp_memory.storage import Storage

_PROJECT_NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]+")
_SIMILAR_PROJECT_RATIO = 0.9
_MIN_SIMILAR_LENGTH = 5
_MIN_REPO_NAME_LENGTH = 3
_GLOBAL_TASK_SQL = (
    "SELECT e.name, GROUP_CONCAT(o.content, ' ') AS text FROM entities e "
    "JOIN entity_types et ON e.entity_type_id = et.id "
    "JOIN projects p ON e.project_id = p.id "
    "LEFT JOIN observations o ON o.entity_id = e.id AND o.deleted_at IS NULL "
    "WHERE p.name = 'global' AND et.name = 'task' AND e.deleted_at IS NULL GROUP BY e.id ORDER BY e.name"
)


def _canonical_project(name: str) -> str:
    return re.sub(r"[-_. ]", "", name.lower())


def _similar_projects(names: list[str], project: str | None) -> list[list[str]]:
    pairs = []
    for first, second in combinations(sorted(names), 2):
        if project is not None and project not in {first, second}:
            continue
        one, two = _canonical_project(first), _canonical_project(second)
        if one == two or (
            min(len(one), len(two)) >= _MIN_SIMILAR_LENGTH
            and SequenceMatcher(None, one, two).ratio() >= _SIMILAR_PROJECT_RATIO
        ):
            pairs.append([first, second])
    return pairs


def _global_repo_tasks(db: Storage, names: list[str]) -> list[dict[str, str]]:
    """Global tasks whose name or text mentions exactly one other project by name."""
    patterns = {
        name: re.compile(rf"(?<![\w-]){re.escape(name.lower())}(?![\w-])")
        for name in names
        if name != "global" and len(name) >= _MIN_REPO_NAME_LENGTH and _PROJECT_NAME_RE.fullmatch(name)
    }
    found = []
    for row in db.connection.query_all(_GLOBAL_TASK_SQL):
        text = f"{row['name']} {row['text'] or ''}".lower()
        hits = [name for name, pattern in patterns.items() if pattern.search(text)]
        if len(hits) == 1:
            found.append({"name": row["name"], "project": "global", "candidate": hits[0]})
    return found


def scan_project_names(db: Storage, names: list[str], project: str | None) -> dict[str, object]:
    """Report junk project names, near-duplicate name pairs and global tasks that belong to one repo."""
    return {
        "junk_projects": sorted(
            n for n in names if n != "global" and not _PROJECT_NAME_RE.fullmatch(n) and project in {None, n}
        ),
        "similar_projects": _similar_projects(names, project),
        "global_repo_tasks": _global_repo_tasks(db, names) if project in {None, "global"} else [],
    }
