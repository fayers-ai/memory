"""Tool-name, agent-type and tool-result helpers for the memory plugin."""

from __future__ import annotations

import ast
import itertools
import json
from pathlib import Path
import re
import shlex
from typing import TYPE_CHECKING

from cline_hooks.core.parameters import FileEditParameters, ShellParameters
from cline_hooks.core.plugin import HookResult, is_subagent
from cline_hooks.core.vocabulary import (
    AGENT_SPAWN_TOOLS,
    FILE_EDIT_TOOLS,
    PLAN_EXIT_TOOLS,
    SHELL_TOOLS,
)

from mcp_memory.config import (
    load_settings,
)
from mcp_memory.hooks.memory_args import (
    parse_mcp_arguments as _parse_mcp_arguments,
)
from mcp_memory.hooks.plugin_parts.constants import (
    _DEFAULT_READ_ONLY_AGENT_TYPES,
    _DEFAULT_WRAPPER_TOOLS,
    _ENTITY_NAME_KEYS,
    _MEMORY_READ_TOOL_NAMES,
    _MEMORY_WRITE_TOOL_NAMES,
    _NON_FORK_SPAWN_KEYS,
    _RESULT_WRAPPER_KEYS,
    _SPAWNED_AGENT_KEYS,
    _UNCOUNTED_TOOLS,
)
from mcp_memory.hooks.tracker import (
    claim_edit_path,
)
from mcp_memory.hooks.wrapper_write import wrapped_write_tool
from mcp_memory.search.tool_names import APPEND_TOOLS
from mcp_memory.usage import nudge_count

if TYPE_CHECKING:
    from mcp_memory.usage.nudge_count import NudgeKind


def _blocks_subagent_write(kwargs: dict[str, object], tool: str, tool_name: str, parameters: dict[str, object]) -> bool:
    """Return True if a subagent runs a write other than a trigger-free append while subagent writes are blocked."""
    return (
        tool in _MEMORY_WRITE_TOOL_NAMES
        and (tool not in APPEND_TOOLS or bool(_parse_mcp_arguments(tool_name, parameters).get("triggers")))
        and is_subagent(kwargs)
        and not load_settings().allow_subagent_writes
    )


def _read_only_agent_types() -> frozenset[str]:
    """Return the agent types exempt from the memory gate, including configured extras."""
    return _DEFAULT_READ_ONLY_AGENT_TYPES | set(load_settings().tools.readonly_agents)


def _is_exempt_agent(agent_type: str) -> bool:
    """Return True if a read-only subagent type is exempt from the memory gate."""
    return bool(agent_type) and agent_type in _read_only_agent_types()


def _is_wide_work(task_id: str, tool_name: str, parameters: dict[str, object]) -> bool:
    """Return True if the call commits, presents a plan, delegates work or edits a second file."""
    if tool_name in AGENT_SPAWN_TOOLS:
        if "task" in parameters and not any(key in parameters for key in _NON_FORK_SPAWN_KEYS):
            role = parameters.get("role") or ("writer" if "from" in parameters else None)
            return isinstance(role, str) and role in {"writer", "team"}
        return not any(_is_exempt_agent(str(parameters.get(key, ""))) for key in _SPAWNED_AGENT_KEYS)
    if tool_name in SHELL_TOOLS:
        return _runs_git_commit(ShellParameters.build(parameters).command)
    if _is_file_edit(tool_name):
        return not claim_edit_path(task_id, FileEditParameters.build(parameters).path)
    return tool_name in PLAN_EXIT_TOOLS


def _writes_task(project_scope: str, tool_name: str, parameters: dict[str, object]) -> bool:
    """Return True if a memory write fills in a `task/` entity in the work's project."""
    args = _parse_mcp_arguments(tool_name, parameters)
    name = _resolve_memory_tool(tool_name, parameters)
    entities = args.get("entities") if name == "create_entities" else None
    names = (
        [entity.get("name") for entity in entities if isinstance(entity, dict)]
        if isinstance(entities, list)
        else [args.get(_ENTITY_NAME_KEYS.get(name, ""))]
    )
    project_matches = project_scope in {"unknown", str(args.get("project", ""))}
    return project_matches and any(str(entity).startswith("task/") for entity in names)


def _is_wrapper_tool(tool_name: str) -> bool:
    """Return True if a tool call only wraps inner tool calls, which are gated separately."""
    return _extract_mcp_suffix(tool_name) in _DEFAULT_WRAPPER_TOOLS | set(load_settings().tools.wrapper)


def _is_bookkeeping_tool(tool_name: str) -> bool:
    """Return True if a tool only does harness bookkeeping and is not counted toward the gate."""
    return _extract_mcp_suffix(tool_name) in _UNCOUNTED_TOOLS | set(load_settings().tools.uncounted)


