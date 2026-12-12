"""Git roots and entity checks the wrong-scope guard uses to name a path's project."""

from __future__ import annotations

from pathlib import Path

from mcp_memory.web import api_client


def find_git_root(file_path: str) -> Path | None:
    """Return the nearest ancestor directory containing a .git entry, or None.

    The home directory is never a repository root (it may hold a dotfiles repo).
    """
    current = Path(file_path).resolve()
    if current.is_file():
        current = current.parent
    home = Path.home().resolve()
    while current not in {current.parent, home}:
        if (current / ".git").exists():
            return current
        current = current.parent
    return None


def main_checkout(root: Path) -> Path | None:
    """Return the main checkout of a linked git worktree root, or None for any other root."""
    marker = root / ".git"
    if not marker.is_file():
        return None
    gitdir = (root / marker.read_text().removeprefix("gitdir:").strip()).resolve()
    return gitdir.parents[2] if gitdir.parent.name == "worktrees" else None


def entity_exists(project: str, name: str, timeout: float) -> bool:
    """Check through the server whether an entity exists in a project, False when it cannot answer."""
    try:
        return bool(api_client.call("entity-exists", {"project": project, "name": name}, timeout=timeout))
    except api_client.ApiError:
        return False


def missing_entity_message(project: str, name: str, timeout: float) -> str | None:
    """Ask the server why an entity is missing from a project, None when it exists or the server cannot answer."""
    try:
        message = api_client.call("entity-missing", {"project": project, "name": name}, timeout=timeout)
    except api_client.ApiError:
        return None
    return message if isinstance(message, str) else None


def batch_missing_entity_message(project: str, arguments: dict[str, object], timeout: float) -> str | None:
    """Check the top-level and each batch `entityName`, returning the first missing-entity message."""
    batch = arguments.get("observations")
    items = [arguments, *(batch if isinstance(batch, list) else [])]
    names = [str(item.get("entityName", "")) for item in items if isinstance(item, dict)]
    for name in dict.fromkeys(filter(None, names)):
        message = missing_entity_message(project, name, timeout)
        if message is not None:
            return message
    return None


def projects_linked(first: str, second: str, timeout: float) -> bool:
    """Check through the server whether a relation links two projects, False when it cannot answer."""
    try:
        return bool(api_client.call("projects-linked", {"first": first, "second": second}, timeout=timeout))
    except api_client.ApiError:
        return False
