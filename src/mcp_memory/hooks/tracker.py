"""Memory tracker - counts tool calls per session and blocks when threshold is reached."""

from __future__ import annotations

import contextlib
from dataclasses import dataclass, field, fields
import hashlib
import json
import logging
from pathlib import Path
import time
from typing import TYPE_CHECKING, Any
import uuid

from cline_hooks.core.state import STATE_TTL_SECONDS, PluginStateStore

from mcp_memory.config import StateFile, get_state_path
from mcp_memory.util.atomic_write import locked

if TYPE_CHECKING:
    from collections.abc import Generator

logger = logging.getLogger("hooks")

_MEMORY_BLOCK_THRESHOLD = 10
_MEMORY_WARN_RATIO = 0.8
_MEMORY_WARN_THRESHOLD = _MEMORY_BLOCK_THRESHOLD * _MEMORY_WARN_RATIO


def _state_path() -> Path:
    """Return the path to the state file, next to the memory database."""
    return get_state_path(StateFile.TRACKER)


def _lock_path() -> Path:
    """Return the path to the lock file guarding the state file."""
    return _state_path().with_suffix(".lock")


_CONTEXT_DIR = "memory-tracker-context"


def _context_dir() -> Path:
    """Return the folder of per-session context files, next to the memory database."""
    return get_state_path(_CONTEXT_DIR)


def _legacy_context_path() -> Path:
    """Return the context file that every session once shared."""
    return get_state_path(StateFile.TRACKER_CONTEXT)


def _prune_context_files() -> None:
    """Delete the shared context file and the session context files idle past the state TTL."""
    legacy = _legacy_context_path()
    for path in (legacy, legacy.with_suffix(legacy.suffix + ".lock")):
        path.unlink(missing_ok=True)
    cutoff = time.time() - STATE_TTL_SECONDS
    for path in _context_dir().iterdir():
        with contextlib.suppress(OSError):
            if path.stat().st_mtime < cutoff:
                path.unlink()


@dataclass
class _ContextState:
    """What a task has done in its current context."""

    count: float = 0.0
    turn: int = 0
    window: str = ""
    flags: list[str] = field(default_factory=list)
    seen: dict[str, list[str]] = field(default_factory=dict)


_MAX_CONTEXT_ENTRIES = 100
_MAX_CONTEXT_LAYERS = 50


class _BoundedStore(PluginStateStore[_ContextState]):
    """A context store that keeps only its newest entries and each entry's newest layers."""

    def _parse(self, entry: dict[str, Any]) -> _ContextState:
        """Build the state from a raw entry, ignoring fields an older tracker stored."""
        known = {item.name for item in fields(_ContextState)}
        return super()._parse({name: value for name, value in entry.items() if name in known})

    @contextlib.contextmanager
    def _locked(self) -> Generator[dict[str, dict[str, Any]], None, None]:
        with super()._locked() as entries:
            before = {key: json.dumps(entry, sort_keys=True) for key, entry in entries.items()}
            yield entries  # ruff: ignore[fallible-context-manager]
            for key in [key for key, entry in entries.items() if before.get(key) != json.dumps(entry, sort_keys=True)]:
                entries[key] = entries.pop(key)
            for key in list(entries)[:-_MAX_CONTEXT_ENTRIES]:
                del entries[key]
            for entry in entries.values():
                layers = entry.get("_layers")
                if isinstance(layers, list) and len(layers) > _MAX_CONTEXT_LAYERS:
                    del layers[:-_MAX_CONTEXT_LAYERS]


def _context_store(task_id: str) -> PluginStateStore[_ContextState]:
    """Return the store of state that follows the task's context, in its session's own file."""
    session = task_id.split(":", 1)[0]
    name = f"{hashlib.sha256(session.encode()).hexdigest()[:16]}.json"
    path = _context_dir() / name
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        _prune_context_files()
    return _BoundedStore(name, _ContextState, path)


_StateData = dict[str, str | bool | float]

_TOUCHED = "touched"


