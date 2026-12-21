"""Recall triggers: surface the observations whose triggers match a hook event."""

from __future__ import annotations

import contextlib
from dataclasses import dataclass, replace
from fnmatch import fnmatchcase
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import time
from typing import TYPE_CHECKING

from cline_hooks.core.parameters import FileEditParameters, McpToolUse, ReadParameters
from cline_hooks.core.protocol import get_protocol
from cline_hooks.core.vocabulary import FILE_EDIT_TOOLS, FILE_READ_TOOLS, CanonicalTool

from mcp_memory.config import StateFile, get_state_path
from mcp_memory.hooks.tracker import take_unseen
from mcp_memory.util.atomic_write import write_json_atomic
from mcp_memory.util.git_read import GitReader
from mcp_memory.web import api_client

if TYPE_CHECKING:
    from collections.abc import Mapping

TriggerRow = dict[str, object]

_SERVER_TIMEOUT_SECONDS = 1.0
_REFRESH_SECONDS = 5.0
_MAX_MATCHED_CHARS = 20_000
_MAX_RECALLED = 2
MAX_SURFACED = _MAX_RECALLED
_GIT_TIMEOUT_SECONDS = 2.0
_BLAMED_COMMIT = re.compile(r"^([0-9a-f]{40,64}) \d+ \d+", re.MULTILINE)
_SEARCH_BLOCK = re.compile(r"------- SEARCH\n(.*?)\n=======", re.DOTALL)
_SURFACE_CANDIDATES = 10
_HASH_CHARS = 8
_MEMBER = r"(?:\.\s*[A-Za-z_$][\w$]*|\[\s*['\"`][\w$-]+['\"`]\s*\])"
_CODEMODE_CALL = re.compile(rf"\btools\s*{_MEMBER}\s*(?:{_MEMBER}\s*)?\(")
_TOOL_NAME = re.compile(
    r"\btools\s*(?:\.\s*([A-Za-z_$][\w$]*)|\[\s*['\"`]([\w$-]+)['\"`]\s*\])"
    r"(?:\s*(?:\.\s*([A-Za-z_$][\w$]*)|\[\s*['\"`]([\w$-]+)['\"`]\s*\]))?"
)
_TOOLS_DESTRUCTURE = re.compile(r"\{([^{}]*)\}\s*=\s*tools\b")
_QUOTES = "'\"`"
_STRING = re.compile(r"'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\"|`(?:\\.|[^`\\])*`", re.DOTALL)
_RECALL_BLOCK = (
    "RECALLED MEMORY: this call matches a recall trigger. Check the call against these observations,"
    " then run it again if it still holds. The repeat call runs:\n{observations}"
)
_RECALL_NOTE = "RECALLED MEMORY: these observations match what you are working on:\n{observations}"
_SURFACE_NOTE = (
    "RELEVANT MEMORY: these entities match {subject}. This note already holds each one's status"
    " and top observations, so search or read an entity only for the observations it leaves out."
    " Calls: search_nodes(project, query), get_entity_with_relations(project, name),"
    " set_entity_status(project, name, status).\n{entities}"
)
_CALL_NOTE = "RELEVANT MEMORY (matches the call's input):\n{entities}"
_CALL_OBSERVATION_CHARS = 100


@dataclass(frozen=True)
class Facts:
    """What a hook event exposes to triggers.

    That is the tool, its input JSON, the files it touches, the turn text and the patch-ids of the changes
    an edit replaces. A codemode script's calls hold only its `tools.<name>(...)` call sites, with their string
    literals emptied, which a trigger naming the tool matches instead of the whole input. The command holds only
    what runs commands: a shell tool's command, or a codemode script's shell calls. A trigger naming no tool matches
    it, never free text such as a prompt, a question or written file content.
    """

    tool: str = ""
    input_json: str = ""
    calls: str | None = None
    command: str = ""
    paths: tuple[str, ...] = ()
    text: str = ""
    changes: frozenset[str] = frozenset()


def facts(event: Mapping[str, object]) -> Facts:
    """Normalise a hook event's keyword arguments into the facts triggers match against."""
    tool = str(event.get("tool_name", ""))
    raw = event.get("parameters")
    parameters = raw if isinstance(raw, dict) else {}
    paths: tuple[str, ...] = ()
    if tool in FILE_EDIT_TOOLS:
        paths = (FileEditParameters.build(parameters).path,)
    elif tool in FILE_READ_TOOLS:
        paths = (ReadParameters.build(parameters).path,)
    elif tool == CanonicalTool.MCP:
        tool = McpToolUse.build(parameters).tool_name
    code = parameters.get("code")
    return Facts(
        tool=tool,
        input_json=json.dumps(parameters, ensure_ascii=False, default=str),
        command=_command_text(tool, parameters),
        calls=_codemode_calls(code) if tool == CanonicalTool.CODEMODE and isinstance(code, str) else None,
        paths=tuple(path for path in paths if path),
        text=_turn_text(event),
    )


