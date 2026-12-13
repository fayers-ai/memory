"""Notes the memory plugin attaches to tool calls and task start."""

from __future__ import annotations

import contextlib
from pathlib import Path

from mcp_memory.hooks.memory_args import (
    parse_mcp_arguments as _parse_mcp_arguments,
)
from mcp_memory.hooks.plugin_parts.constants import _LIVENESS_TIMEOUT_SECONDS
from mcp_memory.hooks.plugin_parts.projects import _resolve_project
from mcp_memory.hooks.plugin_parts.tool_kinds import _resolve_memory_tool, _str_list
from mcp_memory.storage.pure.rows import strip_redundant_labels
from mcp_memory.web import api_client

_SCOPE_MISMATCH_WARNING = (
    "WRONG SCOPE: You are writing to `{target}` but the current"
    ' workspace project is `{detected}`. Use `project="{detected}"`'
    ' for project-specific data, or `project="global"` for'
    " cross-project knowledge. If the write to `{target}` is"
    " intentional, run the exact same call again to proceed."
)

_REDUNDANT_LABEL_WARNING = (
    "REDUNDANT LABEL: {count} observation(s) in this call start with a date, time or provenance label"
    " (first: `{example}`). The server records each observation's timestamp and provenance itself and strips"
    " this label on write, so it only wastes text. Drop the label and keep the fact."
)


_OBSERVATION_TEXT_TOOLS = frozenset({"create_entities", "add_observations", "edit_observation"})


def _observation_texts(tool_name: str, parameters: dict[str, object]) -> list[tuple[str, str]]:
    """Return the (text, provenance) pairs a memory write would store, or [] for other tools."""
    name = _resolve_memory_tool(tool_name, parameters)
    if name not in _OBSERVATION_TEXT_TOOLS:
        return []
    args = _parse_mcp_arguments(tool_name, parameters)
    provenance = str(args.get("provenance") or "")
    if name == "add_observations":
        return [(text, provenance) for text in _str_list(args.get("observations"))]
    if name == "edit_observation":
        new_text = args.get("newText")
        return [(new_text, provenance)] if isinstance(new_text, str) else []
    texts: list[tuple[str, str]] = []
    entities_raw = args.get("entities", [])
    entities: list[object] = entities_raw if isinstance(entities_raw, list) else []
    for entity in entities:
        if isinstance(entity, dict):
            entity_provenance = str(entity.get("provenance") or "")
            texts.extend((text, entity_provenance) for text in _str_list(entity.get("observations")))
    return texts


_REDUNDANT_LABEL_EXAMPLE_CHARS = 80


def _redundant_label_note(tool_name: str, parameters: dict[str, object]) -> str | None:
    """Return a nudge when observations carry a label the server would strip."""
    flagged = [
        text
        for text, provenance in _observation_texts(tool_name, parameters)
        if strip_redundant_labels(text, provenance)[1]
    ]
    if not flagged:
        return None
    example = flagged[0][:_REDUNDANT_LABEL_EXAMPLE_CHARS]
    if len(flagged[0]) > _REDUNDANT_LABEL_EXAMPLE_CHARS:
        example += "..."
    return _REDUNDANT_LABEL_WARNING.format(count=len(flagged), example=example)


def _workspace_project(workspace_roots: list[str]) -> str | None:
    """Return the first root that resolves to a project, else the first root's folder name, never the home folder."""
    if not workspace_roots:
        return None
    root = workspace_roots[0]
    return next(filter(None, map(_resolve_project, workspace_roots)), None) or (
        None if Path(root).resolve() == Path.home().resolve() else Path(root).name
    )


def _workspace_entity_note(workspace_roots: list[str]) -> str | None:
    """Return the project memory entity note for the first workspace root."""
    if (name := _workspace_project(workspace_roots)) is None:
        return None
    basename = Path(workspace_roots[0]).name
    note = f"The project memory entity for this workspace is `project/{name}`."
    if name != basename:
        note += f" (resolved from a registered path; folder is `{basename}`)"
    return note


def _resolved_project_set(workspace_roots: list[str]) -> list[str]:
    """Return [global, <repo-name>, *group siblings] for the current workspace.

    Group siblings come from the project_groups table (set via projects.set_groups),
    so distinct project scopes can be scanned together without a hardcoded name or
    a cross-scope relation (relations are hard-scoped to one project). A server failure
    degrades to [global, repo-name] rather than breaking task start.
    """
    projects = ["global"]
    if not (repo_name := _workspace_project(workspace_roots)):
        return projects
    projects.append(repo_name)
    with contextlib.suppress(api_client.ApiError):
        projects.extend(api_client.call("group-members", {"project": repo_name}, timeout=_LIVENESS_TIMEOUT_SECONDS))
    return projects


def _recent_memory(repo: str, left: int | None) -> str:
    """Return the server-rendered recent memory of `global` and the repo project, fitted to the characters left."""
    args = {"project": repo, "left": left}
    return str(api_client.call("recent-memory", args, timeout=_LIVENESS_TIMEOUT_SECONDS))


def _build_task_start_context(workspace_roots: list[str]) -> list[str]:
    """Build memory-related context notes for task start."""
    parts: list[str] = []
    note = _workspace_entity_note(workspace_roots)
    if note:
        parts.append(note)
    projects = _resolved_project_set(workspace_roots)
    project_list = ", ".join(f"`{project}`" for project in projects)
    parts.append(
        "Session-start guidance: follow the memory rule's Start section. "
        f"Scan for outstanding work across {project_list} only if the opening message asks about outstanding work, "
        "with `search_all_projects(query='task', entityType='task', status=['in-progress','planned'], "
        f"projects={projects})`. Drop the `projects` filter only if the user explicitly asks for the full picture."
    )
    return parts