def _read() -> _StateData:
    try:
        return dict(json.loads(_state_path().read_text()))
    except (FileNotFoundError, json.JSONDecodeError, TypeError, ValueError):
        return {}


def _write(data: _StateData, task_id: str | None = None) -> None:
    """Write the state, stamping task_id as touched and keeping only the keys of tasks touched within the TTL."""
    now = time.time()
    if task_id is not None:
        data[f"{task_id}:{_TOUCHED}"] = now
    suffix = f":{_TOUCHED}"
    live = {
        key.removesuffix(suffix)
        for key, stamp in data.items()
        if key.endswith(suffix) and isinstance(stamp, float) and now - stamp < STATE_TTL_SECONDS
    }
    kept = {
        key: value
        for key, value in data.items()
        if any(key[:index] in live for index, char in enumerate(key) if char == ":")
    }
    _state_path().parent.mkdir(parents=True, exist_ok=True)
    _state_path().write_text(json.dumps(kept))


def increment(task_id: str, amount: float = 1.0) -> float:
    """Increment the tool-call counter for a task and return the new value."""

    def add(state: _ContextState) -> float:
        state.count += amount
        return state.count

    return _context_store(task_id).update(task_id, add)


def reset(task_id: str) -> None:
    """Reset the tool-call counter to zero after a memory write."""

    def zero(state: _ContextState) -> None:
        state.count = 0.0

    _context_store(task_id).update(task_id, zero)


def should_block(task_id: str, threshold: float = _MEMORY_BLOCK_THRESHOLD) -> bool:
    """Return True if the counter has reached the blocking threshold."""
    return _context_store(task_id).get(task_id).count >= threshold


def should_warn(task_id: str, threshold: float = _MEMORY_WARN_THRESHOLD) -> bool:
    """Return True if the counter has reached the soft reminder threshold."""
    return should_block(task_id, threshold)


def clear(task_id: str, *, keep_seen: bool = False) -> None:
    """Remove the counter and any scoped entries for a task, keeping what it has seen when keep_seen is set."""
    store = _context_store(task_id)
    seen = store.get(task_id).seen if keep_seen else {}
    store.reset(task_id)
    if seen:
        store.update(task_id, lambda state: setattr(state, "seen", seen))
    with locked(_lock_path()):
        data = _read()
        prefix = f"{task_id}:"
        keys_to_remove = [key for key in data if key == task_id or key.startswith(prefix)]
        if keys_to_remove:
            for key in keys_to_remove:
                del data[key]
            _write(data)


def tick_turn(task_id: str, amount: int = 1) -> int:
    """Add to the task's context-window turn counter and return it."""
    if not amount:
        return _context_store(task_id).get(task_id).turn

    def add(state: _ContextState) -> int:
        state.turn += amount
        return state.turn

    return _context_store(task_id).update(task_id, add)


def get_window(task_id: str) -> str:
    """Return the task's context window id, minting it on first use."""
    if window := _context_store(task_id).get(task_id).window:
        return window

    def mint(state: _ContextState) -> str:
        state.window = state.window or uuid.uuid4().hex
        return state.window

    return _context_store(task_id).update(task_id, mint)


def has_scope_blocked(task_id: str, project: str) -> bool:
    """Return True if a scope mismatch block has already fired for this project."""
    return has_flag(task_id, f"scope_blocked:{project}")


def mark_scope_blocked(task_id: str, project: str) -> None:
    """Record that a scope mismatch block has fired for a project."""
    mark_flag(task_id, f"scope_blocked:{project}", per_session=True)


def get_scope(task_id: str) -> str | None:
    """Return the project scope recorded for a task, if any."""
    with locked(_lock_path()):
        scope = _read().get(f"{task_id}:scope")
    return scope if isinstance(scope, str) else None


def set_scope(task_id: str, project: str) -> None:
    """Record the project scope for a task."""
    with locked(_lock_path()):
        data = _read()
        data[f"{task_id}:scope"] = project
        _write(data, task_id)


def has_edited(task_id: str) -> bool:
    """Return True if the task has made a file edit."""
    return has_flag(task_id, "edited")


