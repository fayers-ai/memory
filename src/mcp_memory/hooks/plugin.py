"""Memory plugin for cline-hooks - provides memory tracking behaviour."""

from __future__ import annotations

from collections.abc import Callable

from cline_hooks.core.plugin import HookResult, HooksPlugin, hookimpl, is_subagent
from cline_hooks.core.protocol import get_protocol
from cline_hooks.core.vocabulary import (
    CanonicalHook,
)
from cline_hooks.plugins.startup_blocks import StartupBlock

from mcp_memory.config import (
    get_dream_heavy_enabled as get_dream_heavy_enabled,
    get_surface_call_note_enabled,
)
from mcp_memory.hooks.memory_args import parse_mcp_arguments as _parse_mcp_arguments  # ruff: ignore[unused-import]
from mcp_memory.hooks.plugin_parts.constants import (
    _AUTO_REGISTER_UNKNOWN_NOTE as _AUTO_REGISTER_UNKNOWN_NOTE,
    _AUTO_REGISTERED_NOTE as _AUTO_REGISTERED_NOTE,
    _EDIT_TOOL_WEIGHT as _EDIT_TOOL_WEIGHT,
    _FRUSTRATION_NUDGE_TEMPLATE as _FRUSTRATION_NUDGE_TEMPLATE,
    _HEAVY_DREAM_NUDGE as _HEAVY_DREAM_NUDGE,
    _LIVENESS_TIMEOUT_SECONDS as _LIVENESS_TIMEOUT_SECONDS,
    _MEMORY_COMPACT_WARNING as _MEMORY_COMPACT_WARNING,
    _MEMORY_COMPLETION_REMINDER as _MEMORY_COMPLETION_REMINDER,
    _MEMORY_READ_TOOL_NAMES as _MEMORY_READ_TOOL_NAMES,
    _MEMORY_REMINDER_TEMPLATE as _MEMORY_REMINDER_TEMPLATE,
    _MEMORY_WRITE_TOOL_NAMES as _MEMORY_WRITE_TOOL_NAMES,
    _STOP_BLOCKED as _STOP_BLOCKED,
    _SUBAGENT_WRITE_BLOCK as _SUBAGENT_WRITE_BLOCK,
    _TASKS_REQUIRED_BLOCK as _TASKS_REQUIRED_BLOCK,
    _WIDE_WORK as _WIDE_WORK,
    _WROTE_TASK as _WROTE_TASK,
)
from mcp_memory.hooks.plugin_parts.frustration import (
    _FRUSTRATION_SIGNALS as _FRUSTRATION_SIGNALS,
    ENABLE_FRUSTRATION_CHECK as ENABLE_FRUSTRATION_CHECK,
    ENABLE_PROFANITY_CHECK as ENABLE_PROFANITY_CHECK,
    _frustration_tier as _frustration_tier,
    _has_repeated_punct as _has_repeated_punct,
    _is_caps_shouting as _is_caps_shouting,
)
from mcp_memory.hooks.plugin_parts.gates import (
    _check_block as _check_block,
    _check_memory_scope as _check_memory_scope,
    _check_memory_write as _check_memory_write,
    _foreign_project_note as _foreign_project_note,
    _is_memory_server_reachable as _is_memory_server_reachable,
    _record_memory_write as _record_memory_write,
    _record_scope_from_parameters as _record_scope_from_parameters,
    _server_runs_heavy_dreams as _server_runs_heavy_dreams,
    _task_scope as _task_scope,
    _with_recalled as _with_recalled,
)
from mcp_memory.hooks.plugin_parts.notes import (
    _REDUNDANT_LABEL_WARNING as _REDUNDANT_LABEL_WARNING,
    _build_task_start_context as _build_task_start_context,
    _recent_memory as _recent_memory,
    _resolved_project_set as _resolved_project_set,
    _workspace_entity_note as _workspace_entity_note,
    _workspace_project as _workspace_project,
)
from mcp_memory.hooks.plugin_parts.projects import (
    MemorySpec as MemorySpec,
    _find_project_from_path as _find_project_from_path,
    _registration_target as _registration_target,
    _resolve_anchor as _resolve_anchor,
    resolve_project_for_path as resolve_project_for_path,
)
from mcp_memory.hooks.plugin_parts.tool_kinds import (
    _blocks_subagent_write as _blocks_subagent_write,
    _counted_nudge as _counted_nudge,
    _is_bookkeeping_tool as _is_bookkeeping_tool,
    _is_error_result as _is_error_result,
    _is_exempt_agent as _is_exempt_agent,
    _is_file_edit as _is_file_edit,
    _is_memory_read as _is_memory_read,
    _is_memory_write as _is_memory_write,
    _is_uncounted_call as _is_uncounted_call,
    _is_wide_work as _is_wide_work,
    _is_wrapper_tool as _is_wrapper_tool,
    _resolve_memory_tool as _resolve_memory_tool,
    _str_dict as _str_dict,
    _str_list as _str_list,
)
from mcp_memory.hooks.recall import (
    MAX_SURFACED,
    action_text,
    observation_hashes,
    recall,
    surface_matches,
    surface_note,
)
from mcp_memory.hooks.review_tracker import (
    record_write as record_write,
    reset as reset_review,
    should_nudge,
)
from mcp_memory.hooks.tracker import (
    begin_prompt,
    clear,
    get_window,
    has_edited,
    has_flag,
    has_scope_blocked as has_scope_blocked,
    increment,
    mark_edited,
    mark_flag,
    mark_scope_blocked as mark_scope_blocked,
    reset as reset,
    reset_work,
    set_scope,
    should_block as should_block,
    should_warn,
    take_surfaced,
    tick_turn,
)
from mcp_memory.hooks.wrapper_write import memory_write_call
from mcp_memory.search.tool_names import DEDUPED_READ_TOOLS
from mcp_memory.usage import nudge_count
from mcp_memory.usage.nudge_count import NudgeKind
from mcp_memory.web import api_client