_SHELL_CALL = re.compile(r"\btools\s*\.\s*(?:bash|execute_command)\s*\(")


def _command_text(tool: str, parameters: Mapping[str, object]) -> str:
    """Return the text of a call that runs commands, or an empty string for a call that runs none."""
    if tool == CanonicalTool.SHELL:
        command = parameters.get("command")
        return command if isinstance(command, str) else ""
    code = parameters.get("code")
    if tool != CanonicalTool.CODEMODE or not isinstance(code, str):
        return ""
    return "\n".join(code[call.start() : _call_end(code, call.end())] for call in _SHELL_CALL.finditer(code))


def _call_end(code: str, start: int) -> int:
    """Return the index past the parenthesis that closes the call opened just before start, skipping strings."""
    depth, index, quote = 1, start, ""
    while index < len(code) and depth:
        char = code[index]
        if quote:
            if char == "\\":
                index += 1
            elif char == quote:
                quote = ""
        elif char in _QUOTES:
            quote = char
        else:
            depth += {"(": 1, ")": -1}.get(char, 0)
        index += 1
    return index


def _empty_strings(code: str) -> str:
    """Return the code with the text of each string literal removed, keeping its quotes."""
    kept, index, quote = [], 0, ""
    while index < len(code):
        char = code[index]
        if quote:
            if char == "\\":
                index += 1
            elif char == quote:
                quote = ""
                kept.append(char)
        else:
            quote = char if char in _QUOTES else ""
            kept.append(char)
        index += 1
    return "".join(kept)


def _codemode_calls(code: str) -> str:
    """Return a codemode script's `tools.<name>(...)` call sites, one per line, without the rest of its code.

    A call named inside a string literal is no call site. Each string literal in a call's arguments is emptied,
    so text a script only passes as data matches nothing.
    """
    strings = [string.span() for string in _STRING.finditer(code)]
    return "\n".join(
        code[call.start() : call.end()] + _empty_strings(code[call.end() : _call_end(code, call.end())])
        for call in _CODEMODE_CALL.finditer(code)
        if not any(start < call.start() < end for start, end in strings)
    )


def _joined_tool_name(match: re.Match[str]) -> str:
    """Return `<namespace>__<tool>` for `tools.<namespace>.<tool>`, else the one name."""
    return "__".join(part for part in (match[1] or match[2], match[3] or match[4]) if part)


def codemode_tool_names(code: str) -> str:
    """Return the tool names a codemode script reaches through `tools`, one per line, without their arguments.

    That covers `tools.<name>`, `tools["<name>"]` and destructuring `tools`, outside the arguments of a call.
    """
    calls = [(call.end(), _call_end(code, call.end())) for call in _CODEMODE_CALL.finditer(code)]
    outside = [m for m in _TOOL_NAME.finditer(code) if not any(start <= m.start() < end for start, end in calls)]
    destructured = (
        key.split(":")[0].strip() for block in _TOOLS_DESTRUCTURE.finditer(code) for key in block[1].split(",")
    )
    return "\n".join([*(_joined_tool_name(m) for m in outside), *destructured])


def _turn_text(event: Mapping[str, object]) -> str:
    """Return the assistant's turn text for a turn-ending event, which names a transcript but no tool."""
    transcript_path = event.get("transcript_path")
    if event.get("tool_name") or not isinstance(transcript_path, str) or not transcript_path:
        return ""
    return get_protocol().transcript.turn_assistant_text(transcript_path)


_git = GitReader(_GIT_TIMEOUT_SECONDS, strict=True)


def _patch_ids_path() -> Path:
    """Return the path to the local map of commit sha to patch-id, next to the memory database."""
    return get_state_path(StateFile.RECALL_PATCH_IDS)


def _patch_ids(directory: Path, shas: set[str]) -> frozenset[str]:
    """Return the `git patch-id --stable` of each commit, reading and adding to the local map."""
    path = _patch_ids_path()
    try:
        known = json.loads(path.read_text())
    except (OSError, ValueError):
        known = {}
    if not isinstance(known, dict):
        known = {}
    missing = sorted(shas - known.keys())
    if missing:
        shown = _git(directory, "show", "--no-color", *missing)
        for line in _git(directory, "patch-id", "--stable", stdin=shown).splitlines():
            patch_id, sha = line.split()
            known[sha] = patch_id
        with contextlib.suppress(OSError):
            write_json_atomic(path, known)
    return frozenset(str(known[sha]) for sha in shas if sha in known) - {""}