def mark_edited(task_id: str) -> None:
    """Record that the task has made a file edit."""
    mark_flag(task_id, "edited", per_session=True)


def has_flag(task_id: str, name: str) -> bool:
    """Return True if the task's flag with this name is set."""
    if name in _context_store(task_id).get(task_id).flags:
        return True
    with locked(_lock_path()):
        return _read().get(f"{task_id}:{name}") is True


def mark_flag(task_id: str, name: str, *, per_session: bool = False) -> None:
    """Set the task's flag with this name, for the whole session or else for the current context."""
    if per_session:
        with locked(_lock_path()):
            data = _read()
            data[f"{task_id}:{name}"] = True
            _write(data, task_id)
        return

    def mark(state: _ContextState) -> None:
        if name not in state.flags:
            state.flags.append(name)

    _context_store(task_id).update(task_id, mark)


def claim_edit_path(task_id: str, path: str) -> bool:
    """Return True if this path is the task's first edited file or was already claimed as it."""

    key = f"{task_id}:edit_path"
    with locked(_lock_path()):
        data = _read()
        claimed = data.setdefault(key, path)
        _write(data, task_id)
    return claimed == path


def reset_work(task_id: str, names: tuple[str, ...]) -> None:
    """Forget the task's current piece of work: its edited path and these flags."""

    def forget(state: _ContextState) -> None:
        state.flags = [flag for flag in state.flags if flag not in names]

    _context_store(task_id).update(task_id, forget)
    _forget_session_work(task_id, names)


def _forget_session_work(task_id: str, names: tuple[str, ...]) -> None:
    """Forget the task's edited path and these session-wide flags."""
    with locked(_lock_path()):
        data = _read()
        keys = [key for name in (*names, "edit_path") if (key := f"{task_id}:{name}") in data]
        for key in keys:
            del data[key]
        if keys:
            _write(data, task_id)


def take_unseen(task_id: str, name: str, items: list[str], limit: int) -> list[str]:
    """Return up to limit items the task has not yet taken under this name, and record them as taken."""

    return _context_store(task_id).update(task_id, lambda state: _take_unseen(state, name, items, limit))


def _take_unseen(state: _ContextState, name: str, items: list[str], limit: int) -> list[str]:
    seen = state.seen.get(name, [])
    taken = [item for item in items if item not in seen][:limit]
    if taken:
        state.seen[name] = [*seen, *taken]
    return taken


def take_surfaced(
    task_id: str, observed: dict[str, list[str]], limit: int, known: tuple[str, ...] = ()
) -> tuple[list[str], list[str]]:
    """Return up to limit entity keys the task has not yet taken, and the hashes of their observations it has not shown.

    The keys of observed are entities and each value holds that entity's observation hashes. Both are recorded as taken.
    The known keys are recorded as taken and never returned, as the task already holds them.
    """

    def take(state: _ContextState) -> tuple[list[str], list[str]]:
        _take_unseen(state, "surfaced", list(known), len(known))
        return _take_surfaced(state, {key: value for key, value in observed.items() if key not in known}, limit)

    return _context_store(task_id).update(task_id, take)


def _take_surfaced(state: _ContextState, observed: dict[str, list[str]], limit: int) -> tuple[list[str], list[str]]:
    taken = _take_unseen(state, "surfaced", list(observed), limit)
    hashes = list(dict.fromkeys(digest for key in taken for digest in observed[key]))
    return taken, _take_unseen(state, "surfaced_observations", hashes, len(hashes))


def begin_prompt(
    task_id: str, names: tuple[str, ...], observed: dict[str, list[str]], limit: int
) -> tuple[list[str], list[str]]:
    """Start the task's work on a new user prompt in one context update.

    Forgets the work these flags and the edited path record, and takes up to limit surfaced entities
    and their observation hashes the task has not yet taken, as take_surfaced does.
    """

    def start(state: _ContextState) -> tuple[list[str], list[str]]:
        state.flags = [flag for flag in state.flags if flag not in names]
        return _take_surfaced(state, observed, limit)

    _forget_session_work(task_id, names)
    return _context_store(task_id).update(task_id, start)
