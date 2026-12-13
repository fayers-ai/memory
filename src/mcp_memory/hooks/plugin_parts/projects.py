"""Project resolution from paths and workspace roots."""

from __future__ import annotations

from pathlib import Path

from cline_hooks.core.plugin import collect_contributions, hookspec

from mcp_memory.config import (
    get_workspace_markers,
)
import mcp_memory.hooks.plugin as _plugin
from mcp_memory.hooks.plugin_parts.constants import _LIVENESS_TIMEOUT_SECONDS
from mcp_memory.hooks.scope import (
    find_git_root,
    main_checkout,
)
from mcp_memory.util.path_resolver import match_project_for_path
from mcp_memory.web import api_client


def _find_project_from_path(file_path: str) -> str | None:
    """Derive a project name from a path's git root, or its main checkout's for a linked worktree."""
    if (root := find_git_root(file_path)) is None:
        return None
    if main := main_checkout(root):
        return _plugin.resolve_project_for_path(str(main)) or main.name
    return root.name


def _resolve_anchor(path: str) -> tuple[Path, str] | None:
    """Return the (anchor, candidate name) to register for a path, or None.

    The candidate name is the package's own repository-root folder name. The anchor
    is the path to register: normally the repository root, but when a configured
    workspace-marker directory (see config.get_workspace_markers) sits above the
    repository root, the anchor is that outer workspace root instead, so every
    sibling package under it resolves to one project scope. Markers come from the
    environment and from plugins implementing MemorySpec.memory_workspace_markers.
    """
    git_root = find_git_root(path)
    if git_root is None:
        return None
    git_root = main_checkout(git_root) or git_root
    anchor = git_root
    markers = set(get_workspace_markers()).union(*collect_contributions(MemorySpec.memory_workspace_markers, frozenset))
    if markers:
        current = git_root.parent
        while current != current.parent:
            if any((current / marker).exists() for marker in markers):
                anchor = current
                break
            current = current.parent
    return anchor, git_root.name


def _registration_target(workspace_roots: list[str]) -> tuple[Path, str] | None:
    """Return the (anchor, candidate name) eligible for auto-registration, or None.

    None means no registration should happen: no workspace, the path is already mapped
    (never clobber), no repository root was found, or the anchor is the home directory.
    """
    if not workspace_roots:
        return None
    cwd = workspace_roots[0]
    if _plugin.resolve_project_for_path(cwd) is not None:
        return None
    resolved = _resolve_anchor(cwd)
    if resolved is None or resolved[0] == Path.home().resolve() or _plugin.resolve_project_for_path(str(resolved[0])):
        return None
    return resolved


def resolve_project_for_path(path: str) -> str | None:
    """Resolve a path to its project through the server, or None when the server cannot answer."""
    try:
        paths = api_client.call("project-paths", timeout=_LIVENESS_TIMEOUT_SECONDS)
    except api_client.ApiError:
        return None
    return match_project_for_path(path, [(name, registered) for name, group in paths.items() for registered in group])


def _resolve_project(path: str) -> str | None:
    """Resolve a path to a project, preferring registered paths over .git detection."""
    return _plugin.resolve_project_for_path(path) or _find_project_from_path(path)


class MemorySpec:
    """Extension points that MemoryPlugin publishes to other plugins."""

    @hookspec
    def memory_workspace_markers(self) -> frozenset[str]:
        """Return directory names that mark a multi-package workspace root.

        Returns:
            Names of directories whose presence above a repository root makes that directory the workspace anchor.
        """
        raise NotImplementedError
