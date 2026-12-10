"""Pick the turns a finished turn queues for capture."""

from __future__ import annotations

from pathlib import Path

from cline_hooks.core.host.transcript import read_entries
from cline_hooks.core.protocol import get_protocol

from mcp_memory.hooks.tracker import take_unseen

_CANDIDATES_TYPE = "memory-candidates"


def turn_capture_pairs(task_id: str, transcript_path: str, prompt: str) -> list[tuple[str, str]]:
    """Return each (prompt, reply) pair to queue: the memory watcher's unqueued quotes, by turn, and else the reply.

    Each `memory-candidates` session entry is taken once, by its id. The watcher writes it after its turn's Stop,
    so it pairs with the user prompt before it on the session branch. Quotes of the current turn replace its reply.
    """
    transcript = get_protocol().transcript
    entries = dict(transcript.custom_entries(transcript_path, _CANDIDATES_TYPE))
    taken = take_unseen(task_id, _CANDIDATES_TYPE, list(entries), len(entries))
    turns, current = _turns(transcript_path) if taken else ({}, None)
    pairs: list[tuple[str, str]] = []
    current_quotes: list[str] = []
    for entry_id in taken:
        quotes = _quotes(entries[entry_id])
        turn_id, turn_prompt = turns.get(entry_id, (current, ""))
        if turn_id == current:
            current_quotes += quotes
        elif quotes and turn_prompt:
            pairs.append((turn_prompt, "\n".join(quotes)))
    reply = "\n".join(current_quotes) or transcript.turn_assistant_text(transcript_path).strip()
    return [*pairs, (prompt, reply)] if reply else pairs


def _turns(transcript_path: str) -> tuple[dict[str, tuple[str | None, str]], str | None]:
    """Map each entry id on the active branch to its turn's user entry id and prompt text, with the last turn's id."""
    by_id = {entry["id"]: entry for entry in read_entries(Path(transcript_path)) if isinstance(entry.get("id"), str)}
    branch: dict[str, None] = {}
    entry_id = next(reversed(by_id), None)
    while entry_id is not None and entry_id in by_id and entry_id not in branch:
        branch[entry_id] = None
        parent = by_id[entry_id].get("parentId")
        entry_id = parent if isinstance(parent, str) else None
    turns: dict[str, tuple[str | None, str]] = {}
    current: tuple[str | None, str] = (None, "")
    for entry_id in reversed(branch):
        message = by_id[entry_id].get("message")
        if by_id[entry_id].get("type") == "message" and isinstance(message, dict) and message.get("role") == "user":
            current = (entry_id, _text(message.get("content")))
        turns[entry_id] = current
    return turns, current[0]


def _text(content: object) -> str:
    """Return the text of a message's content, a string or a list of text blocks."""
    if isinstance(content, str):
        return content.strip()
    if not isinstance(content, list):
        return ""
    texts = [block["text"] for block in content if isinstance(block, dict) and isinstance(block.get("text"), str)]
    return "\n".join(texts).strip()


def _quotes(data: object) -> list[str]:
    """Return the non-blank quote of each finding in one entry's data."""
    findings = data.get("findings") if isinstance(data, dict) else None
    if not isinstance(findings, list):
        return []
    return [
        finding["quote"].strip()
        for finding in findings
        if isinstance(finding, dict) and isinstance(finding.get("quote"), str) and finding["quote"].strip()
    ]
