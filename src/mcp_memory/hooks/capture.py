"""Pick the text a finished turn queues for capture."""

from __future__ import annotations

from cline_hooks.core.protocol import get_protocol

from mcp_memory.hooks.tracker import take_unseen

_CANDIDATES_TYPE = "memory-candidates"


def turn_capture_reply(task_id: str, transcript_path: str) -> str:
    """Return the memory watcher's quotes the task has not yet queued, else the turn's assistant reply.

    Each `memory-candidates` session entry is taken once, by its id. The watcher writes it after the turn,
    so a Stop can take an entry from the turn before.
    """
    transcript = get_protocol().transcript
    entries = dict(transcript.custom_entries(transcript_path, _CANDIDATES_TYPE))
    taken = take_unseen(task_id, _CANDIDATES_TYPE, list(entries), len(entries))
    quotes = [quote for entry_id in taken for quote in _quotes(entries[entry_id])]
    if quotes:
        return "\n".join(quotes)
    return transcript.turn_assistant_text(transcript_path).strip()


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