def _is_uncounted_call(tool_name: str, parameters: dict[str, object], kwargs: dict[str, object]) -> bool:
    """Return True if a call is made inside a wrapper tool, or is a wrapper call running a memory write."""
    return bool(kwargs.get("parent_tool_call_id")) or (
        _is_wrapper_tool(tool_name) and bool(wrapped_write_tool(parameters))
    )


def _file_edit_tool_names() -> frozenset[str]:
    """Return file-edit tool names, including configured extras."""
    return FILE_EDIT_TOOLS | set(load_settings().tools.edit)


def _is_file_edit(tool_name: str) -> bool:
    """Return True if a tool call is a reduced-weight file-edit operation."""
    return _extract_mcp_suffix(tool_name) in _file_edit_tool_names()


def _counted_nudge(kind: NudgeKind, note: str) -> HookResult:
    """Return a result carrying a reminder note, and count it as shown."""
    nudge_count.record(kind)
    return HookResult(notes=[note])


def _extract_mcp_suffix(tool_name: str) -> str:
    """Extract the bare tool name from a prefixed MCP tool call."""
    if "__" in tool_name:
        return tool_name.rsplit("__", 1)[-1]
    return tool_name


def _resolve_memory_tool(tool_name: str, parameters: dict[str, object]) -> str:
    """Return the bare memory tool name for a native or use_mcp_tool call."""
    if tool_name == "use_mcp_tool":
        return str(parameters.get("tool_name", ""))
    return _extract_mcp_suffix(tool_name)


def _parse_result_text(text: str) -> object:
    """Parse a result string as JSON, or as the Python literal a frontend's str() of a list or dict produces."""
    for parse in (json.loads, ast.literal_eval):
        try:
            return parse(text)
        except (ValueError, SyntaxError):
            continue
    return text


def _carries_error(value: object) -> bool:
    """Return True when a memory tool result, in any frontend's wrapping, reports a failure.

    Unwrapped plain text is a failure message. A wrapper's own `isError` flag decides for its content.
    """
    if isinstance(value, str):
        parsed = _parse_result_text(value)
        return isinstance(parsed, str) or _carries_error(parsed)
    if isinstance(value, list):
        return any(_carries_error(item) for item in value)
    if not isinstance(value, dict):
        return False
    if "error" in value:
        return True
    if "isError" in value:
        return bool(value["isError"])
    return any(_carries_error(value[key]) for key in _RESULT_WRAPPER_KEYS if key in value)


def _is_error_result(tool_result: object) -> bool:
    """Return True when a memory tool result reports a failure."""
    return isinstance(tool_result, str) and bool(tool_result.strip()) and _carries_error(tool_result)


def _is_memory_write(tool_name: str, parameters: dict[str, object]) -> bool:
    """Check if a tool call is a memory write operation."""
    return _resolve_memory_tool(tool_name, parameters) in _MEMORY_WRITE_TOOL_NAMES


def _is_memory_read(tool_name: str, parameters: dict[str, object]) -> bool:
    """Check if a tool call is a read-only memory operation."""
    return _resolve_memory_tool(tool_name, parameters) in _MEMORY_READ_TOOL_NAMES


def _str_list(value: object) -> list[str]:
    """Coerce an object to a list of strings."""
    if isinstance(value, list):
        return [str(v) for v in value]
    return []


def _str_dict(value: object) -> dict[str, object]:
    """Coerce an object to a string-keyed dict."""
    if isinstance(value, dict):
        return value
    return {}


_SHELL_OPERATORS = ";&|()\n"
_GIT_VALUE_OPTIONS = frozenset({"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"})
_ENV_ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=")
_GIT_COMMIT = re.compile(r"(?:^|[;&|(\n])\s*git\b[^;&|\n]*?\scommit\b")


def _git_subcommand(words: list[str]) -> str:
    """Return the subcommand of a `git` command's words, or "" for any other command."""
    words = list(itertools.dropwhile(_ENV_ASSIGNMENT.match, words))
    if not words or Path(words[0]).name != "git":
        return ""
    rest = iter(words[1:])
    for word in rest:
        if not word.startswith("-"):
            return word
        if word in _GIT_VALUE_OPTIONS:
            next(rest, None)
    return ""


def _runs_git_commit(command: str) -> bool:
    """Return True if one of the shell command's simple commands is `git commit`."""
    lexer = shlex.shlex(command, posix=True, punctuation_chars=_SHELL_OPERATORS)
    lexer.whitespace = " \t\r"
    lexer.commenters = ""
    lexer.whitespace_split = True
    try:
        tokens = list(lexer)
    except ValueError:
        return _GIT_COMMIT.search(command) is not None
    words: list[str] = []
    for token in [*tokens, ";"]:
        if token.strip(_SHELL_OPERATORS):
            words.append(token)
        elif _git_subcommand(words) == "commit":
            return True
        else:
            words = []
    return False