def _edited_changes(event: Mapping[str, object]) -> frozenset[str]:
    """Return the patch-ids of the commits that last changed the lines a file edit replaces.

    An edit that names no replaced text, such as a whole-file write, replaces every line of the file.
    An edit whose replaced text is not in the file replaces nothing.
    """
    raw = event.get("parameters")
    if event.get("tool_name") not in FILE_EDIT_TOOLS or not isinstance(raw, dict):
        return frozenset()
    edit = FileEditParameters.build(raw)
    roots = event.get("workspace_roots")
    path = Path(str(roots[0]) if isinstance(roots, list) and roots else "", edit.path)
    if not edit.path or not path.is_file():
        return frozenset()
    text = path.read_text(encoding="utf-8")
    searches = _SEARCH_BLOCK.findall(edit.diff)
    ranges: list[str] = []
    for search in searches:
        start = text.find(search)
        if start >= 0:
            ranges += ["-L", f"{text.count(chr(10), 0, start) + 1},+{search.count(chr(10)) + 1}"]
    if searches and not ranges:
        return frozenset()
    blame = _git(path.parent, "blame", "--porcelain", *ranges, "--", path.name)
    return _patch_ids(path.parent, {sha for sha in _BLAMED_COMMIT.findall(blame) if sha.strip("0")})


def _path_matches(path: str, glob: str) -> bool:
    """Return True if a repo-relative glob matches the path or any trailing part of it."""
    parts = PurePosixPath(path).parts
    return any(fnmatchcase("/".join(parts[start:]), glob) for start in range(len(parts)))


def _row_matches(row: TriggerRow, found: Facts) -> bool:
    value = str(row["value"])
    if row["kind"] == "change":
        return value in found.changes
    if row["kind"] == "path":
        return any(_path_matches(path, value) for path in found.paths)
    try:
        if row["kind"] == "mention":
            return re.search(value, found.text[:_MAX_MATCHED_CHARS]) is not None
        if not row["tool"]:
            matched = found.command
        else:
            matched = found.input_json if found.calls is None else found.calls
        return row["tool"] in {"", found.tool} and re.search(value, matched[:_MAX_MATCHED_CHARS]) is not None
    except re.error:
        return False


def matches(rows: list[TriggerRow], found: Facts, kind: str) -> list[TriggerRow]:
    """Return the rows of one trigger kind that match the facts, one per observation, in the rows' order."""
    matched: dict[object, TriggerRow] = {}
    for row in rows:
        if row["kind"] == kind and row["content_hash"] not in matched and _row_matches(row, found):
            matched[row["content_hash"]] = row
    return list(matched.values())


def _cache_path() -> Path:
    """Return the path to the local copy of the server's trigger rows, next to the memory database."""
    return get_state_path(StateFile.RECALL_TRIGGERS)


def trigger_rows() -> list[TriggerRow]:
    """Return every trigger row, refreshing the local copy only when the server's etag changes.

    The server is asked at most once per _REFRESH_SECONDS. An unreachable server or an unreadable copy
    leaves the last known rows, or none.
    """
    path = _cache_path()
    try:
        cached = json.loads(path.read_text())
        fresh = time.time() - path.stat().st_mtime < _REFRESH_SECONDS
    except (OSError, ValueError):
        cached, fresh = {}, False
    if not isinstance(cached, dict):
        cached = {}
    if not fresh:
        try:
            reply = api_client.call("recall-triggers", {"etag": cached.get("etag")}, timeout=_SERVER_TIMEOUT_SECONDS)
        except api_client.ApiError:
            reply = {}
        if isinstance(reply, dict) and "rows" in reply:
            cached = reply
        with contextlib.suppress(OSError):
            write_json_atomic(path, cached)
    rows = cached.get("rows", [])
    return [row for row in rows if isinstance(row, dict)] if isinstance(rows, list) else []


def recall(task_id: str, event: Mapping[str, object], kind: str) -> str | None:
    """Return the observations of this trigger kind that match the event and the task has not yet seen.

    At most _MAX_RECALLED observations are returned, best-voted first, and each is recorded as seen.
    """
    try:
        return _recall(task_id, event, kind)
    except (KeyError, TypeError, ValueError, OSError, subprocess.SubprocessError):
        return None