class MemoryPlugin(HooksPlugin):
    """Plugin that provides memory tracking for the hook system."""

    hookspecs = MemorySpec

    def __init__(self) -> None:
        self._handlers: dict[str, Callable[..., HookResult | None]] = {
            "TaskStart": self._on_task_start,
            "TaskCancel": self._on_task_end,
            "TaskComplete": self._on_task_end,
            "TaskResume": self._on_task_resume,
            "PreToolUse": self._on_pre_tool_use,
            "PreMcpToolUse": self._on_pre_mcp_tool_use,
            "PostToolUse": self._on_post_tool_use,
            "UserPromptSubmit": self._on_user_prompt_submit,
            "AttemptCompletion": lambda **_: _counted_nudge(NudgeKind.COMPLETION, _MEMORY_COMPLETION_REMINDER),
            "Stop": self._on_stop,
            "PreCompact": lambda **_: _counted_nudge(NudgeKind.COMPACT, _MEMORY_COMPACT_WARNING),
        }

    @hookimpl(optionalhook=True)
    def startup_blocks(self, workspace_roots: list[str]) -> list[StartupBlock]:
        """Return the recent-memory block for the workspace's project, or none without a workspace."""
        if not (repo := _workspace_project(workspace_roots)):
            return []
        return [
            StartupBlock(
                title="recent memory",
                replaces=(
                    f"call read_graph on `global` and `{repo}` and get_entity_with_relations on `project/{repo}`"
                ),
                body=lambda left: _recent_memory(repo, left),
                order=20,
            )
        ]

    def on_hook(self, hook_name: str, **kwargs: object) -> HookResult | None:
        """Handle hook events for memory tracking."""
        handler = self._handlers.get(hook_name)
        if handler is None:
            return None
        return handler(**kwargs)

    def _on_task_start(self, **kwargs: object) -> HookResult:
        task_id = str(kwargs.get("task_id", ""))
        workspace_roots = _str_list(kwargs.get("workspace_roots", []))
        clear(task_id, keep_seen=kwargs.get("source") == "resume")
        auto_note = self._maybe_auto_register(workspace_roots)
        if project := _workspace_project(workspace_roots):
            set_scope(task_id, project)
        notes = _build_task_start_context(workspace_roots)
        if auto_note:
            notes.append(auto_note)
        return HookResult(notes=notes)

    def _maybe_auto_register(self, workspace_roots: list[str]) -> str | None:
        """Self-heal the workspace-to-project mapping, returning a note or None.

        Best-effort and non-destructive: registers the workspace only when its project
        can be identified safely (see _safe_project) and never overwrites an existing
        mapping or the home directory. A server failure is swallowed so task start is
        never broken. Returns None when a path is registered silently or nothing is done,
        and a guidance note when the workspace maps to no identifiable project.
        """
        target = _registration_target(workspace_roots)
        if target is None:
            return None
        anchor, basename = target
        try:
            args = {"anchor": str(anchor), "basename": basename}
            project = api_client.call("register-workspace", args, timeout=_LIVENESS_TIMEOUT_SECONDS)
        except api_client.ApiError:
            return None
        if project is None:
            return _AUTO_REGISTER_UNKNOWN_NOTE.format(anchor=anchor)
        return _AUTO_REGISTERED_NOTE.format(project=project, anchor=anchor)

    def _on_stop(self, **kwargs: object) -> HookResult | None:
        return _with_recalled(self._gate_stop(**kwargs), kwargs, "mention")

    def _gate_stop(self, **kwargs: object) -> HookResult | None:
        """Block finishing wide work once per user prompt, or per stop where no prompt hook runs, without a `task/`."""
        task_id = str(kwargs.get("task_id", ""))
        if (
            _is_exempt_agent(str(kwargs.get("agent_type", "")))
            or is_subagent(kwargs)
            or not has_flag(task_id, _WIDE_WORK)
            or any(has_flag(task_id, name) for name in (_WROTE_TASK, _STOP_BLOCKED))
            or not _is_memory_server_reachable()
        ):
            if CanonicalHook.USER_PROMPT_SUBMIT not in get_protocol().supported_hooks:
                reset_work(task_id, (_WIDE_WORK, _WROTE_TASK, _STOP_BLOCKED))
            return None
        mark_flag(task_id, _STOP_BLOCKED)
        return HookResult(block=_TASKS_REQUIRED_BLOCK)

    def _on_task_end(self, **kwargs: object) -> None:
        clear(str(kwargs.get("task_id", "")))

    def _on_task_resume(self, **kwargs: object) -> HookResult | None:
        workspace_roots = _str_list(kwargs.get("workspace_roots", []))
        note = _workspace_entity_note(workspace_roots)
        return HookResult(notes=[note]) if note else None

    def _on_user_prompt_submit(self, **kwargs: object) -> HookResult | None:
        """Start new work on a real message, name memories matching it, and nudge on a review backlog or frustration."""
        task_id = str(kwargs.get("task_id", ""))
        message = str(kwargs.get("message", ""))
        notes: list[str] = []
        scope = _task_scope(task_id, _str_list(kwargs.get("workspace_roots", [])))
        if message.strip():
            matches = surface_matches(message, [scope, "global"])
            work = (_WIDE_WORK, _WROTE_TASK, _STOP_BLOCKED)
            taken, fresh = begin_prompt(task_id, work, observation_hashes(matches), MAX_SURFACED)
            if surfaced := surface_note(matches, taken, fresh=fresh):
                notes.append(surfaced)
        if should_nudge() and not _server_runs_heavy_dreams():
            reset_review()
            nudge_count.record(NudgeKind.REVIEW)
            notes.append(_HEAVY_DREAM_NUDGE)
        frustration_note = self._frustration_note(message)
        if frustration_note:
            notes.append(frustration_note)
        return HookResult(notes=notes) if notes else None

    def _frustration_note(self, message: str) -> str | None:
        """Return a tier-scaled frustration nudge, or None when no signal fires."""
        if not ENABLE_FRUSTRATION_CHECK:
            return None
        hits = [(label, w) for detect, label, w in _FRUSTRATION_SIGNALS if detect(message)]
        if not hits:
            return None
        severity, vote = _frustration_tier(sum(w for _, w in hits))
        return _FRUSTRATION_NUDGE_TEMPLATE.format(
            severity=severity, signals=" + ".join(label for label, _ in hits), vote=vote
        )

    def _on_pre_tool_use(self, **kwargs: object) -> HookResult | None:
        tick_turn(str(kwargs.get("task_id", "")))
        recalled = recall(str(kwargs.get("task_id", "")), kwargs, "pattern")
        if recalled:
            return HookResult(block=recalled)
        result = _with_recalled(self._gate_tool_use(**kwargs), kwargs, "change")
        if result is not None and result.block:
            return result
        return self._with_surfaced(result, kwargs)

    def _with_surfaced(self, result: HookResult | None, kwargs: dict[str, object]) -> HookResult | None:
        """Add a note naming the memories that match what the call acts on, each shown once per task."""
        task_id = str(kwargs.get("task_id", ""))
        text = action_text(kwargs)
        if is_subagent(kwargs) or not text.strip() or not get_surface_call_note_enabled():
            return result
        scope = _task_scope(task_id, _str_list(kwargs.get("workspace_roots", [])))
        matches = surface_matches(text, [scope, "global"])
        taken, fresh = take_surfaced(task_id, observation_hashes(matches), MAX_SURFACED)
        if not (note := surface_note(matches, taken, fresh=fresh, brief=True)):
            return result
        result = result or HookResult()
        result.notes.append(note)
        return result

    def _gate_tool_use(self, **kwargs: object) -> HookResult | None:
        tool_name = str(kwargs.get("tool_name", ""))
        parameters = _str_dict(kwargs.get("parameters", {}))
        if _blocks_subagent_write(kwargs, _resolve_memory_tool(tool_name, parameters), tool_name, parameters):
            return HookResult(block=_SUBAGENT_WRITE_BLOCK)
        agent_type = str(kwargs.get("agent_type", ""))
        if _is_exempt_agent(agent_type):
            return None
        task_id = str(kwargs.get("task_id", ""))
        project_scope = _task_scope(task_id, _str_list(kwargs.get("workspace_roots", [])))
        if _is_memory_write(tool_name, parameters):
            return _check_memory_write(task_id, project_scope, tool_name, parameters)
        if _is_memory_read(tool_name, parameters) or _is_uncounted_call(tool_name, parameters, kwargs):
            return None
        if is_subagent(kwargs):
            return None
        return _check_block(task_id, project_scope) or _foreign_project_note(
            task_id, project_scope, tool_name, parameters
        )

    def _on_pre_mcp_tool_use(self, **kwargs: object) -> HookResult | None:
        result = self._gate_mcp_tool_use(**kwargs)
        if str(kwargs.get("mcp_tool_name", "")) not in DEDUPED_READ_TOOLS or (result is not None and result.block):
            return result
        task_id = str(kwargs.get("task_id", ""))
        result = result or HookResult()
        result.updated_input = {
            **_str_dict(kwargs.get("mcp_arguments")),
            "context_window_id": get_window(task_id),
            "context_turn": tick_turn(task_id, 0),
        }
        return result

    def _gate_mcp_tool_use(self, **kwargs: object) -> HookResult | None:
        mcp_tool_name = str(kwargs.get("mcp_tool_name", ""))
        if _blocks_subagent_write(
            kwargs, mcp_tool_name, "use_mcp_tool", {"arguments": kwargs.get("mcp_arguments", "{}")}
        ):
            return HookResult(block=_SUBAGENT_WRITE_BLOCK)
        agent_type = str(kwargs.get("agent_type", ""))
        if _is_exempt_agent(agent_type):
            return None
        task_id = str(kwargs.get("task_id", ""))
        project_scope = _task_scope(task_id, _str_list(kwargs.get("workspace_roots", [])))
        if mcp_tool_name in _MEMORY_WRITE_TOOL_NAMES:
            mcp_arguments = kwargs.get("mcp_arguments", "{}")
            params: dict[str, object] = {
                "tool_name": mcp_tool_name,
                "arguments": mcp_arguments,
            }
            return _check_memory_write(task_id, project_scope, "use_mcp_tool", params)
        if mcp_tool_name in _MEMORY_READ_TOOL_NAMES or kwargs.get("parent_tool_call_id"):
            return None
        if is_subagent(kwargs):
            return None
        return _check_block(task_id, project_scope)

    def _on_post_tool_use(self, **kwargs: object) -> HookResult | None:
        return _with_recalled(self._count_tool_use(**kwargs), kwargs, "path")

    def _count_tool_use(self, **kwargs: object) -> HookResult | None:
        agent_type = str(kwargs.get("agent_type", ""))
        if _is_exempt_agent(agent_type) or is_subagent(kwargs):
            return None
        task_id = str(kwargs.get("task_id", ""))
        tool_name = str(kwargs.get("tool_name", ""))
        parameters = _str_dict(kwargs.get("parameters", {}))
        workspace_roots = _str_list(kwargs.get("workspace_roots", []))
        _task_scope(task_id, workspace_roots)

        if _is_file_edit(tool_name):
            mark_edited(task_id)
        if _is_wide_work(task_id, tool_name, parameters):
            mark_flag(task_id, _WIDE_WORK, per_session=True)

        if write := memory_write_call(tool_name, parameters, _is_memory_write, _is_wrapper_tool):
            if not _is_error_result(kwargs.get("tool_result")):
                _record_memory_write(task_id, _task_scope(task_id, workspace_roots), *write)
            return None

        if (
            _is_memory_read(tool_name, parameters)
            or _is_bookkeeping_tool(tool_name)
            or _is_uncounted_call(tool_name, parameters, kwargs)
        ):
            return None

        if _is_file_edit(tool_name):
            increment(task_id, _EDIT_TOOL_WEIGHT)
        elif has_edited(task_id):
            increment(task_id)
        _record_scope_from_parameters(task_id, tool_name, parameters, workspace_roots)

        if should_warn(task_id):
            reminder = _MEMORY_REMINDER_TEMPLATE.format(
                project=_task_scope(task_id, workspace_roots),
            )
            return _counted_nudge(NudgeKind.REMINDER, reminder)

        return None
