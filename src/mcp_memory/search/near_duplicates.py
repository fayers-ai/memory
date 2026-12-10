"""Spot an observation whose words nearly match an existing one, so the add can report it."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from mcp_memory.storage.pure.rows import hash_observation, strip_redundant_labels
from mcp_memory.storage.services.ids import get_entity_id, get_project_id

if TYPE_CHECKING:
    from collections.abc import Sequence

    from mcp_memory.storage import Storage

_WORD = re.compile(r"[a-z0-9_]+")
_NUMBER = re.compile(r"\d+")
_PROPER = re.compile(r"\b[A-Z][A-Za-z0-9_]*")
_SENTENCE_START = re.compile(r"[A-Z][a-z]+\b")
_NOT = re.compile(r"n't\b")
_JACCARD = 0.9
_NEGATIONS = frozenset({"not", "no", "never", "without", "cannot", "none", "neither", "nor"})
_OPPOSITES = frozenset({
    "failed",
    "fails",
    "succeeded",
    "succeeds",
    "passed",
    "passes",
    "enabled",
    "disabled",
    "added",
    "removed",
    "allow",
    "deny",
    "allowed",
    "denied",
    "true",
    "false",
    "before",
    "after",
    "open",
    "closed",
    "on",
    "off",
    "start",
    "stop",
    "increase",
    "decrease",
    "always",
})


def _words(text: str) -> set[str]:
    return set(_WORD.findall(_NOT.sub(" not", text).lower()))


def _names(text: str) -> set[str]:
    """Return the capitalised tokens, leaving out an ordinary capitalised first word."""
    start = _SENTENCE_START.match(text)
    return {w for m in _PROPER.finditer(text) if (w := m.group()) and (start is None or m.start() > 0)}


def _differ(a: str, b: str) -> bool:
    """Say whether two texts differ in a number, a name, a negation or an opposite word."""
    wa, wb = _words(a), _words(b)
    return (
        _NUMBER.findall(a) != _NUMBER.findall(b)
        or _names(a) != _names(b)
        or (wa & _NEGATIONS) != (wb & _NEGATIONS)
        or (wa & _OPPOSITES) != (wb & _OPPOSITES)
    )


def _near(a: str, b: str, wb: set[str]) -> bool:
    """Say whether a and b are near-identical, given b's words."""
    wa = _words(a)
    return bool(wa & wb) and len(wa & wb) / len(wa | wb) >= _JACCARD and not _differ(a, b)


def is_near_duplicate(a: str, b: str) -> bool:
    """Say whether two observations are near-identical in wording (word overlap, not a reworded fact).

    The audit merge in curation/audit.py (`_absorbed_into`) joins observations by case-insensitive containment,
    which a write must not do: a longer observation adds detail and a negation or number changes the fact.
    """
    return _near(a, b, _words(b))


def likely_duplicates(
    db: Storage, project: str, entity_name: str, observations: Sequence[str], provenance: str | None
) -> list[dict[str, str]]:
    """Return, for each new observation that nearly repeats another on the entity, both hashes and texts.

    Each text is compared and hashed as `ObservationRepository.add` stores it, with redundant labels stripped.
    """
    project_id = get_project_id(db.connection, project)
    entity_id = None if project_id is None else get_entity_id(db.connection, entity_name, project_id)
    if entity_id is None:  # a missing entity: the add reports it
        return []
    known = {o.content: (o.content_hash, _words(o.content)) for o in db.observations.for_entity(entity_id)}
    found: list[dict[str, str]] = []
    for raw in observations:
        text = strip_redundant_labels(raw, provenance)[0]
        if text in known:
            continue
        repeated = next((old for old, (_, words) in known.items() if _near(text, old, words)), None)
        known[text] = (hash_observation(text), _words(text))
        if repeated is not None:
            found.append({
                "hash": known[text][0],
                "observation": text,
                "repeats_hash": known[repeated][0],
                "repeats": repeated,
            })
    return found


def added_result(entity_name: str, hashes: list[str], likely: list[dict[str, str]]) -> dict[str, object]:
    """Build the add_observations result, listing each likely near-duplicate that was stored."""
    message = f"Added {len(hashes)} observations to '{entity_name}'."
    result: dict[str, object] = {"message": message, "count": len(hashes), "hashes": hashes}
    if likely:
        result["likely_duplicates"] = likely
        result["message"] = (
            f"{message} {len(likely)} nearly repeat an existing observation: "
            "edit_observation or delete_observations to resolve."
        )
    return result