def surface_matches(message: str, projects: list[str]) -> dict[str, TriggerRow]:
    """Return the entities that strongly match the message, best match first, keyed by `<project>:<entity>`.

    A blank message or an unreachable server matches nothing.
    """
    if not message.strip():
        return {}
    args = {"projects": projects, "message": message, "limit": _SURFACE_CANDIDATES}
    try:
        matches = api_client.call("surface-relevant", args, timeout=_SERVER_TIMEOUT_SECONDS)
    except api_client.ApiError:
        return {}
    return {f"{match['project']}:{match['entity']}": match for match in matches}


def action_text(event: Mapping[str, object]) -> str:
    """Return what a tool call acts on, its command or else its file paths, or an empty string."""
    found = facts(event)
    return found.command or "\n".join(found.paths)


def observation_hashes(matches: dict[str, TriggerRow]) -> dict[str, list[str]]:
    """Return each match's key with the content hashes of its shown observations, none for an older server."""
    return {key: _hashes(row) for key, row in matches.items()}


def _hashes(row: TriggerRow) -> list[str]:
    hashes = row.get("hashes")
    return [str(digest) for digest in hashes] if isinstance(hashes, list) else []


def surface_note(
    matches: dict[str, TriggerRow],
    taken: list[str],
    subject: str = "the user's message",
    *,
    fresh: list[str] | None = None,
    brief: bool = False,
) -> str | None:
    """Return a note naming the taken entities of these matches, or None when none was taken.

    An observation whose hash is not in fresh was shown earlier, so the note names its hash instead of its text,
    and an entity with only such observations is left out.
    None for fresh shows every observation. A brief note keeps one short observation per entity.
    """
    entities = _surfaced_lines([matches[key] for key in taken], None if fresh is None else set(fresh))
    if brief:
        return _CALL_NOTE.format(entities=_brief(entities)) if entities else None
    return _SURFACE_NOTE.format(subject=subject, entities=entities) if entities else None


def _brief(entities: str) -> str:
    """Keep each entity's header and its first observation, cut short."""
    kept: list[str] = []
    for line in entities.splitlines():
        if not line.startswith("  - "):
            kept.append(line)
        elif not kept[-1].startswith("  - ") and len(line) > _CALL_OBSERVATION_CHARS:
            kept.append(line[: _CALL_OBSERVATION_CHARS - 3] + "...")
        elif not kept[-1].startswith("  - "):
            kept.append(line)
    return "\n".join(kept)


def _surfaced_lines(rows: list[TriggerRow], fresh: set[str] | None) -> str:
    """Return each entity with its project and status, then its top observations, one per indented line.

    A server older than the `observations` field gives only `content`, its first observation. A server older than
    the `hashes` field gives no hashes, so every observation shows its text. An observation shown earlier, or
    twice in one note, shows as its hash, and an entity with nothing new is left out.
    """
    blocks: list[str] = []
    shown_now: set[str] = set()
    for row in rows:
        status = f", status {row['status']}" if row.get("status") else ""
        observations = row.get("observations")
        texts = [str(text) for text in observations] if isinstance(observations, list) else [str(row["content"])]
        hashes = _hashes(row)
        header = f"- `{row['entity']}` ({row['project']}{status}):"
        if fresh is None or len(hashes) != len(texts):
            lines = texts
        else:
            lines = [
                f"#{digest[:_HASH_CHARS]} (shown earlier)" if digest not in fresh or digest in shown_now else text
                for digest, text in zip(hashes, texts, strict=True)
            ]
            shown_now.update(digest for digest, line in zip(hashes, lines, strict=True) if not line.startswith("#"))
        omitted = row.get("omitted")
        more = (
            [f"({omitted} more observation{'s' if omitted > 1 else ''})"]
            if isinstance(omitted, int) and omitted > 0
            else []
        )
        if lines and all(line.startswith("#") for line in lines) and hashes:
            continue
        blocks.append("\n".join([header, *(f"  - {text}" for text in [*lines, *more])]))
    return "\n".join(blocks)


def _lines(rows: list[TriggerRow]) -> str:
    """Return one line per row, naming its entity and project, then its content."""
    return "\n".join(f"- `{row['entity']}` ({row['project']}): {row['content']}" for row in rows)


def _recall(task_id: str, event: Mapping[str, object], kind: str) -> str | None:
    rows = trigger_rows()
    if not any(row.get("kind") == kind for row in rows):
        return None
    found = facts(event)
    if kind == "change":
        found = replace(found, changes=_edited_changes(event))
    matched = matches(rows, found, kind)
    by_hash = {str(row["content_hash"]): row for row in matched}
    taken = take_unseen(task_id, f"recalled_{kind}", list(by_hash), _MAX_RECALLED)
    if not taken:
        return None
    shown = [by_hash[key] for key in taken]
    template = _RECALL_BLOCK if kind == "pattern" else _RECALL_NOTE
    return template.format(observations=_lines(shown))
