"""Frustration detection in user prompts."""

from __future__ import annotations

from collections.abc import Callable
import re

# (min total weight, severity label, instructed vote magnitude), highest first.
_FRUSTRATION_TIERS = (
    (4, "strong", 3),
    (2, "elevated", 2),
    (1, "mild", 1),
)

ENABLE_PROFANITY_CHECK = False
ENABLE_FRUSTRATION_CHECK = False

_MINCED_OATH = re.compile(
    r"\b(?:"
    r"frick\w*|flippin\w*|friggin\w*|effing|"
    r"darn|dang|heck|drat\w*|doggon\w*|"
    r"dadgum\w*|dagnabbit|dangnabbit|"
    r"gosh|goshdarn\w*|goshdang\w*|golly|goldang\w*|"
    r"criminy|cripes|jeepers|geez|jeez|"
    r"blimey|crikey|strewth|naff|numpty|"
    r"sheesh|"
    r"gadzooks|egad|tarnation"
    r")\b",
    re.IGNORECASE,
)

# Set of strings that should not trigger the profanity hook
SWEAR_EXCLUSIONS = {
    "kill",
}

_SHOUT_CAPS_WORD = re.compile(r"\b[A-Z]{2,}\b")
_SHOUT_MIN_ALPHA = 10
_SHOUT_UPPER_RATIO = 0.7
_SHOUT_MIN_WORD_LEN = 2
_SHOUT_MIN_CAPS_WORDS = 2
_SHOUT_TRAILING_PUNCT = "?!.,"
_SHOUT_REPEAT_PUNCT = re.compile(r"[?!]{2,}")


def _has_repeated_punct(message: str) -> bool:
    """Return True if the message contains a run of repeated `?`/`!`."""
    return bool(_SHOUT_REPEAT_PUNCT.search(message))


def _is_caps_shouting(message: str) -> bool:
    """Return True if the message reads as sustained caps shouting.

    A short acronym or code identifier embedded in mixed-case text must not
    trigger it: shouting means a high uppercase ratio over a substantial run of
    letters, several all-caps words together, or the whole message being one bare
    all-caps word (e.g. `WHAT`), distinct from an acronym embedded in normal text.
    """
    stripped = message.strip().rstrip(_SHOUT_TRAILING_PUNCT).strip()
    if len(stripped) >= _SHOUT_MIN_WORD_LEN and stripped.isalpha() and stripped.isupper():
        return True
    letters = [char for char in message if char.isalpha()]
    if len(letters) >= _SHOUT_MIN_ALPHA:
        upper = sum(1 for char in letters if char.isupper())
        if upper / len(letters) > _SHOUT_UPPER_RATIO:
            return True
    return len(_SHOUT_CAPS_WORD.findall(message)) >= _SHOUT_MIN_CAPS_WORDS


def _frustration_tier(weight: int) -> tuple[str, int]:
    """Return the (severity label, instructed vote magnitude) for a signal weight."""
    for threshold, severity, vote in _FRUSTRATION_TIERS:
        if weight >= threshold:
            return severity, vote
    _, severity, vote = _FRUSTRATION_TIERS[-1]
    return severity, vote


def _contains_profanity(message: str) -> bool:
    """Return True if the message contains real profanity (lazy-imported classifier)."""
    if not ENABLE_PROFANITY_CHECK:
        return False

    from better_profanity import profanity  # ruff: ignore[import-outside-top-level]

    if not profanity.CENSOR_WORDSET:
        profanity.load_censor_words(whitelist_words=SWEAR_EXCLUSIONS)

    return bool(profanity.contains_profanity(message))


# (detector, label, weight); every detector runs so the note can name all that fire.
_FRUSTRATION_SIGNALS: tuple[tuple[Callable[[str], object], str, int], ...] = (
    (_contains_profanity, "profanity", 2),
    (_is_caps_shouting, "all-caps shouting", 2),
    (_has_repeated_punct, "repeated punctuation", 1),
    (_MINCED_OATH.search, "a minced oath", 1),
)
