"""Memory gates: liveness, blocking, scope and write checks."""

from __future__ import annotations

from pathlib import Path

from cline_hooks.core.parameters import FileEditParameters, ReadParameters
from cline_hooks.core.plugin import HookResult
from cline_hooks.core.vocabulary import (
    FILE_READ_TOOLS,
    SHELL_TOOLS,
)

from mcp_memory.config import (
    get_memory_url,
    is_server_reachable,
)
from mcp_memory.hooks.memory_args import (
    extract_memory_project as _extract_memory_project,
    parse_mcp_arguments as _parse_mcp_arguments,
)
import mcp_memory.hooks.plugin as _plugin
from mcp_memory.hooks.plugin_parts.constants import (
    _FOREIGN_PROJECT_FLAG,
    _FOREIGN_PROJECT_NOTE,
    _LIVENESS_TIMEOUT_SECONDS,
    _MEMORY_BLOCK_TEMPLATE,
    _MEMORY_SERVER_DOWN_NOTE,
    _WROTE_TASK,
)
from mcp_memory.hooks.plugin_parts.notes import _SCOPE_MISMATCH_WARNING, _redundant_label_note, _workspace_project
from mcp_memory.hooks.plugin_parts.tool_kinds import _is_file_edit, _resolve_memory_tool, _writes_task
from mcp_memory.hooks.recall import (
    recall,
)
from mcp_memory.hooks.scope import (
    batch_missing_entity_message,
    entity_exists,
    projects_linked,
)
from mcp_memory.hooks.tracker import (
    get_scope,
    has_flag,
    mark_flag,
    set_scope,
)
from mcp_memory.web import api_client


def _is_memory_server_reachable() -> bool:
    """Return True if a process is accepting connections on the memory server's host:port."""
    return is_server_reachable(_LIVENESS_TIMEOUT_SECONDS)


def _server_runs_heavy_dreams() -> bool:
    """Return True if the server runs heavy dreams, using the configured setting when it cannot be reached."""
    try:
        return bool(api_client.call("dream-heavy", timeout=_LIVENESS_TIMEOUT_SECONDS))
    except api_client.ApiError:
        return _plugin.get_dream_heavy_enabled()


def _check_block(task_id: str, project_scope: str) -> HookResult | None:
    """Return a block result if the task has exceeded the memory update threshold."""
    if not _plugin.should_block(task_id):
        return None
    if not _plugin._is_memory_server_reachable():  # ruff: ignore[private-member-access]
        return HookResult(notes=[_MEMORY_SERVER_DOWN_NOTE.format(url=get_memory_url())])
    return HookResult(block=_MEMORY_BLOCK_TEMPLATE.format(project=project_scope))


def _task_scope(task_id: str, workspace_roots: list[str]) -> str:
    """Return the task's project scope, deriving and persisting it from workspace roots when unset."""
    scope = get_scope(task_id)
    if scope is not None:
        return scope
    if detected := _workspace_project(workspace_roots):
        set_scope(task_id, detected)
    return detected or "unknown"


def _parameter_path(tool_name: str, parameters: dict[str, object]) -> str:
    """Return the file or working directory path a tool call carries, or an empty string."""
    if _is_file_edit(tool_name):
        return FileEditParameters.build(parameters).path
    if tool_name in FILE_READ_TOOLS:
        return ReadParameters.build(parameters).path
    if tool_name in SHELL_TOOLS:
        return str(parameters.get("working_dir", "") or parameters.get("cwd", ""))
    return ""


def _record_scope_from_parameters(task_id: str, tool: str, params: dict[str, object], roots: list[str]) -> None:
    """Persist the task's project scope from a tool call's path inside the workspace roots, or any path without them."""
    path_str = _parameter_path(tool, params)
    path = (Path(roots[0] if roots else ".") / path_str).resolve()
    in_roots = not roots or (_workspace_project(roots) and any(path.is_relative_to(Path(r).resolve()) for r in roots))
    if path_str and in_roots and (detected := _plugin.resolve_project_for_path(str(path))):
        set_scope(task_id, detected)


def _foreign_project_note(
    task_id: str, project_scope: str, tool_name: str, parameters: dict[str, object]
) -> HookResult | None:
    """Note, once per task and project, that a tool call's path belongs to another registered project."""
    path_str = _parameter_path(tool_name, parameters)
    detected = _plugin.resolve_project_for_path(path_str) if path_str else None
    flag = f"{_FOREIGN_PROJECT_FLAG}:{detected}"
    if detected is None or detected == project_scope or has_flag(task_id, flag):
        return None
    mark_flag(task_id, flag, per_session=True)
    return HookResult(notes=[_FOREIGN_PROJECT_NOTE.format(path=path_str, project=detected)])


def _check_memory_scope(
    task_id: str,
    project_scope: str,
    tool_name: str,
    parameters: dict[str, object],
) -> HookResult | None:
    """Block the first memory write to each wrong project scope, and let its repeat through."""
    target = _extract_memory_project(tool_name, parameters)
    if (
        not target
        or target == "global"
        or project_scope in {"unknown", target}
        or _plugin.has_scope_blocked(task_id, target)
    ):
        return None
    if (
        _resolve_memory_tool(tool_name, parameters) == "add_observations"
        and entity_exists(
            target, str(_parse_mcp_arguments(tool_name, parameters).get("entityName", "")), _LIVENESS_TIMEOUT_SECONDS
        )
    ) or projects_linked(project_scope, target, _LIVENESS_TIMEOUT_SECONDS):
        return None
    _plugin.mark_scope_blocked(task_id, target)
    return HookResult(block=_SCOPE_MISMATCH_WARNING.format(target=target, detected=project_scope))


def _check_missing_entity(tool_name: str, parameters: dict[str, object]) -> HookResult | None:
    """Block an add_observations call for an entity the project lacks, naming the closest existing names."""
    if _resolve_memory_tool(tool_name, parameters) != "add_observations":
        return None
    target = _extract_memory_project(tool_name, parameters)
    if not target:
        return None
    arguments = _parse_mcp_arguments(tool_name, parameters)
    message = batch_missing_entity_message(target, arguments, _LIVENESS_TIMEOUT_SECONDS)
    if message is None:
        return None
    return HookResult(block=f"{message} To add a new entity, call create_entities instead.")


def _check_memory_write(
    task_id: str,
    project_scope: str,
    tool_name: str,
    parameters: dict[str, object],
) -> HookResult | None:
    """Combine the wrong-scope check with the redundant-date-prefix nudge."""
    result = _check_memory_scope(task_id, project_scope, tool_name, parameters) or _check_missing_entity(
        tool_name, parameters
    )
    note = _redundant_label_note(tool_name, parameters)
    if note is None:
        return result
    if result is None:
        return HookResult(notes=[note])
    result.notes.append(note)
    return result


def _with_recalled(result: HookResult | None, event: dict[str, object], kind: str) -> HookResult | None:
    """Add the observations that this trigger kind recalls for the event to a hook result as a note."""
    recalled = recall(str(event.get("task_id", "")), event, kind)
    if not recalled:
        return result
    result = result or HookResult()
    result.notes.append(recalled)
    return result


def _record_memory_write(task_id: str, scope: str, tool_name: str, parameters: dict[str, object]) -> None:
    """Reset the reminder counter after a successful memory write, flagging a task write."""
    if _writes_task(scope, tool_name, parameters):
        mark_flag(task_id, _WROTE_TASK, per_session=True)
    _plugin.reset(task_id)
    _plugin.record_write()
