"""Power-of-ten count buckets for telemetry."""

from __future__ import annotations


def bucket(count: int) -> str:
    """Return the power-of-ten range holding a count, such as 10-99."""
    if count <= 0:
        return "0"
    low = 10 ** (len(str(count)) - 1)
    return f"{low}-{low * 10 - 1}"
