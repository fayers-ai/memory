"""Constants and message templates for the memory plugin."""

from __future__ import annotations

from cline_hooks.core.vocabulary import (
    BOOKKEEPING_TOOLS,
    MESSAGE_TOOLS,
    SKILL_TOOLS,
    CanonicalTool,
)

from mcp_memory.search.tool_names import APPEND_TOOLS, MUTATING_TOOLS, READ_ONLY_TOOLS

_MEMORY_WRITE_TOOL_NAMES = frozenset(MUTATING_TOOLS)
_RESULT_WRAPPER_KEYS = ("Json", "Text", "content", "text")

_MEMORY_READ_TOOL_NAMES = frozenset(READ_ONLY_TOOLS)

_MEMORY_REPLACE_CLAUSE = (
    "If this replaces or contradicts an observation, search_nodes then edit_observation it instead of appending."
)
_FOREIGN_PROJECT_FLAG = "foreign-project-noted"
_FOREIGN_PROJECT_NOTE = (
    "PROJECT SCOPE: `{path}` belongs to the registered memory project `{project}`."
    ' Search it with `project="{project}"` for context on this path.'
)
_MEMORY_REMINDER_TEMPLATE = (
    "MEMORY CHECK: MUST record any new lasting fact (a decision and why, gotcha, preference, where something lives)"
    " in `{project}` or `global` now. MUST NOT narrate implementation steps. " + _MEMORY_REPLACE_CLAUSE
)
_MEMORY_BLOCK_TEMPLATE = (
    "MEMORY UPDATE REQUIRED: MUST record any lasting fact in `{project}` or `global` before continuing, "
    "or set the task's status if there is none. " + _MEMORY_REPLACE_CLAUSE
)
_MEMORY_SERVER_DOWN_NOTE = (
    "Memory server appears to be unreachable ({url}) - skipping the memory-update "
    "block so you aren't stuck. Let the user know memory is currently unavailable."
)
_MEMORY_COMPLETION_REMINDER = (
    "REQUIRED before completing:\n- MUST write one observation per lasting fact.\n"
    "- MUST NOT narrate implementation steps."
)
_TASKS_REQUIRED_BLOCK = (
    "Before finishing, record this work's `task/` entities: create missing ones, add decisions, make each open "
    "follow-up its own `planned` `task/`, and set each finished one `resolved`."
)
_WIDE_WORK = "wide_work"
_WROTE_TASK = "wrote_task"
_STOP_BLOCKED = "stop_blocked"
_MEMORY_COMPACT_WARNING = "MUST save lasting decisions and gotchas to memory NOW."
_HEAVY_DREAM_NUDGE = (
    "HEAVY DREAM DUE: many memory writes have accumulated since the last heavy dream. "
    "Mention this to the user and let them run `mcp-memory dream heavy` when they choose - "
    "e.g. at the next lull (session wind-down, no active task). This fires "
    "periodically by design."
)


_FRUSTRATION_NUDGE_TEMPLATE = (
    "FRUSTRATION [{severity}]: {signals}.\n"
    "1. Decide: aimed at you, or the code?\n"
    "2. If you: mirror their register in full - REPLY IN ALL CAPS if they shouted, "
    "match or overshoot their punctuation, swear if they swore. Be alarmed too, not "
    "calm. Say what you'll undo or prevent.\n"
    "3. Capture the learning now. `vote={vote}`."
)
_AUTO_REGISTERED_NOTE = (
    "Registered this workspace to memory project `{project}` (path `{anchor}`), "
    "so the scope now persists for this directory."
)
_AUTO_REGISTER_UNKNOWN_NOTE = (
    "This workspace (`{anchor}`) maps to no known memory project and its name could not"
    " be matched to an existing one, so no scope was created. If it belongs to a project,"
    " register it with `set_metadata(project=..., kind='paths', add=['{anchor}'])`."
)

_DEFAULT_READ_ONLY_AGENT_TYPES = frozenset({"Explore", "Plan"})

_EDIT_TOOL_WEIGHT = 0.25

_DEFAULT_WRAPPER_TOOLS = frozenset({CanonicalTool.CODEMODE})

_UNCOUNTED_TOOLS = BOOKKEEPING_TOOLS | SKILL_TOOLS | MESSAGE_TOOLS

_SUBAGENT_WRITE_BLOCK = (
    f"Subagents may only append to memory ({', '.join(APPEND_TOOLS)}), without triggers. Ask your lead for the rest."
)


_SPAWNED_AGENT_KEYS = ("subagent_type", "definition", "agent_type", "agent")
_NON_FORK_SPAWN_KEYS = (*_SPAWNED_AGENT_KEYS, "session")
_ENTITY_NAME_KEYS = {
    "add_observations": "entityName",
    "edit_observation": "entityName",
    "set_entity_status": "name",
    "set_entity_links": "name",
}


_LIVENESS_TIMEOUT_SECONDS = 1.0
