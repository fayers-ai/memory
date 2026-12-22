"""Opaque cursors for paged reads."""

import base64
import binascii
from typing import Any


def encode_cursor(offset: int) -> str:
    """Return the cursor that resumes a read after ``offset`` results."""
    return base64.urlsafe_b64encode(f"o{offset}".encode()).decode().rstrip("=")


def decode_cursor(cursor: str | None) -> int:
    """Return the offset a cursor resumes at, or 0 for no cursor. Raise ValueError on a bad cursor."""
    if not cursor:
        return 0
    try:
        text = base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4)).decode()
        offset = int(text[1:]) if text.startswith("o") else -1
    except (binascii.Error, UnicodeDecodeError, ValueError):
        offset = -1
    if offset < 0:
        msg = "Invalid cursor: pass the next_cursor value from an earlier call unchanged."
        raise ValueError(msg)
    return offset


def with_paging(result: dict[str, Any], offset: int, count: int, total: int) -> dict[str, Any]:
    """Add ``total`` and, when results remain after this page, ``next_cursor`` to a read result."""
    result["total"] = total
    if offset + count < total and count > 0:
        result["next_cursor"] = encode_cursor(offset + count)
    return result


def page_metadata(result: dict[str, Any], limit: int | None, offset: int) -> dict[str, Any]:
    """Slice the list a metadata result holds to one page and add its total and next_cursor."""
    key = next((k for k, v in result.items() if isinstance(v, list)), None)
    if key is None:
        return result
    rows = result[key]
    result[key] = page = rows[offset:] if limit is None else rows[offset : offset + limit]
    return with_paging(result, offset, len(page), len(rows))
